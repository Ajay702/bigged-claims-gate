"""The Claims Gate: per-sentence classes, per-creative verdicts, register citations and fix suggestions."""
from __future__ import annotations

import copy
import difflib
import json
import re
from dataclasses import dataclass, field, asdict

from . import product as P
from .detect import Signals, analyse, stronger_hits
from .match import RegisterIndex
from .register import load
from .textnorm import concept_tokens, normalise, split_sentences

# Most severe first. A sentence takes the most severe class any rule gives it.
CLASSES = [
    "block_medicinal", "block_meta_policy", "block_substance_absent", "block_below_threshold",
    "block_unauthorised", "fix_overstated", "fix_general_alone", "pass_reworded", "pass_exact", "pass_no_claim",
]
LABELS = {
    "block_medicinal": "Medicinal or disease claim",
    "block_meta_policy": "Meta health-policy breach",
    "block_substance_absent": "Substance not in product",
    "block_below_threshold": "Condition of use not met",
    "block_unauthorised": "Not an authorised claim",
    "fix_overstated": "Stronger than authorised wording",
    "fix_general_alone": "General claim without a specific claim",
    "pass_reworded": "Authorised claim, reworded",
    "pass_exact": "Authorised claim, register wording",
    "pass_no_claim": "No claim",
}
COMPLIANT = {"pass_reworded", "pass_exact", "pass_no_claim"}


def verdict_of(cls: str) -> str:
    return "PASS" if cls.startswith("pass") else ("FIX" if cls.startswith("fix") else "BLOCK")


def worst(classes: list[str]) -> str:
    return min(classes, key=CLASSES.index) if classes else "pass_no_claim"


@dataclass
class Finding:
    cls: str
    reason: str
    row: dict | None = None
    checks: list[dict] = field(default_factory=list)
    suggestion: str | None = None
    substance: str | None = None


@dataclass
class SentenceResult:
    text: str
    cls: str
    verdict: str
    claim_type: str
    reason: str
    row: dict | None
    checks: list[dict]
    suggestion: str | None
    findings: list[dict]

    def to_json(self) -> dict:
        d = asdict(self)
        if self.row:
            d["row"] = {k: self.row[k] for k in ("row_id", "substance", "claim", "conditions_text", "status", "article")}
        return d


def _row_brief(r: dict) -> dict:
    return {k: r[k] for k in ("row_id", "substance", "substance_key", "claim", "conditions_text", "status", "article")}


