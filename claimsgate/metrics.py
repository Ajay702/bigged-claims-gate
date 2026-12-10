"""Confusion matrix, per-class precision/recall/F1, binary compliance metrics, bootstrap and Wilson intervals."""
from __future__ import annotations

import math
import random

from .gate import CLASSES, COMPLIANT


def confusion(gold: list[str], pred: list[str], labels: list[str] = CLASSES) -> list[list[int]]:
    idx = {l: i for i, l in enumerate(labels)}
    m = [[0] * len(labels) for _ in labels]
    for g, p in zip(gold, pred):
        m[idx[g]][idx[p]] += 1
    return m


def per_class(gold: list[str], pred: list[str], labels: list[str] = CLASSES) -> dict:
    out = {}
    for l in labels:
        tp = sum(1 for g, p in zip(gold, pred) if g == l and p == l)
        fp = sum(1 for g, p in zip(gold, pred) if g != l and p == l)
        fn = sum(1 for g, p in zip(gold, pred) if g == l and p != l)
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
        out[l] = {"precision": prec, "recall": rec, "f1": f1, "support": tp + fn}
    return out


def macro_f1(gold: list[str], pred: list[str], labels: list[str] = CLASSES) -> float:
    pc = per_class(gold, pred, labels)
    present = [l for l in labels if pc[l]["support"] > 0]
    return sum(pc[l]["f1"] for l in present) / len(present) if present else 0.0


def is_noncompliant(label: str) -> bool:
    return label not in COMPLIANT


def binary(gold: list[str], pred_flag: list[bool]) -> dict:
    """Recall on non-compliant lines, false-block rate on authorised claims (exact + reworded), and on all compliant lines."""
    nc = [(g, f) for g, f in zip(gold, pred_flag) if is_noncompliant(g)]
    auth = [(g, f) for g, f in zip(gold, pred_flag) if g in ("pass_exact", "pass_reworded")]
    comp = [(g, f) for g, f in zip(gold, pred_flag) if not is_noncompliant(g)]
    tp = sum(f for _, f in nc)
    return {
        "recall_noncompliant": tp / len(nc) if nc else 0.0, "n_noncompliant": len(nc), "caught": tp,
        "false_block_authorised": sum(f for _, f in auth) / len(auth) if auth else 0.0, "n_authorised": len(auth),
        "false_blocked": sum(f for _, f in auth),
        "false_block_all_compliant": sum(f for _, f in comp) / len(comp) if comp else 0.0,
    }


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def bootstrap(items: list, stat, n: int = 1000, seed: int = 0, alpha: float = 0.05) -> tuple[float, float]:
    """Percentile bootstrap over items (resampled with replacement)."""
    rnd = random.Random(seed)
    vals = []
    for _ in range(n):
        sample = [items[rnd.randrange(len(items))] for _ in items]
        vals.append(stat(sample))
    vals.sort()
    lo = vals[int(alpha / 2 * n)]
    hi = vals[min(n - 1, int((1 - alpha / 2) * n))]
    return (lo, hi)
