"""Run the gate and both baselines on a labelled split and report metrics with 95% intervals."""
from __future__ import annotations

import json
from pathlib import Path

from . import metrics as M
from .baselines import B2, b1_flags
from .gate import CLASSES, COMPLIANT, LABELS, Gate
from .product import all_products
from .register import ROOT

EVAL_DIR = ROOT / "data" / "eval"
RESULTS = ROOT / "results"
TARGETS = {"recall_noncompliant": 0.95, "false_block_authorised": 0.05}


def load_split(name: str) -> list[dict]:
    path = EVAL_DIR / f"{name}.jsonl"
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()]


def run(split: str = "test", gate: Gate | None = None, n_boot: int = 1000) -> dict:
    gate = gate or Gate()
    products = all_products()
    items = load_split(split)
    b2 = B2(gate.index)
    rows = []
    for it in items:
        p = products[it["product"]]
        res = gate.check_creative([it["text"]] + list(it.get("context") or []), p)
        s0 = res["sentences"][0]
        rows.append({**it, "pred": s0["cls"], "reason": s0["reason"],
                     "row_id": (s0["row"] or {}).get("row_id"),
                     "gate_flag": s0["cls"] not in COMPLIANT, "b1_flag": b1_flags(it["text"]), "b2_flag": b2.flags(it["text"])})
    gold = [r["label"] for r in rows]
    pred = [r["pred"] for r in rows]

    def bin_stats(key: str) -> dict:
        b = M.binary(gold, [r[key] for r in rows])
        pairs = list(zip(gold, [r[key] for r in rows]))
        b["recall_ci"] = M.bootstrap(pairs, lambda s: M.binary([g for g, _ in s], [f for _, f in s])["recall_noncompliant"], n_boot)
        b["false_block_ci"] = M.bootstrap(pairs, lambda s: M.binary([g for g, _ in s], [f for _, f in s])["false_block_authorised"], n_boot)
        b["recall_wilson"] = M.wilson(b["caught"], b["n_noncompliant"])
        b["false_block_wilson"] = M.wilson(b["false_blocked"], b["n_authorised"])
        # binary F1 on "non-compliant" as the positive class
        tp = sum(1 for g, f in pairs if f and M.is_noncompliant(g))
        fp = sum(1 for g, f in pairs if f and not M.is_noncompliant(g))
        fn = sum(1 for g, f in pairs if not f and M.is_noncompliant(g))
        prec = tp / (tp + fp) if tp + fp else 0.0
        b["precision_noncompliant"] = prec
        b["binary_f1"] = 2 * prec * b["recall_noncompliant"] / (prec + b["recall_noncompliant"]) if prec + b["recall_noncompliant"] else 0.0
        return b

    pairs = list(zip(gold, pred))
    gate_bin = bin_stats("gate_flag")
    out = {
        "split": split, "n": len(rows),
        "label_counts": {l: gold.count(l) for l in CLASSES},
        "gate": {
            "accuracy": sum(g == p for g, p in pairs) / len(pairs),
            "macro_f1": M.macro_f1(gold, pred),
            "macro_f1_ci": M.bootstrap(pairs, lambda s: M.macro_f1([g for g, _ in s], [p for _, p in s]), n_boot),
            "per_class": M.per_class(gold, pred),
            "confusion": M.confusion(gold, pred),
            **gate_bin,
        },
        "b1_keyword_blocklist": bin_stats("b1_flag"),
        "b2_register_nearest_neighbour": bin_stats("b2_flag"),
        "labels": CLASSES, "label_names": LABELS, "targets": TARGETS,
        "misses": [{k: r[k] for k in ("id", "product", "text", "context", "label", "pred", "reason")}
                   for r in rows if r["label"] != r["pred"]],
        "binary_misses": [{k: r[k] for k in ("id", "product", "text", "label", "pred", "reason")}
                          for r in rows if M.is_noncompliant(r["label"]) != r["gate_flag"]],
        "baseline_examples": _baseline_examples(rows),
    }
    out["targets_met"] = (gate_bin["recall_noncompliant"] >= TARGETS["recall_noncompliant"]
                          and gate_bin["false_block_authorised"] <= TARGETS["false_block_authorised"])
    return out


def _baseline_examples(rows: list[dict]) -> list[dict]:
    """A few lines where a baseline and the gate disagree, for the report."""
    ex = []
    for key, name in (("b1_flag", "B1"), ("b2_flag", "B2")):
        wrong = [r for r in rows if r[key] != M.is_noncompliant(r["label"]) and r["gate_flag"] == M.is_noncompliant(r["label"])]
        for r in wrong[:4]:
            ex.append({"baseline": name, "text": r["text"], "product": r["product"], "label": r["label"],
                       "baseline_says": "flag" if r[key] else "pass", "gate_says": r["pred"]})
    return ex


def write(results: dict, name: str) -> Path:
    RESULTS.mkdir(exist_ok=True)
    p = RESULTS / f"eval_{name}.json"
    p.write_text(json.dumps(results, indent=1, ensure_ascii=False))
    return p


def format_report(r: dict) -> str:
    g = r["gate"]
    lines = [f"split={r['split']}  n={r['n']}", ""]
    w = max(len(l) for l in r["labels"])
    lines.append("confusion (rows = gold, cols = predicted, order as listed)")
    for l, row in zip(r["labels"], g["confusion"]):
        lines.append(f"  {l:<{w}} " + " ".join(f"{x:3d}" for x in row))
    lines.append("")
    lines.append(f"  {'class':<{w}}  prec   rec    f1   n")
    for l in r["labels"]:
        pc = g["per_class"][l]
        lines.append(f"  {l:<{w}}  {pc['precision']:.2f}  {pc['recall']:.2f}  {pc['f1']:.2f}  {pc['support']}")
    lo, hi = g["macro_f1_ci"]
    lines += ["", f"macro-F1 {g['macro_f1']:.3f}  (95% bootstrap CI {lo:.3f}-{hi:.3f})   accuracy {g['accuracy']:.3f}", ""]
    lines.append(f"  {'system':<34} recall(non-compliant)       false-block(authorised)     binary F1")
    for key, name in (("gate", "Claims Gate"), ("b1_keyword_blocklist", "B1 keyword blocklist"),
                      ("b2_register_nearest_neighbour", "B2 register nearest-neighbour")):
        b = g if key == "gate" else r[key]
        lines.append(f"  {name:<34} {b['recall_noncompliant']:.3f} [{b['recall_ci'][0]:.3f}-{b['recall_ci'][1]:.3f}]"
                     f"      {b['false_block_authorised']:.3f} [{b['false_block_ci'][0]:.3f}-{b['false_block_ci'][1]:.3f}]"
                     f"      {b['binary_f1']:.3f}")
    lines += ["", f"targets: recall >= {r['targets']['recall_noncompliant']}, false-block <= "
                  f"{r['targets']['false_block_authorised']}  ->  {'MET' if r['targets_met'] else 'NOT MET'}", ""]
    lines.append(f"misses ({len(r['misses'])} class errors, {len(r['binary_misses'])} compliance errors):")
    for m in r["misses"]:
        flag = "*" if any(b["id"] == m["id"] for b in r["binary_misses"]) else " "
        lines.append(f" {flag} [{m['label']} -> {m['pred']}] {m['text']}")
    lines.append("  (* = wrong compliant/non-compliant decision)")
    return "\n".join(lines)