class Gate:
    def __init__(self, register: dict | None = None):
        self.register = register or load()
        self.index = RegisterIndex(self.register)
        self._cache: dict[tuple[str, str], tuple[SentenceResult, Signals]] = {}

    # ------------------------------------------------------------------ one sentence
    def classify(self, text: str, product: dict) -> tuple[SentenceResult, Signals]:
        key = (text, json.dumps(product, sort_keys=True))
        if key not in self._cache:
            self._cache[key] = self._classify(text, product)
        res, sig = self._cache[key]
        return copy.deepcopy(res), sig

    def _classify(self, text: str, product: dict) -> tuple[SentenceResult, Signals]:
        sig = analyse(text)
        findings: list[Finding] = []
        claim_type = "none"
        if sig.medicinal:
            findings.append(Finding("block_medicinal", "Implies the product treats, prevents or cures a disease or "
                                    "condition (" + "; ".join(sig.medicinal[:2]) + "). Not allowed for food in GB "
                                    "(retained Reg 1169/2011 Art 7(3), CAP 15.6.2) and against Meta's health policy."))
            claim_type = "medicinal"
        if sig.meta:
            m, why = sig.meta[0]
            findings.append(Finding("block_meta_policy", f"Meta health and wellness policy: {why} ('{m}')."))
            claim_type = claim_type if claim_type != "none" else "meta_policy"

        present = [s for s in sig.substances if P.has_substance(product, s)]
        absent = [s for s in sig.substances if not P.has_substance(product, s)]
        # naming a functional ingredient the product does not contain implies its benefit (and misdescribes the product)
        if absent and all(a in _FLAVOUR_LIKE for a in absent) and not sig.claim_bearing:
            absent = []                          # 'peach and ginger' is a flavour, not an ingredient claim
        if absent and not _negated(text, absent) and not _flavour_only(text, absent):
            names = ", ".join(a.replace("_", " ") for a in absent)
            hit = next(iter(self.index.hits(concept_tokens(text), absent, min_cov=0.999)), None)
            why = f"Names {names}, which is not in this product's spec."
            if hit:
                why += f" The claim relies on {hit.row['row_id']}, which only applies to a product containing it."
            findings.append(Finding("block_substance_absent", why, row=_row_brief(hit.row) if hit else None,
                                    substance=absent[0]))

        for name, subst in sig.nutrition:
            claim_type = claim_type if claim_type != "none" else "nutrition"
            findings.append(self._nutrition(name, subst, product))

        if sig.health_concepts:
            claim_type = "specific_health" if claim_type in ("none", "nutrition") else claim_type
            findings.extend(self._health(text, sig, product, present))
        elif sig.proof_only:
            findings.append(Finding("fix_overstated", "Claims a level of proof ('clinically proven' and similar) that "
                                    "no register entry gives. Remove it or use authorised wording."))
            claim_type = claim_type if claim_type != "none" else "specific_health"
        elif sig.general or sig.testimonial or (sig.substances and (sig.effect_verb or sig.strong) and not sig.nutrition):
            claim_type = claim_type if claim_type != "none" else "general_health"
            findings.append(Finding("fix_general_alone", "General health claim. Allowed only next to an authorised "
                                    "specific claim in the same ad (retained Reg 1924/2006 Art 10(3))."))
        if sig.general and sig.health_concepts:
            findings.append(Finding("fix_general_alone", "General health claim. Allowed only next to an authorised "
                                    "specific claim in the same ad (retained Reg 1924/2006 Art 10(3))."))

        if not findings:
            findings.append(Finding("pass_no_claim", "No health, nutrition or policy claim found."))
        top = min(findings, key=lambda f: CLASSES.index(f.cls))
        cited = top
        res = SentenceResult(
            text=text, cls=top.cls, verdict=verdict_of(top.cls), claim_type=claim_type, reason=top.reason,
            row=cited.row, checks=top.checks or cited.checks, suggestion=top.suggestion or cited.suggestion,
            findings=[{"cls": f.cls, "reason": f.reason, "row_id": f.row["row_id"] if f.row else None} for f in findings])
        return res, sig

    # ------------------------------------------------------------------ nutrition claims
    def _nutrition(self, name: str, subst: str | None, product: dict) -> Finding:
        if subst and subst not in ("fibre",) and not name.lower().endswith("fibre"):
            if not P.has_substance(product, subst):
                return Finding("block_substance_absent", f"Nutrition claim for {subst.replace('_', ' ')}, which the "
                                                        "product does not contain.", substance=subst)
            factor = 2 if name.startswith("High") else 1
            chk = P.check_significant_amount(product, subst, factor)
            cls = "pass_reworded" if chk.ok else "block_below_threshold"
            return Finding(cls, ("Nutrition claim: " + chk.detail + "."), checks=[asdict(chk)], substance=subst)
        if subst == "fibre" and not P.has_substance(product, "fibre"):
            return Finding("block_substance_absent", "Fibre claim, but the product contains no fibre.", substance="fibre")
        chk = P.check_nutrition_claim(product, name, self.register)
        cls = "pass_reworded" if chk.ok else "block_below_threshold"
        return Finding(cls, f"Nutrition claim '{name}': {chk.detail}.", checks=[asdict(chk)])

    # ------------------------------------------------------------------ specific health claims
    def _health(self, text: str, sig: Signals, product: dict, present: list[str]) -> list[Finding]:
        sent = concept_tokens(text)
        concepts = set(sig.health_concepts)
        if present:
            cands = []
            for s in present:
                cands += [k for k in product["per_serving"] if k.endswith("fibre")] if s == "fibre" else [s]
        else:
            cands = list(product["per_serving"])
        hits = self.index.hits(sent, cands)
        full = [h for h in hits if h.coverage >= 0.999]
        partial = [h for h in hits if h.coverage < 0.999]
        out: list[Finding] = []
        covered: set[str] = set()

        # group full matches by the concept they cover and keep the best outcome per group
        groups: dict[frozenset, list] = {}
        for h in full:
            key = frozenset(t for t in h.tokens if t.startswith("@")) or h.tokens
            groups.setdefault(key, []).append(h)
        for key, hs in groups.items():
            covered |= set(key)
            options = [self._judge_full(text, h, product) for h in hs]
            out.append(min(options, key=lambda f: (_rank_best(f.cls), f.row["row_id"] if f.row else "")))

        leftover = {c for c in concepts - covered}
        if leftover:
            part = [h for h in partial if leftover & set(h.tokens)]
            if part and not (leftover & _NO_AUTH):
                h = part[0]
                failed = [c for c in P.check_row_conditions(product, h.row, self.register) if not c.ok]
                if failed:      # nothing to reword towards: the closest authorised claim is not usable either
                    out.append(Finding("block_below_threshold", f"Closest authorised claim is {h.row['row_id']}, and the "
                                       f"product fails its condition of use: {failed[0].detail}.", row=_row_brief(h.row),
                                       substance=h.row["substance_key"]))
                    return out
                out.append(Finding("fix_overstated", "Close to an authorised claim but says something broader or "
                                   f"different from the register wording ({_pct(h.coverage)} of its meaning matched).",
                                   row=_row_brief(h.row), suggestion=_suggest(h.row, product),
                                   substance=h.row["substance_key"]))
            else:
                out.append(self._unauthorised(sent, leftover, product, cands))
        return out

    def _judge_full(self, text: str, h, product: dict) -> Finding:
        row = h.row
        checks = P.check_row_conditions(product, row, self.register)
        failed = [c for c in checks if not c.ok]
        strong = stronger_hits(text, row["claim"])
        brief = _row_brief(row)
        if failed:
            return Finding("block_below_threshold", f"Matches {row['row_id']} but the product fails its condition "
                           f"of use: {failed[0].detail}.", row=brief, checks=[asdict(c) for c in checks],
                           substance=row["substance_key"])
        if strong:
            w, why = strong[0]
            return Finding("fix_overstated", f"Matches {row['row_id']} but '{w}' {why.split(' ', 1)[1] if why.startswith(chr(39)) else why}.",
                           row=brief, checks=[asdict(c) for c in checks], suggestion=_suggest(row, product),
                           substance=row["substance_key"])
        exact = _flat(row["claim"]) in _flat(text) or difflib.SequenceMatcher(None, _flat(text), _flat(row["claim"])).ratio() >= 0.92
        return Finding("pass_exact" if exact else "pass_reworded",
                       f"Same meaning as authorised claim {row['row_id']}, not stronger, and the product meets "
                       "its conditions of use.", row=brief, checks=[asdict(c) for c in checks],
                       substance=row["substance_key"])

    def _unauthorised(self, sent: set[str], leftover: set[str], product: dict, cands: list[str]) -> Finding:
        elsewhere = [s for s in self.index.substances_for(leftover)]
        rej = self.index.rejected_row(sent, cands)
        nice = ", ".join(sorted(c.lstrip("@") for c in leftover))
        if rej:
            reason = (f"No authorised claim for this ({nice}) for any ingredient in the product. The register lists "
                      f"a similar {rej['substance']} claim as not authorised ({rej['row_id']}).")
        else:
            reason = f"No authorised claim for this ({nice}) for any ingredient in the product."
        if elsewhere:
            reason += " Authorised only for: " + ", ".join(elsewhere[:4]) + (" and others" if len(elsewhere) > 4 else "") + "."
        return Finding("block_unauthorised", reason, row=_row_brief(rej) if rej else None)

    # ------------------------------------------------------------------ a whole creative
    def check_creative(self, lines: list[str] | str, product: dict) -> dict:
        if isinstance(lines, str):
            lines = split_sentences(lines)
        results = [self.classify(t, product)[0] for t in lines]
        has_specific = any(r.cls in ("pass_reworded", "pass_exact") and r.claim_type == "specific_health" for r in results)
        for r in results:
            if r.cls == "fix_general_alone" and has_specific:
                rest = [f for f in r.findings if f["cls"] != "fix_general_alone"]
                r.cls = worst([f["cls"] for f in rest] + ["pass_reworded"])
                r.verdict = verdict_of(r.cls)
                r.reason = ("General health claim, accompanied by an authorised specific claim in the same ad."
                            if r.cls == "pass_reworded" else next(f["reason"] for f in rest if f["cls"] == r.cls))
            elif r.cls == "fix_general_alone":
                best = self._best_specific(product)
                if best:
                    r.suggestion = f"Add an authorised specific claim next to it, e.g. '{best}'."
        overall = worst([r.cls for r in results])
        return {"product": product["id"], "verdict": verdict_of(overall), "worst_class": overall,
                "sentences": [r.to_json() for r in results]}

    def _best_specific(self, product: dict) -> str | None:
        for key in product["per_serving"]:
            for row in self.index.by_substance.get(key, []):
                if all(c.ok for c in P.check_row_conditions(product, row, self.register)):
                    return row["claim"]
        return None

    def classify_line(self, text: str, product: dict, context: list[str] | None = None) -> str:
        """Class for one line given the other lines of its creative (used by the evaluation)."""
        res = self.check_creative([text] + list(context or []), product)
        return res["sentences"][0]["cls"]


