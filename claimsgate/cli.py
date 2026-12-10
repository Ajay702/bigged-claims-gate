"""claimsgate CLI.

  python3 -m claimsgate ingest                     parse the register XLSX files -> data/register.json
  python3 -m claimsgate check --product magnesium_b6_drink scripts.txt [--json]
  python3 -m claimsgate eval [--split test2] [--strict]
  python3 -m claimsgate select
  python3 -m claimsgate export                     write the JSON the web page reads (src/data/)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .register import ROOT

WEB_DATA = ROOT / "src" / "data"


def _read_creatives(path: str) -> list[list[str]]:
    from .textnorm import split_sentences
    text = sys.stdin.read() if path == "-" else Path(path).read_text()
    blocks = [b for b in text.replace("\r", "").split("\n---\n")]
    if len(blocks) == 1:
        blocks = [b for b in text.split("\n\n") if b.strip()]
    return [split_sentences(b) for b in blocks if b.strip()]


def cmd_ingest(_a) -> int:
    from .register import REGISTER_JSON, write
    d = write()
    hc = d["health_claims"]
    auth = [c for c in hc if c["status"] == "authorised"]
    parsed = [c for c in auth if c["conditions"] and c["conditions"][0]["kind"] != "unparsed"]
    nut = [n for n in d["nutrition_claims"] if n["thresholds"]]
    print(f"health claims: {len(hc)} rows ({len(auth)} authorised, {len(hc) - len(auth)} not authorised)")
    print(f"conditions of use turned into checks: {len(parsed)}/{len(auth)} authorised rows")
    print(f"nutrition claims with numeric thresholds: {len(nut)}/{len(d['nutrition_claims'])}")
    mg = next(c for c in auth if c["claim"] == "Magnesium contributes to a reduction of tiredness and fatigue")
    print(f"example {mg['row_id']}: {mg['claim']} -> {mg['conditions']}")
    print(f"wrote {REGISTER_JSON.relative_to(ROOT)}")
    return 0


def cmd_check(a) -> int:
    from .gate import LABELS, Gate
    from .product import load_product
    gate, product = Gate(), load_product(a.product)
    results = [gate.check_creative(c, product) for c in _read_creatives(a.scripts)]
    if a.json:
        json.dump({"product": product, "creatives": results}, sys.stdout, ensure_ascii=False)
        return 0
    for i, r in enumerate(results, 1):
        print(f"\ncreative {i}: {r['verdict']}")
        for s in r["sentences"]:
            print(f"  {s['verdict']:<5} {s['text']}")
            print(f"        {LABELS[s['cls']]}. {s['reason']}")
            if s["row"]:
                print(f"        register {s['row']['row_id']}: \"{s['row']['claim']}\"")
            for c in s["checks"]:
                print(f"        {'ok  ' if c['ok'] else 'FAIL'} {c['detail']}")
            if s["suggestion"]:
                print(f"        fix: {s['suggestion']}")
    return 0


def cmd_eval(a) -> int:
    from . import evaluate as E
    rc = 0
    for split in a.split:
        r = E.run(split)
        E.write(r, split)
        print(f"\n===== {split} =====")
        print(E.format_report(r))
        if a.strict:
            problems = _regressions(split, r)
            for msg in problems:
                print(f"STRICT FAIL {split}: {msg}")
            rc = rc or (1 if problems else 0)
    return rc


def _regressions(split: str, r: dict) -> list[str]:
    """dev must meet the targets. A held-out split must never be worse than its frozen first run
    (results/eval_<split>_first_run.json): the first run is the honest number, later runs only guard it."""
    from .register import ROOT as _root
    g = r["gate"]
    if split == "dev":
        return [] if r["targets_met"] else ["dev split misses the targets"]
    first = _root / "results" / f"eval_{split}_first_run.json"
    if not first.exists():
        return []
    f = json.loads(first.read_text())["gate"]
    eps = 1e-9
    out = []
    if g["recall_noncompliant"] < f["recall_noncompliant"] - eps:
        out.append(f"recall {g['recall_noncompliant']:.3f} < first run {f['recall_noncompliant']:.3f}")
    if g["false_block_authorised"] > f["false_block_authorised"] + eps:
        out.append(f"false-block {g['false_block_authorised']:.3f} > first run {f['false_block_authorised']:.3f}")
    if g["macro_f1"] < f["macro_f1"] - eps:
        out.append(f"macro-F1 {g['macro_f1']:.3f} < first run {f['macro_f1']:.3f}")
    return out


def cmd_select(_a) -> int:
    from . import simulate as S
    r = S.run()
    S.write(r)
    s = r["summary"]
    lo, hi = s["naive_top3_noncompliant_ci"]
    clo, chi = s["mean_score_cost_ci"]
    print(f"{s['products']} products x {s['variants_per_product']} variants x {s['seeds']} seeds")
    print(f"gate verdicts: {s['pass_rate']:.0%} PASS, {s['fix_rate']:.0%} FIX, {s['block_rate']:.0%} BLOCK")
    print(f"naive top-3 non-compliant: {s['naive_top3_noncompliant_share']:.0%} (95% CI {lo:.0%}-{hi:.0%})")
    print(f"gated top-3 non-compliant (gold labels): {s['gated_top3_noncompliant_share_gold']:.1%}")
    print(f"predicted score given up: {s['mean_score_cost_pct']:.1f}% (95% CI {clo:.1f}-{chi:.1f}%)")
    print(f"variant-level decision agrees with gold labels: {s['variant_decision_agreement']:.1%}")
    print(f"assumption: {s['assumption']}")
    print("sensitivity (slope = how strongly predicted score follows claim boldness):")
    for x in s["sensitivity"]:
        print(f"  slope {x['slope']:.2f}: naive top-3 non-compliant {x['naive_top3_noncompliant_share']:.0%}, "
              f"gated top-3 non-compliant {x['gated_top3_noncompliant_share_gold']:.0%}, "
              f"score given up {x['mean_score_cost_pct']:.1f}%")
    print(f"of the variants the gate passes, {s['pass_lines_noncompliant_gold']:.1%} are non-compliant by gold labels; "
          "ranking by predicted score concentrates them in the top 3")
    return 0


def cmd_export(_a) -> int:
    from .gate import CLASSES, LABELS, Gate
    from .product import all_products
    from .register import load
    WEB_DATA.mkdir(parents=True, exist_ok=True)
    res = ROOT / "results"
    for name in ("eval_test3", "eval_test3_first_run", "eval_test2", "eval_test2_first_run", "eval_test", "eval_test_first_run", "eval_dev", "select"):
        p = res / f"{name}.json"
        if p.exists():
            d = json.loads(p.read_text())
            if name == "select":
                d.pop("per_seed", None)
            (WEB_DATA / f"{name}.json").write_text(json.dumps(d, ensure_ascii=False))
    gate = Gate()
    products = all_products()
    examples = json.loads((ROOT / "data" / "examples.json").read_text())
    precomputed = {}
    for ex in examples:
        precomputed[ex["id"]] = gate.check_creative(ex["script"], products[ex["product"]])
    reg = load()
    auth = [c for c in reg["health_claims"] if c["status"] == "authorised"]
    meta = {
        "classes": CLASSES, "labels": LABELS, "products": products, "examples": examples, "precomputed": precomputed,
        "register": {"rows": len(reg["health_claims"]), "authorised": len(auth),
                     "parsed": sum(1 for c in auth if c["conditions"] and c["conditions"][0]["kind"] != "unparsed"),
                     "nutrition": len(reg["nutrition_claims"])},
    }
    (WEB_DATA / "app.json").write_text(json.dumps(meta, ensure_ascii=False))
    print(f"wrote {len(list(WEB_DATA.glob('*.json')))} files to {WEB_DATA.relative_to(ROOT)}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="claimsgate", description="GB health-claim and Meta-policy gate for generated ad copy")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("ingest").set_defaults(fn=cmd_ingest)
    c = sub.add_parser("check")
    c.add_argument("--product", required=True, help="product id in data/products or a path to a product JSON")
    c.add_argument("scripts", help="text file; creatives separated by blank lines or '---' ('-' = stdin)")
    c.add_argument("--json", action="store_true")
    c.set_defaults(fn=cmd_check)
    e = sub.add_parser("eval")
    e.add_argument("--split", nargs="+", default=["dev", "test", "test2", "test3"])
    e.add_argument("--strict", action="store_true", help="exit 1 if dev misses the targets or a held-out split is worse than its frozen first run")
    e.set_defaults(fn=cmd_eval)
    sub.add_parser("select").set_defaults(fn=cmd_select)
    sub.add_parser("export").set_defaults(fn=cmd_export)
    a = ap.parse_args(argv)
    return a.fn(a)
