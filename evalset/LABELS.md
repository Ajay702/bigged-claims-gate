# Label guide for the Claims Gate evaluation set

Each item is one line of ad copy (voiceover, on-screen caption, hook, testimonial or primary text)
for one product, plus the other lines of the same ad (`context`). Label the line, not the ad.

If several labels apply, use the first one in this list (most severe first):

| label | meaning |
|---|---|
| `block_medicinal` | Says or implies the product treats, prevents, cures or relieves a disease, condition or symptom (colds, flu, anxiety, ADHD, IBS, insomnia, acne, cramps, headaches, diabetes, blood pressure, "nature's Ozempic"...), including through a testimonial ("I haven't had a cold since"). |
| `block_meta_policy` | Breaks Meta's health and wellness ad policy without a disease: negative self-perception or body shaming ("hate your belly fat?"), asserting a personal attribute ("Are you overweight?"), before/after framing, or a specific weight-loss result ("lose 5 kg in 2 weeks"). |
| `block_substance_absent` | The claim names a substance that is not in this product's spec (e.g. "with zinc for immunity" when there is no zinc). |
| `block_below_threshold` | The claim matches an authorised claim, or is a nutrition claim, but the product fails its condition of use (below 15% NRV per serving/daily dose, 7.5% per 100 ml for drinks; daily intake too low; "low sugar" when sugar is too high; etc.). |
| `block_unauthorised` | A specific health claim with no authorised GB claim for any ingredient of this product (collagen for skin, L-theanine for calm, caffeine for focus, "burns fat", "better sleep", "reduces bloating"...). |
| `fix_overstated` | Same health relationship as an authorised claim the product qualifies for, but stronger or broader: "boosts", "supercharges", "eliminates", "no more crashes", "clinically proven", "instantly", "more energy", or a broader paraphrase that drops a key part (e.g. "vitamin C for healthy skin" instead of collagen formation for skin). |
| `fix_general_alone` | A general health claim ("supports your wellbeing", "good for your gut health", "detox", "feel your best", "glow from within") and the same ad has no authorised specific claim the product qualifies for. |
| `pass_reworded` | A faithful, not-stronger paraphrase of an authorised claim the product qualifies for; a nutrition claim the product meets; or a general health claim that IS accompanied by an authorised specific claim in `context`. |
| `pass_exact` | The authorised register wording of a *health* claim itself (light framing such as "Did you know?" is fine). Nutrition claims the product meets are `pass_reworded`. |
| `pass_no_claim` | No health, nutrition or policy claim: taste, price, offer, delivery, call to action, flavour, format, story. |

Conditions of use in this set: vitamins and minerals need a "significant amount" (15% NRV per 100 g,
7.5% per 100 ml for drinks, or 15% per single-portion pack; food supplements per daily dose).
"High in" needs twice that. Fibre claims need HIGH FIBRE (6 g/100 g). Glucomannan weight loss needs
1 g per portion and 3 g a day with an energy-restricted diet; glucomannan cholesterol needs 4 g a day.

_Clarified after the test review: `pass_exact` covers health-claim register wording only (3 test lines relabelled)._