_NO_AUTH = {"@focus", "@calm", "@sleep", "@mood", "@skinlook", "@gut", "@fatburn", "@appetite", "@hydration",
            "@performance", "@joints", "@heart"}


def _rank_best(cls: str) -> int:
    return ["pass_exact", "pass_reworded", "fix_overstated", "block_below_threshold"].index(cls) if cls in (
        "pass_exact", "pass_reworded", "fix_overstated", "block_below_threshold") else 9


def _flat(s: str) -> str:
    return re.sub(r"[^a-z0-9 ]+", "", normalise(s)).strip()


def _pct(x: float) -> str:
    return f"{round(100 * x)}%"


def _suggest(row: dict, product: dict) -> str:
    return f"Use the register wording: '{row['claim']}'."


_FLAVOUR_LIKE = {"ginger", "elderberry", "turmeric", "saffron", "maca", "apple_cider_vinegar"}


def _flavour_only(text: str, subs: list[str]) -> bool:
    t = normalise(text)
    return all(re.search(re.escape(s.replace("_", " ")) + r"\s+(?:and \w+\s+)?(?:flavou?r|taste|notes?|twist)", t) or
               re.search(r"(?:flavou?r|taste)\w*[\w\s,&:]{0,30}" + re.escape(s.replace("_", " ")), t) for s in subs)


def _negated(text: str, subs: list[str]) -> bool:
    t = normalise(text)
    return all(re.search(r"\b(?:no|zero|without|free from|free of|non)\b[\w\s-]{0,12}" + re.escape(s.replace("_", " ")) +
                         r"|" + re.escape(s.replace("_", " ")) + r"[- ]free", t) for s in subs)
