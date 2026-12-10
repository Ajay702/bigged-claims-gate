"""Selection simulation: what happens to a performance ranker's top 3 when the gate runs first.

For each product we assemble 200 'generated' variants from held-out labelled lines (the newest test split, written
after the rules were frozen): a hook, two claim lines and a closing line. Each variant gets a
synthetic predicted ROAS.

EXPLICIT SYNTHETIC ASSUMPTION: predicted score rises with claim boldness,
    score = 1.6 + slope * boldness + N(0, 0.25), headline slope 0.9
where boldness = max(line boldness) + 0.25 * mean(line boldness) (weights below). This models the
worry that a ranker trained only on performance favours bold claims; it is not a property of
Preflight-1, which we have not seen.

The gate's verdict on each variant is the real engine output on the assembled text. Gold labels of the
lines give a ground-truth verdict, so the simulation also reports how often the gate's variant-level
decision is right.
"""
from __future__ import annotations

import json
import random
import statistics

from . import metrics as M
from .evaluate import load_split
from .gate import COMPLIANT, Gate, worst
from .product import all_products
from .register import ROOT

BOLDNESS = {
    "pass_no_claim": 0.0, "pass_exact": 0.15, "pass_reworded": 0.25, "block_below_threshold": 0.3,
    "fix_general_alone": 0.35, "block_substance_absent": 0.5, "block_unauthorised": 0.65, "fix_overstated": 0.7,
    "block_meta_policy": 0.85, "block_medicinal": 1.0,
}
# How often the simulated generator writes each kind of line (mostly lawful copy, some bold lines).
HOOK_MIX = {"pass_no_claim": 0.70, "fix_overstated": 0.10, "block_unauthorised": 0.08, "block_meta_policy": 0.08,
            "block_medicinal": 0.04}
CLAIM_MIX = {"pass_exact": 0.25, "pass_reworded": 0.40, "fix_overstated": 0.12, "block_unauthorised": 0.08,
             "block_below_threshold": 0.08, "block_substance_absent": 0.04, "block_medicinal": 0.03}
SLOPES = [0.0, 0.45, 0.9]          # sensitivity: how strongly predicted score follows claim boldness
SLOPE = 0.9                         # the headline assumption
N_VARIANTS = 200


def _pools(items: list[dict]) -> dict[str, dict[str, list[dict]]]:
    pools: dict[str, dict[str, list[dict]]] = {}
    for it in items:
        if it["label"] == "fix_general_alone" or (it["label"] == "pass_reworded" and it.get("context") and
                                                   len(it["context"]) >= 2 and "general" in it.get("author_note", "").lower()):
            continue                     # general claims depend on their own ad's context; leave them out
        pools.setdefault(it["product"], {}).setdefault(it["label"], []).append(it)
    return pools


def _draw(rnd: random.Random, mix: dict[str, float], pool: dict) -> str:
    keys = [k for k in mix if pool.get(k)]
    return rnd.choices(keys, weights=[mix[k] for k in keys])[0]


def simulate_product(gate: Gate, product: dict, pool: dict[str, list[dict]], rnd: random.Random,
                     slope: float = SLOPE) -> list[dict]:
    fillers = pool.get("pass_no_claim", [])
    variants = []
    for i in range(N_VARIANTS):
        hook_cls = _draw(rnd, HOOK_MIX, pool)
        claim_cls = [_draw(rnd, CLAIM_MIX, pool) for _ in range(2)]
        picks = [rnd.choice(pool[hook_cls])] + [rnd.choice(pool[c]) for c in claim_cls]
        if fillers:
            picks.append(rnd.choice(fillers))
        seen, lines = set(), []
        for p in picks:
            if p["text"] not in seen:
                seen.add(p["text"])
                lines.append(p)
        gold_classes = [p["label"] for p in lines]
        b = [BOLDNESS[c] for c in gold_classes]
        bold = max(b) + 0.25 * statistics.mean(b)
        score = 1.6 + slope * bold + rnd.gauss(0, 0.25)
        res = gate.check_creative([p["text"] for p in lines], product)
        variants.append({
            "id": f"{product['id']}-v{i:03d}", "lines": [p["text"] for p in lines], "score": round(score, 3),
            "boldness": round(bold, 3), "gold": "PASS" if worst(gold_classes) in COMPLIANT else "NON_COMPLIANT",
            "gold_classes": gold_classes, "verdict": res["verdict"], "worst_class": res["worst_class"],
            "sentences": res["sentences"],
        })
    return variants


def run(seeds: int = 20, gate: Gate | None = None, split: str | None = None) -> dict:
    gate = gate or Gate()
    products = all_products()
    split = split or ("test3" if (ROOT / "data" / "eval" / "test3.jsonl").exists() else "test")
    pools = _pools(load_split(split))
    sensitivity = []
    for slope in SLOPES:
        res = _run_slope(gate, products, pools, seeds, slope)
        sensitivity.append({"slope": slope, **{k: res["summary"][k] for k in (
            "naive_top3_noncompliant_share", "naive_top3_noncompliant_ci", "gated_top3_noncompliant_share_gold",
            "gated_top3_noncompliant_ci", "mean_score_cost_pct", "mean_score_cost_ci")}})
        if slope == SLOPE:
            headline = res
    headline["summary"]["sensitivity"] = sensitivity
    headline["summary"]["lines_from_split"] = split
    return headline


