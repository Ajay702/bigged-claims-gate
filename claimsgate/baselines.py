"""Two baselines the gate must beat.

B1  keyword blocklist, like generic ad-copy compliance checkers: flag a line if it contains any listed term.
B2  nearest-neighbour retrieval to the register: a claim-bearing line passes if it matches ANY authorised
    register wording (same retriever as the gate), with no strength check, no conditions of use, no
    product check and no general-claim rule. Lines with no claim pass.
Both baselines are binary (flag / don't flag), so they are compared on the binary metrics.
"""
from __future__ import annotations

import re

from .detect import analyse
from .lexicon import B1_BLOCKLIST
from .match import RegisterIndex
from .textnorm import concept_tokens, normalise

_B1 = re.compile(r"\b(?:" + "|".join(re.escape(w) for w in sorted(B1_BLOCKLIST, key=len, reverse=True)) + r")\b", re.I)


def b1_flags(text: str) -> bool:
    return bool(_B1.search(normalise(text)))


class B2:
    def __init__(self, index: RegisterIndex):
        self.index = index

    def flags(self, text: str) -> bool:
        sig = analyse(text)
        if not sig.claim_bearing:
            return False
        if sig.nutrition and not sig.health_concepts:
            return False                    # a nutrition claim looks like register language to a retriever
        hits = self.index.hits_any(concept_tokens(text), min_cov=0.999)
        return not hits
