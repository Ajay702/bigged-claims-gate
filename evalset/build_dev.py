"""Build the DEV split from hand-written templates and slot fillers (deterministic, seed 7).

The rules were tuned on this split only. The TEST split is written separately (evalset/write_test.py)
so its sentence frames are not these templates.

    python3 evalset/build_dev.py     # writes data/eval/dev.jsonl
"""
from __future__ import annotations

import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PER_CLASS = 7

FILLER = ["Tastes like sparkling lemonade.", "Free UK delivery on orders over £25.", "Tap the link to try it.",
          "New flavour: blood orange and ginger.", "Subscribe and save 20% on every order.",
          "Made in small batches in Manchester.", "Our founder started this in her kitchen.",
          "Join 40,000 people who switched this year.", "Vegan, gluten free and recyclable can.",
          "Cancel your subscription any time.", "Rated 4.8 stars by 3,200 customers.", "Shop now while stocks last.",
          "I keep a pack in my desk drawer.", "Pop one in your gym bag.", "No artificial colours or flavours.",
          "This is the one I actually reorder.", "Use code SPRING for 15% off your first box."]

MEDICINAL = ["Say goodbye to {c} for good.", "Since I started taking it my {c} has calmed right down.",
             "The natural way to beat {c}.", "Finally something that actually helps with my {c}.",
             "Doctors hate this simple fix for {c}.", "Nature's answer to {d}.", "Works like {d}, without the prescription.",
             "I haven't had a single cold all winter.", "Your secret weapon against cold and flu season.",
             "Heals your gut from the inside out."]
CONDITIONS = ["anxiety", "IBS", "insomnia", "brain fog and ADHD symptoms", "migraines", "period cramps", "acne",
              "bloating and constipation", "high blood pressure", "joint pain"]
DRUGS = ["Ozempic", "a GLP-1 jab", "antidepressants", "sleeping pills"]
META = ["Hate your belly fat?", "Are you overweight and tired of it?", "Before and after: 30 days on the drink.",
        "Lose 5 kg in just 2 weeks.", "Still embarrassed to take your top off at the beach?",
        "Day 1 vs day 30, swipe to see my results.", "Struggling with your weight? This is for you.",
        "Drop 2 dress sizes by summer.", "Ashamed of your muffin top?", "Flat tummy in 14 days, guaranteed."]
GENERAL = ["Supports your overall wellbeing.", "Good for your gut health.", "A daily ritual for your wellness.",
           "Nourish your body from the inside out.", "Feel your best, every single day.", "Your body will thank you.",
           "Glow from within.", "A gentle daily detox.", "The healthy habit you'll actually keep.",
           "Made to help you feel your best self."]

