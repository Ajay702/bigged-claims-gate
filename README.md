# Claims Gate for generated health ads

A check that runs between ad generation and Preflight-1. It finds every health or nutrition claim in a generated script, checks it against the official GB Nutrition and Health Claims register and the product's own formulation, and returns PASS / FIX / BLOCK. Each verdict cites the register row and names the condition that failed. Unofficial demo built from public information only; not affiliated with [Bigged](https://bigged.com).

## The problem
Bigged generates many variants and ships the 2–3 that Preflight-1 predicts will win on Meta. For a UK health brand, the bold lines a performance model favours ("boosts immunity", "no more 3pm crash", "lost 4 kg") are exactly the lines that get ads banned:
- ASA rulings on paid Facebook ads in 2025: [Myota](https://www.asa.org.uk/rulings/myota-gmbh-a25-1281264-myota-gmbh.html), [Humantra](https://www.asa.org.uk/rulings/humantra-uk-operations-ltd-a25-1315087-humantra-uk-operations-ltd.html), [The Clean Supps](https://www.asa.org.uk/rulings/the-clean-supps-llc-a25-1281257-the-clean-supps-llc.html), and [CMS on the wider ASA push](https://cms.law/en/gbr/legal-updates/wellness-brands-under-scrutiny-asa-draws-a-hard-line-on-mhra-regulated-claims).
- Only claims on the [GB NHC register](https://www.gov.uk/government/publications/nutrition-and-health-claims-from-1-january-2021) are allowed, and only when the product meets their conditions of use.
- Meta separately rejects ads that play on [personal health and appearance](https://transparency.meta.com/policies/ad-standards/objectionable-content/personal-health-and-appearance).

## Run it
```
npm install && npm run dev      # the page, with a live checker (Python 3 stdlib, no keys, works offline)
npm run check                   # unit tests + eval (strict) + selection simulation + export + UI build
python3 -m claimsgate check --product magnesium_b6_drink examples/magnesium_scripts.txt
```

## How it works (`claimsgate/`, stdlib Python)
- `xlsx.py`, `register.py` parse the two official XLSX files into `data/register.json`: 2,155 rows, 273 authorised. `conditions.py` turns the free-text conditions of use into checks (240 of 273 rows), for example "source of X" and "3 g glucomannan a day". It also parses the 30 nutrition claims ("low sugar", "high fibre") into numeric thresholds.
- `nrv.py` holds the Annex XIII NRV table. `product.py` checks a product spec against it: 15% NRV per 100 g or per pack, 7.5% per 100 ml for drinks, per daily dose for supplements.
- `detect.py` finds claim signals: named substances, effect verbs, testimonial and implied claims ("my knees stopped aching"), medicinal language, Meta-policy hooks (body shaming, personal attributes, before/after), and stronger-than-authorised words.
- `match.py` matches meaning with concept tokens: a phrase table maps wording to concepts ("knackered" → @fatigue), then IDF-weighted coverage against each register row.
- `gate.py` picks one of 10 classes per line (medicinal, Meta policy, substance not in product, condition not met, unauthorised, overstated, general claim alone, reworded, exact, no claim). It also applies the creative-level rule: a general claim ("supports wellbeing") needs an authorised specific claim the product qualifies for in the same ad.
- `simulate.py` runs 200 variants per product, picks the top 3 by score before and after the gate, and reports the score given up.

## Measured result (`results/`)
Labelled lines were written by `claude -p` (15 cached calls in `evalset/cache/`) from a brief based on public rules, then every label was checked by hand against `evalset/LABELS.md` before the engine saw them (`evalset/review*.json`). The rules were tuned only on the template dev split. Each held-out split was run once and its first-run numbers kept:

| split (n) | catches non-compliant | blocks lawful claims | macro-F1 |
|---|---|---|---|
| 1 (149), first run | 0.93 [0.88–0.97] | 0.07 [0.00–0.17] | 0.86 [0.80–0.91] |
| 2 (147), after fixing split 1 misses | 0.91 [0.86–0.96] | 0.07 [0.00–0.18] | 0.92 [0.88–0.96] |
| 3 (150), rules frozen | **0.93 [0.87–0.97]** | **0.04 [0.00–0.14]** | **0.91 [0.86–0.95]** |

Baselines on split 3: a keyword blocklist catches 0.20; register nearest-neighbour lookup catches 0.49 and blocks 0.15 of lawful claims. Brackets are 95% bootstrap intervals (1,000 resamples). My targets were ≥ 0.95 caught and ≤ 0.05 false blocks; the recall target was **not met**. The misses are body-shaming hooks with no claim words ("that spare tyre"), implied claims ("throat feeling scratchy? chew two"), and "zero calorie" not being read as a nutrition claim. `npm run check` fails if any split gets worse than its frozen first run.

Selection (synthetic score = 1.6 + 0.9 × claim boldness + noise, since Preflight-1 is not public): ranked by score alone, 100% of top-3 picks break a rule. After the gate, 41% still do, for 18% less predicted score. With no link between boldness and score, the figures are 69% before and 6% after the gate. The gap matters: 8% of the variants the gate passes are wrong, and a ranker that rewards boldness finds exactly those. Keep a person signing off the 3 picks.

## How it would plug into Bigged
Call `Gate().check_creative(lines, product)` on each generated script before ranking. Rank only PASS variants. Send FIX lines back to the generator with the suggested register wording. The only new input is the brand's product spec (amounts per serving, serving size, nutrition per 100 g/ml), which is on any label sheet.

## Limits
- The evaluation lines are synthetic, and real Bigged scripts will differ. The 5 products in `data/products/` are fictional.
- Matching is lexical, using a synonym table rather than an embedding model, so new slang can slip through.
- NRVs were transcribed by hand from Reg. 1169/2011 Annex XIII, because legislation.gov.uk did not respond during the build. 33 authorised rows have conditions that are not parsed and are flagged for a person.
- Scope is GB food and food supplement claims plus Meta's health policy. It does not cover the EU/NI register, cosmetics or medicines. This is not legal advice.

## Data and licence
Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/): the GB Nutrition and Health Claims register and its proprietary-claims annex (DHSC), in `data/raw/` (see `data/raw/ATTRIBUTION.md`). Code: MIT.
