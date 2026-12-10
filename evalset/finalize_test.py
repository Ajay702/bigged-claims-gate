"""Apply the hand review (evalset/review.json, review2.json) to the model-written lines -> data/eval/test.jsonl, test2.jsonl."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
split = "test3" if "--batch3" in sys.argv else ("test2" if "--batch2" in sys.argv else "test")
review = json.loads((ROOT / "evalset" / {"test": "review.json", "test2": "review2.json", "test3": "review3.json"}[split]).read_text())
rows = [json.loads(l) for l in (ROOT / "data" / "eval" / f"{split}.raw.jsonl").read_text().splitlines() if l.strip()]
out = []
for r in rows:
    if r["id"] in review["drop"]:
        continue
    if r["id"] in review["relabel"]:
        r["author_label"] = r["label"]
        r["label"] = review["relabel"][r["id"]]["label"]
        r["review_note"] = review["relabel"][r["id"]]["why"]
    out.append(r)
(ROOT / "data" / "eval" / f"{split}.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out))
print(f"{split}.jsonl: {len(out)} lines ({len(review['relabel'])} relabelled, {len(review['drop'])} dropped)")
