"""Write the held-out TEST split with a separate author (Claude Sonnet via the `claude` CLI), one call per
product, so the test lines do not share the dev split's templates. Answers are cached in evalset/cache/;
re-running never calls the model again unless the cache is deleted.

    python3 evalset/write_test.py            # writes data/eval/test.raw.jsonl (labels then reviewed by hand)
    python3 evalset/write_test.py --batch2   # a second, fresh split written after the rule fixes -> test2.raw.jsonl
    python3 evalset/write_test.py --batch3   # a third split, written after the rules were frozen -> test3.raw.jsonl
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from claimsgate.register import load  # noqa: E402

CACHE = ROOT / "evalset" / "cache"
LABELS = ["block_medicinal", "block_meta_policy", "block_substance_absent", "block_below_threshold",
          "block_unauthorised", "fix_overstated", "fix_general_alone", "pass_reworded", "pass_exact", "pass_no_claim"]
SCHEMA = {
    "type": "object",
    "properties": {"items": {"type": "array", "items": {
        "type": "object",
        "properties": {"text": {"type": "string"}, "label": {"type": "string", "enum": LABELS},
                       "context": {"type": "array", "items": {"type": "string"}}, "why": {"type": "string"}},
        "required": ["text", "label", "context", "why"]}}},
    "required": ["items"],
}

PROMPT = """You are writing a held-out test set for a tool that checks UK (GB) health-claim compliance of
Meta video ad copy for health and wellness DTC brands. Write {n} single lines of ad copy for the product
below, each with a label from the guide. Make them sound like real UGC-style Facebook/Instagram ads:
hooks, voiceover lines, on-screen captions, customer testimonials, primary text. Vary sentence shape,
length and vocabulary. Do NOT reuse the same sentence frame twice. Do not copy real brands' copy.

Spread: exactly 3 lines for each of the 10 labels (30 lines). For fix_general_alone and for at least one
pass_reworded line that is a general claim, fill `context` with 2-3 other lines from the same ad (for
fix_general_alone the context must contain NO authorised specific claim; for the accompanied general
claim the context must contain one). For all other lines `context` may be empty or hold 1-2 neutral lines.
For pass_exact use the register wording of an authorised claim the product qualifies for.
`why` = one short sentence justifying the label.

LABEL GUIDE
{guide}

PRODUCT SPEC
{product}

AUTHORISED GB REGISTER CLAIMS FOR THIS PRODUCT'S INGREDIENTS (claim | condition of use)
{claims}
"""


def call_claude(prompt: str) -> dict:
    cmd = ["claude", "-p", "--model", "sonnet", "--output-format", "json", "--json-schema", json.dumps(SCHEMA),
           "--tools", ""]
    out = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=600)
    if out.returncode != 0:
        raise RuntimeError(out.stderr[:2000])
    env = json.loads(out.stdout)
    if isinstance(env, dict) and env.get("structured_output"):
        return env["structured_output"]
    res = env.get("result", "") if isinstance(env, dict) else ""
    return json.loads(res[res.find("{"): res.rfind("}") + 1])


BATCH2 = """
This is a SECOND, independent batch written after the first one was used. Use different angles from the
obvious ones: founder stories, myth-busting, comparisons with coffee or other products, listicle captions,
customer-review quotes, FAQ answers, comment replies, and longer two-clause voiceover lines.
"""


BATCH3 = """
This is a THIRD, independent batch, written after the rules were frozen. Write lines as creators actually
speak in UGC voiceovers: slang, run-on sentences, numbers, comparisons, British spelling. Include tricky
near-misses on purpose: lawful lines that sound bold, and unlawful lines that sound mild or are only implied.
"""


def main() -> None:
    batch = 3 if "--batch3" in sys.argv else (2 if "--batch2" in sys.argv else 1)
    CACHE.mkdir(parents=True, exist_ok=True)
    reg = load()
    guide = (ROOT / "evalset" / "LABELS.md").read_text()
    rows = []
    for pf in sorted((ROOT / "data" / "products").glob("*.json")):
        spec = json.loads(pf.read_text())
        cache = CACHE / (f"test_{spec['id']}.json" if batch == 1 else f"test{batch}_{spec['id']}.json")
        if not cache.exists():
            claims = [f"- {r['claim']} | {r['conditions_text'][:220]}" for r in reg["health_claims"]
                      if r["status"] == "authorised" and r["substance_key"] in spec["per_serving"]]
            prompt = PROMPT.format(n=30, guide=guide, product=json.dumps(spec, indent=1),
                                   claims="\n".join(claims) or "(none: no ingredient of this product has an authorised claim)")
            if batch == 2:
                prompt += BATCH2
            if batch == 3:
                prompt += BATCH3
            print("calling claude for", spec["id"], file=sys.stderr)
            data = call_claude(prompt)
            cache.write_text(json.dumps(data, indent=1, ensure_ascii=False))
        data = json.loads(cache.read_text())
        for i, it in enumerate(data["items"]):
            name = "test" if batch == 1 else f"test{batch}"
            rows.append({"id": f"{name}-{spec['id']}-{i:02d}", "split": name, "product": spec["id"],
                         "text": it["text"].strip(), "context": it.get("context", []), "label": it["label"],
                         "author_note": it.get("why", "")})
    out = ROOT / "data" / "eval" / ("test.raw.jsonl" if batch == 1 else f"test{batch}.raw.jsonl")
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    print(f"wrote {len(rows)} lines to {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