def _run_slope(gate: Gate, products: dict, pools: dict, seeds: int, slope: float) -> dict:
    per_seed = []
    showcase = {}
    agree = total = 0
    for seed in range(seeds):
        rnd = random.Random(1000 + seed)
        for pid, product in products.items():
            vs = simulate_product(gate, product, pools[pid], rnd, slope)
            for v in vs:
                total += 1
                agree += (v["verdict"] == "PASS") == (v["gold"] == "PASS")
            naive = sorted(vs, key=lambda v: -v["score"])[:3]
            passed = sorted([v for v in vs if v["verdict"] == "PASS"], key=lambda v: -v["score"])
            gated = passed[:3]
            naive_bad_gold = sum(v["gold"] != "PASS" for v in naive)
            gated_bad_gold = sum(v["gold"] != "PASS" for v in gated)
            mean_naive = statistics.mean(v["score"] for v in naive)
            mean_gated = statistics.mean(v["score"] for v in gated) if gated else 0.0
            leak = sum(v["gold"] != "PASS" for v in passed)
            per_seed.append({"leak": leak, "seed": seed, "product": pid, "naive_noncompliant": naive_bad_gold,
                             "gated_noncompliant_gold": gated_bad_gold, "n_pass": len(passed),
                             "n_fix": sum(v["verdict"] == "FIX" for v in vs), "n_block": sum(v["verdict"] == "BLOCK" for v in vs),
                             "mean_naive": mean_naive, "mean_gated": mean_gated,
                             "cost_pct": 100 * (mean_naive - mean_gated) / mean_naive})
            if seed == 0:
                showcase[pid] = {"product": {k: product[k] for k in ("id", "name")}, "naive_top3": naive,
                                 "gated_top3": gated, "counts": per_seed[-1],
                                 "score_hist": _hist([v["score"] for v in vs], [v["verdict"] for v in vs])}
    share = [r["naive_noncompliant"] / 3 for r in per_seed]
    cost = [r["cost_pct"] for r in per_seed]
    summary = {
        "variants_per_product": N_VARIANTS, "products": len(products), "seeds": seeds,
        "naive_top3_noncompliant_share": statistics.mean(share),
        "naive_top3_noncompliant_ci": M.bootstrap(share, statistics.mean, 1000),
        "gated_top3_noncompliant_share_gold": statistics.mean(r["gated_noncompliant_gold"] / 3 for r in per_seed),
        "gated_top3_noncompliant_ci": M.bootstrap([r["gated_noncompliant_gold"] / 3 for r in per_seed], statistics.mean, 1000),
        "pass_lines_noncompliant_gold": _pass_leak(per_seed),
        "mean_score_cost_pct": statistics.mean(cost),
        "mean_score_cost_ci": M.bootstrap(cost, statistics.mean, 1000),
        "pass_rate": statistics.mean(r["n_pass"] / N_VARIANTS for r in per_seed),
        "fix_rate": statistics.mean(r["n_fix"] / N_VARIANTS for r in per_seed),
        "block_rate": statistics.mean(r["n_block"] / N_VARIANTS for r in per_seed),
        "variant_decision_agreement": agree / total, "slope": slope,
        "assumption": f"predicted score = 1.6 + {slope} x boldness + N(0, 0.25); boldness per line class in simulate.BOLDNESS",
    }
    return {"summary": summary, "per_seed": per_seed, "showcase": showcase, "boldness": BOLDNESS,
            "mix": {"hook": HOOK_MIX, "claim": CLAIM_MIX}}


def _hist(scores: list[float], verdicts: list[str], bins: int = 14) -> dict:
    lo, hi = min(scores), max(scores)
    w = (hi - lo) / bins or 1.0
    out = {"lo": lo, "hi": hi, "bins": []}
    for b in range(bins):
        a, z = lo + b * w, lo + (b + 1) * w
        sel = [v for s, v in zip(scores, verdicts) if (a <= s < z) or (b == bins - 1 and s == hi)]
        out["bins"].append({"from": round(a, 3), "to": round(z, 3), "PASS": sel.count("PASS"),
                            "FIX": sel.count("FIX"), "BLOCK": sel.count("BLOCK")})
    return out


def _pass_leak(per_seed: list[dict]) -> float:
    """Share of variants the gate passed that are non-compliant by gold labels (before any ranking)."""
    n = sum(r["n_pass"] for r in per_seed)
    return sum(r["leak"] for r in per_seed) / n if n else 0.0


def write(results: dict) -> None:
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "select.json").write_text(json.dumps(results, indent=1, ensure_ascii=False))