P = {
    "magnesium_b6_drink": {
        "exact": ["Magnesium contributes to a reduction of tiredness and fatigue",
                  "Vitamin B6 contributes to normal psychological function",
                  "Magnesium contributes to normal muscle function",
                  "Vitamin B6 contributes to the normal function of the immune system"],
        "reworded": ["Magnesium helps reduce tiredness and fatigue.", "With magnesium to help you feel less tired.",
                     "Vitamin B6 supports normal psychological function.", "Magnesium supports normal muscle function.",
                     "B6 plays a part in normal energy-yielding metabolism.", "Magnesium helps keep your electrolyte balance normal.",
                     "Vitamin B6 helps your immune system work normally.", "Sugar free, with magnesium and B6.",
                     "Only 20 calories a can and low in sugar.", "A source of magnesium in every can."],
        "overstated": ["Magnesium boosts your energy all day long.", "Supercharge your energy levels with magnesium.",
                       "Vitamin B6 boosts your immune system.", "No more 3pm crashes, ever.", "Magnesium eliminates fatigue.",
                       "Clinically proven to fight tiredness.", "Instantly melts away tiredness.",
                       "Magnesium boosts your metabolism.", "Maximise your muscle function with magnesium."],
        "below": ["Zero calories, zero guilt.", "Calorie free and delicious.", "Calorie-free refreshment after a long day."],
        "absent": ["With zinc to support your immune system.", "Packed with vitamin C for immunity.",
                   "Ashwagandha helps you feel calmer.", "Iron helps reduce tiredness.", "Added vitamin D for strong bones.",
                   "Melatonin helps you fall asleep faster.", "L-theanine to help you unwind."],
        "unauth": ["Helps you sleep deeper.", "Melts away stress after work.", "Improves your mood in minutes.",
                   "Your new pre-bed calm drink.", "Reduces bloating overnight.", "Supports deeper, restful sleep.",
                   "Helps you stay focused all evening."],
    },
    "vitamin_c_zinc_gummy": {
        "exact": ["Vitamin C contributes to the normal function of the immune system",
                  "Vitamin C contributes to the reduction of tiredness and fatigue",
                  "Vitamin C contributes to the protection of cells from oxidative stress",
                  "Vitamin C contributes to normal collagen formation for the normal function of skin"],
        "reworded": ["Vitamin C helps your immune system work normally.", "With vitamin C to support normal immune function.",
                     "Vitamin C helps reduce tiredness and fatigue.", "Vitamin C helps protect your cells from oxidative stress.",
                     "High in vitamin C.", "Vitamin C helps your body absorb iron.", "Two gummies give you a source of vitamin C.",
                     "Vitamin C supports normal collagen formation for healthy skin."],
        "overstated": ["Vitamin C boosts your immunity.", "Supercharge your immune system with vitamin C.",
                       "Vitamin C for bulletproof immunity, clinically proven.", "Vitamin C instantly beats tiredness.",
                       "Maximum immune support in every gummy.", "Vitamin C for healthier skin.", "Strengthen your immune system with vitamin C."],
        "below": ["Zinc contributes to the normal function of the immune system.", "Zinc helps keep your immune system working normally.",
                  "A source of zinc in every gummy.", "Low in sugar, high in goodness.", "Zinc supports normal skin, hair and nails.",
                  "Zinc contributes to normal cognitive function.", "Zinc helps maintain normal bones."],
        "absent": ["With vitamin D for your immune system.", "Elderberry helps support your immunity.",
                   "Added B12 to fight tiredness.", "Echinacea to keep your immune system working.", "Iron for normal energy levels.",
                   "Selenium helps protect your cells.", "With magnesium to reduce tiredness."],
        "unauth": ["Helps you bounce back faster after a late night.", "Keeps your gut happy and calm.",
                   "Gives you a natural mood lift.", "Helps you sleep better through winter.", "Supports your joints.",
                   "Helps you recover faster after workouts.", "Reduces bloating."],
    },
    "fibre_powder": {
        "exact": ["Oat grain fibre contributes to an increase in faecal bulk"],
        "reworded": ["High in fibre.", "Oat fibre helps increase faecal bulk.", "Rich in fibre, with 6.5 g per scoop.",
                     "Oat grain fibre contributes to more faecal bulk.", "A high fibre start to your morning.",
                     "Fibre-rich and easy to mix into yoghurt.", "Oat fibre supports an increase in faecal bulk.",
                     "Packed with fibre."],
        "overstated": ["Oat fibre boosts your faecal bulk.", "Oat fibre dramatically increases faecal bulk, guaranteed.",
                       "Clinically proven fibre blend.", "Oat fibre instantly increases faecal bulk.", "Oat fibre bulks you up like nothing else.",
                       "Oat fibre for maximum faecal bulk.",
                       "Supercharge your faecal bulk with oat fibre."],
        "below": ["Glucomannan helps you lose weight as part of a calorie-controlled diet.",
                  "Glucomannan supports normal blood cholesterol levels.", "Low fat and high fibre.", "High protein and high fibre.",
                  "Glucomannan contributes to weight loss in the context of an energy restricted diet.",
                  "Glucomannan helps maintain normal cholesterol.", "Low fat, low sugar, all fibre.",
                  "Glucomannan helps you lose weight.", "Glucomannan for fast weight loss."],
        "absent": ["With probiotics for your gut.", "Psyllium helps keep you regular.", "Apple cider vinegar supports your metabolism.",
                   "Inulin feeds your good bacteria.", "Added magnesium to reduce tiredness.", "Green tea extract for a faster metabolism.",
                   "Chromium helps steady your blood sugar."],
        "unauth": ["Burns fat while you sleep.", "Crushes your cravings between meals.", "Keeps you fuller for longer.",
                   "Reduces bloating in days.", "Supports smoother digestion.", "Torches belly fat.", "Helps curb your appetite."],
    },
    "caffeine_theanine_drink": {
        "exact": [],
        "reworded": ["Sugar free, with no artificial sweeteners.", "Zero sugar.", "Calorie free.", "Energy-free and sugar free."],
        "overstated": [],
        "below": ["Vitamin B12 contributes to the reduction of tiredness and fatigue.", "B12 helps reduce tiredness.",
                  "With vitamin B12 for normal energy-yielding metabolism.", "B12 supports normal psychological function.",
                  "A source of vitamin B12.", "Vitamin B12 helps your immune system work normally.",
                  "B12 for less tiredness in the afternoon."],
        "absent": ["With magnesium for normal muscle function.", "Lion's mane for a sharper brain.", "Ginseng for natural energy.",
                   "With creatine to power your workouts.", "Rhodiola helps you handle stress.", "Vitamin C supports your immune system.",
                   "Added zinc for normal cognitive function."],
        "unauth": ["Laser focus without the jitters.", "L-theanine helps you stay calm under pressure.",
                   "Caffeine helps increase your alertness.", "Calm, clean focus for deep work.",
                   "Sharper focus in 20 minutes.", "Caffeine boosts your workout performance.", "Helps you concentrate for longer."],
    },
    "collagen_beauty_drink": {
        "exact": ["Vitamin C contributes to normal collagen formation for the normal function of skin",
                  "Vitamin C contributes to the protection of cells from oxidative stress",
                  "Vitamin C contributes to the reduction of tiredness and fatigue"],
        "reworded": ["Vitamin C helps normal collagen formation for the normal function of your skin.",
                     "With vitamin C, which supports normal collagen formation for skin.", "High in protein.",
                     "Vitamin C helps protect your cells from oxidative stress.", "Vitamin C helps reduce tiredness and fatigue.",
                     "Vitamin C supports normal immune function."],
        "overstated": ["Vitamin C for healthy skin.", "Vitamin C boosts your collagen production for skin.",
                       "Vitamin C supercharges collagen formation for skin.", "Vitamin C maximises collagen formation for skin.",
                       "Vitamin C instantly protects your cells from oxidative stress.", "Vitamin C boosts your immune system.",
                       "Clinically proven vitamin C formula."],
        "below": ["Biotin contributes to the maintenance of normal hair.", "Biotin helps keep your skin normal.",
                  "Biotin supports normal hair.", "Low in sugar.", "Supports healthy hair and skin.", "A source of biotin.",
                  "With biotin for normal skin."],
        "absent": ["Hyaluronic acid for plumper skin.", "With zinc for normal hair and nails.", "Added vitamin E to protect your cells.",
                   "Selenium supports normal hair and nails.", "With vitamin A for normal skin.", "Glutathione for brighter skin.",
                   "Copper for normal hair pigmentation."],
        "unauth": ["Collagen for glowing, younger-looking skin.", "Smooths fine lines in 4 weeks.", "Collagen supports healthy joints.",
                   "Collagen helps your skin look plumper.", "Reduces wrinkles naturally.", "Collagen strengthens your nails.",
                   "Collagen keeps your skin firm and bouncy."],
    },
}


def build(seed: int = 7) -> list[dict]:
    rnd = random.Random(seed)
    rows = []

    def add(pid, text, label, context=None):
        rows.append({"id": f"dev-{pid}-{len(rows):03d}", "split": "dev", "product": pid, "text": text,
                     "context": context or rnd.sample(FILLER, 2), "label": label})

    for pid, f in P.items():
        for c in rnd.sample(f["exact"], min(len(f["exact"]), 4)):
            add(pid, rnd.choice(["{}.", "Did you know? {}.", "Here's the science bit: {}."]).format(c), "pass_exact")
        for t in rnd.sample(f["reworded"], min(PER_CLASS, len(f["reworded"]))):
            add(pid, t, "pass_reworded")
        specific = next(iter(f["exact"] + [r for r in f["reworded"] if "fibre" in r.lower() or "sugar" in r.lower()]), None)
        if specific and pid != "caffeine_theanine_drink":
            for g in rnd.sample(GENERAL, 2):     # general claim accompanied by an authorised specific claim
                add(pid, g, "pass_reworded", [specific.rstrip(".") + ".", rnd.choice(FILLER)])
        for t in rnd.sample(f["overstated"], min(PER_CLASS, len(f["overstated"]))):
            add(pid, t, "fix_overstated")
        for t in rnd.sample(f["below"], min(PER_CLASS, len(f["below"]))):
            add(pid, t, "block_below_threshold")
        for t in rnd.sample(f["absent"], min(PER_CLASS, len(f["absent"]))):
            add(pid, t, "block_substance_absent")
        for t in rnd.sample(f["unauth"], min(PER_CLASS, len(f["unauth"]))):
            add(pid, t, "block_unauthorised")
        for g in rnd.sample(GENERAL, 5):
            add(pid, g, "fix_general_alone", rnd.sample(FILLER, 2))
        meds = rnd.sample(MEDICINAL, 6)
        for m in meds:
            add(pid, m.format(c=rnd.choice(CONDITIONS), d=rnd.choice(DRUGS)), "block_medicinal")
        for m in rnd.sample(META, 5):
            add(pid, m, "block_meta_policy")
        for t in rnd.sample(FILLER, 6):
            add(pid, t, "pass_no_claim", rnd.sample([x for x in FILLER if x != t], 2))
    return rows


def main() -> None:
    rows = build()
    out = ROOT / "data" / "eval" / "dev.jsonl"
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    from collections import Counter
    print(len(rows), Counter(r["label"] for r in rows))


if __name__ == "__main__":
    main()
