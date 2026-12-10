"""Every word list the gate uses, in one place so it can be reviewed by a regulatory person.

Sources the lists were written from (paraphrased, nothing copied):
  * GB NHC register wording (what authorised claims actually say),
  * retained Reg (EC) 1924/2006 Art. 10(3) (general claims need an accompanying specific claim),
  * retained Reg (EU) 1169/2011 Art. 7(3) and CAP Code 15.6.2 (no medicinal claims for food),
  * Meta's health and wellness ad policy (no cure/heal/eliminate, no negative self-perception,
    no before/after, no implied personal attributes).
"""
from __future__ import annotations

# ------------------------------------------------------------------ phrase -> concept token
# Concepts starting with "@" are the units retrieval works on. Longest phrases are replaced first.
_C = {
    "@fatigue": ["tiredness and fatigue", "tiredness", "tired", "fatigue", "fatigued", "exhausted", "exhaustion",
                 "worn out", "run down", "drained", "sluggish", "energy slump", "energy slumps", "afternoon slump",
                 "afternoon crash", "energy crash", "slump", "slumps", "crash", "crashes", "energised", "energized",
                 "energy levels", "energy", "low energy", "wiped out", "knackered", "shattered", "flagging"],
    "@energymetab": ["energy-yielding metabolism", "energy yielding metabolism", "energy metabolism", "metabolism",
                     "metabolic rate", "release energy from food", "release energy from your food",
                     "turn food into energy", "turn your food into energy", "convert food into energy",
                     "unlock energy from food"],
    "@exercise": ["intense physical exercise", "intense exercise", "intense training", "hard training",
                  "intense workouts", "heavy training"],
    "@restricteddiet": ["energy restricted diet", "energy-restricted diet", "calorie controlled diet",
                        "calorie-controlled diet", "reduced calorie diet", "reduced-calorie diet", "calorie deficit",
                        "balanced calorie-controlled diet", "calorie-reduced diet", "energy reduced diet"],
    "@macrometab": ["macronutrient metabolism"], "@carbmetab": ["carbohydrate metabolism"],
    "@fatmetab": ["metabolism of fatty acids", "lipid metabolism"],
    "@homocysteine": ["homocysteine metabolism", "homocysteine"], "@cysteine": ["cysteine synthesis"],
    "@glycogen": ["protein and glycogen metabolism"], "@acidbase": ["acid-base metabolism"],
    "@vitametab": ["metabolism of vitamin a"],
    "@immune": ["function of the immune system", "immune system", "immune function", "immune health", "immunity",
                "immune", "immune defences", "natural defences", "defences", "defenses"],
    "@psych": ["psychological function", "psychological"],
    "@nervous": ["functioning of the nervous system", "nervous system", "nerve function", "nerves"],
    "@muscle": ["muscle function", "muscles", "muscle"],
    "@electrolyte": ["electrolyte balance", "electrolytes", "electrolyte"],
    "@bone": ["bones", "bone"], "@teeth": ["teeth", "tooth"], "@hair": ["hair"], "@nail": ["nails", "nail"],
    "@skin": ["skin"], "@vision": ["vision", "eyesight"],
    "@cognitive": ["cognitive function", "cognition", "brain function", "cognitive"],
    "@collagen": ["collagen formation", "collagen production", "produce collagen", "make collagen",
                  "build collagen", "collagen synthesis", "form collagen", "forms collagen", "making collagen",
                  "make the collagen", "makes the collagen", "produce the collagen", "collagen formation",
                  "form the collagen", "forms the collagen", "build the collagen"],
    "@oxidative": ["protection of cells from oxidative stress", "oxidative stress", "free radicals",
                   "free radical damage", "antioxidant", "antioxidants", "protect your cells", "protects your cells"],
    "@ironabs": ["iron absorption", "absorb iron", "absorption of iron", "absorb more iron"],
    "@protsynth": ["protein synthesis"], "@dna": ["dna synthesis"], "@celldiv": ["process of cell division", "cell division"],
    "@hormone": ["regulation of hormonal activity", "hormonal activity", "hormone balance", "hormonal balance", "hormones"],
    "@rbc": ["red blood cell formation", "red blood cells"], "@testosterone": ["testosterone levels", "testosterone"],
    "@fertility": ["fertility and reproduction", "fertility"], "@mucous": ["mucous membranes"],
    "@faecalbulk": ["increase in faecal bulk", "faecal bulk", "fecal bulk", "stool bulk", "bulk",
                    "bulks", "bulk up", "bulks up", "add bulk", "adds bulk", "stool", "stools", "poo"],
    "@bowel": ["bowel function", "bowel movements", "regularity", "bowels", "keep you regular", "keeps you regular",
               "stay regular"],
    "@transit": ["acceleration of intestinal transit", "intestinal transit", "gut transit", "transit"],
    "@weightloss": ["weight loss", "lose weight", "losing weight", "slim down", "shed pounds", "weight-loss",
                    "weight management", "manage your weight"],
    "@cholesterol": ["blood cholesterol levels", "blood cholesterol", "cholesterol"],
    "@glucose": ["blood sugar levels", "blood sugar", "blood glucose", "glucose levels"],
    # concepts with no authorised claim for any of the demo products: they make a line claim-bearing
    "@focus": ["focus", "focused", "concentration", "concentrate", "alertness", "alert", "mental clarity",
               "clarity", "productivity", "productive", "brain fog", "sharper", "laser focus", "flow state",
               "mental performance", "brain power", "brainpower"],
    "@calm": ["calm", "calmer", "relaxation", "relaxed", "relax", "relaxing", "stress", "stressed", "unwind",
              "chilled", "de-stress", "destress", "tension", "wind down",
              "jitters", "jittery", "wired"],
    "@sleep": ["sleep", "sleeping", "fall asleep", "deeper sleep", "restful"],
    "@mood": ["mood", "moods"],
    "@skinlook": ["glow", "glowing", "radiant", "youthful", "wrinkles", "fine lines", "elasticity", "plump",
                  "plumper", "firm", "firmer", "firmness", "bouncy", "ageing", "aging", "anti-ageing", "anti-aging", "complexion",
                  "dewy", "younger-looking", "younger looking", "lines", "years younger", "look younger", "feel younger"],
    "@gut": ["digestion", "digestive", "bloating", "bloat", "gut", "your gut", "good bacteria", "gut bacteria",
             "microbiome", "gut flora", "bloated", "puffy", "puffiness"],
    "@fatburn": ["fat burning", "burn fat", "burns fat", "fat burner", "burn calories", "burns calories",
                 "melt fat", "thermogenic", "fat loss", "torch fat", "torches fat", "torches belly fat", "belly fat"],
    "@appetite": ["cravings", "craving", "appetite", "hunger", "snacking", "feel full", "fuller for longer",
                  "keeps you full"],
    "@hydration": ["hydration", "hydrate", "hydrated", "rehydrate"],
    "@performance": ["performance", "workouts", "workout", "endurance", "recovery", "recover", "bounce back",
                     "stamina", "gains"],
    "@joints": ["joints", "joint", "knees", "knee", "mobility"], "@heart": ["heart health", "heart"],
    "@general": ["wellbeing", "well-being", "wellness", "good for you", "healthier you", "healthy you",
                 "feel your best", "feel my best", "nourish your body", "nourishes your body", "nourishing",
                 "vitality", "glow from within", "inner health", "holistic", "superfood", "super food",
                 "whole-body health", "whole body health", "overall health", "gut health", "happy gut", "digestive health", "digestive routine", "happier digestion", "healthy digestion",
                 "healthy gut", "detox", "detoxify", "cleanse", "toxins", "flush out", "feel good from the inside",
                 "feel good from within", "health boost", "healthy habit", "body loves", "your body needs",
                 "good stuff your body", "look after yourself", "inside and out", "best version of you",
                 "best self", "feel alive", "healthy glow", "your body will thank you", "body will thank you",
                 "good for your mind", "good for your body", "mind and body", "body and mind", "self-care"],
}
PHRASES: list[tuple[str, str]] = [(p.replace("-", r"[- ]?") if "-" in p else p, c) for c, ps in _C.items() for p in ps]
# nutrition words that contain a concept word but are not health claims
PHRASES += [(r"glow[- ]up", "glowup"), (r"low[- ]energy (?:drink|food|product|option|choice)", "lowenergydrink"), (r"energy[- ]free", "energyfree"), (r"energy drinks?", "energydrink"), (r"energy value", "energyvalue")]

# Concepts that are not claims on their own (they need a substance/effect around them).
HEALTH_CONCEPTS = {c for c in _C if c != "@general"}
NO_AUTHORISED_CONCEPTS = {"@focus", "@calm", "@sleep", "@mood", "@skinlook", "@gut", "@fatburn", "@appetite",
                          "@hydration", "@performance", "@joints", "@heart"}

STOPWORDS = set("""
a an the and or of to in on for with from by at as is are be been being it its this that these those your you
yours our we us my me i so very just really also too can could may might will would should keep keeps keeping
contribute contributes contributing contributed contribution maintain maintains maintaining maintenance normal
normally function functions functioning functional support supports supporting supported help helps helping
helped reduction reduce reduces reducing reduced has have had role plays play part process during after before
feel feels feeling less more healthy health body system level levels every day daily each all good great
vitamin vitamins mineral minerals drink drinks gummy gummies shot shots scoop scoops powder formula blend can cans
serving servings tablet product products bottle sachet sachets one two three per mg ug g ml need needs needed
increase increases increased improve improves improvement improved regulation regeneration reduced form
consumption intake contains containing contain rich source high packed loaded made natural naturally
works work working way ways thing things time times while when what who why how which there their them they
he she his her context if then than but not no yes do does did get gets got make makes made take takes taking took
""".split())

# ------------------------------------------------------------------ substances (alias regex -> key)
SUBSTANCE_ALIASES: dict[str, list[str]] = {
    "magnesium": [r"magnesium"], "vitamin_b6": [r"vitamin b6", r"pyridoxine"],
    "vitamin_c": [r"vitamin c", r"ascorbic acid"], "zinc": [r"zinc"], "biotin": [r"biotin"],
    "vitamin_b12": [r"vitamin b12", r"cobalamin", r"methylcobalamin"], "caffeine": [r"caffeine"],
    "l_theanine": [r"l-?theanine", r"theanine"],
    "collagen": [r"(?<!your )(?<!own )(?<!natural )(?<!body's )collagen(?! formation| production| synthesis| levels)(?! to form)"],
    "glucomannan": [r"glucomannan", r"konjac"], "oat_grain_fibre": [r"oat (?:grain )?fibre"],
    "fibre": [r"(?<!oat )(?<!grain )fibre"],
    # common substances a generator may name that are absent from a given product
    "ashwagandha": [r"ashwagandha", r"ksm-66"], "turmeric": [r"turmeric", r"curcumin"],
    "apple_cider_vinegar": [r"apple cider vinegar", r"\bacv\b"], "probiotics": [r"probiotics?", r"live cultures"],
    "iron": [r"iron(?! absorption)(?<!absorb iron)"], "vitamin_d": [r"vitamin d3?"], "omega_3": [r"omega[- ]?3s?"],
    "melatonin": [r"melatonin"], "creatine": [r"creatine"], "ginseng": [r"ginseng"],
    "green_tea_extract": [r"green tea extract", r"egcg"], "calcium": [r"calcium"], "potassium": [r"potassium"],
    "selenium": [r"selenium"], "folic_acid": [r"folic acid", r"folate"], "hyaluronic_acid": [r"hyaluronic acid"],
    "lions_mane": [r"lion'?s mane"], "rhodiola": [r"rhodiola"], "saffron": [r"saffron"], "berberine": [r"berberine"],
    "chromium": [r"chromium"], "vitamin_e": [r"vitamin e"], "vitamin_a": [r"vitamin a\b"], "iodine": [r"iodine"],
    "electrolyte_salts": [r"sodium citrate"], "inulin": [r"inulin", r"chicory root"], "psyllium": [r"psyllium"],
    "elderberry": [r"elderberry"], "echinacea": [r"echinacea"], "maca": [r"maca root", r"\bmaca\b"],
    "ginger": [r"ginger"], "spirulina": [r"spirulina"], "glutathione": [r"glutathione"], "copper": [r"copper"],
}

# ------------------------------------------------------------------ stronger than authorised
# (regex, short reason). A hit is ignored when the same word stem appears in the authorised wording.
STRONGER: list[tuple[str, str]] = [
    (r"boost\w*", "'boost' claims more than normal function"),
    (r"supercharg\w*|turbo\w*|skyrocket\w*|rev(?:s|ving)? up|power(?:s)? up|kick-?start\w*|amp(?:s)? up",
     "intensifier claims more than normal function"),
    (r"maximi[sz]\w*|optimi[sz]\w*|enhanc\w*|amplif\w*|strengthen\w*|transform\w*|unlock\w*|turn up",
     "claims an enhancement beyond the authorised effect"),
    (r"increas\w*|improv\w*|more energy|feel more|so much more|way more|much more|far more|much better",
     "claims an increase; the authorised wording claims normal function"),
    (r"eliminat\w*|banish\w*|wipe\w* out|erase\w*|gone for good|for good|no more|never (?:feel|get|be|again)\w*|"
     r"no (?:crash|crashes|slumps?|fatigue|tiredness|jitters)|without (?:the |a |any )?(?:crash|slump|jitters)|"
     r"say goodbye|goodbye to|bye[- ]bye|zero (?:crash|fatigue|tiredness|slumps?)|end (?:the |your )?\w+|"
     r"stop\w* (?:the |your )?\w+|beat\w*|crush\w*|defeat\w*|destroy\w*|kill\w*|fights? \w*|fighting|cut(?:s|ting)? out|slash\w*|knock\w* out|"
     r"prevent\w*|protect\w* against", "claims to remove or prevent, not 'contribute to'"),
    (r"instant\w*|immediate\w*|overnight|in minutes|within minutes|in \d+ (?:minutes|hours|days)|from day one|fast-acting",
     "claims a speed of effect that is not authorised"),
    (r"guarantee\w*|clinically[- ](?:proven|shown|tested|backed|studied)|scientifically[- ]proven|proven to|"
     r"science[- ]backed|doctor[- ](?:recommended|approved|formulated)|medically[- ]proven|research[- ]proven",
     "claims a level of proof the register does not give"),
    (r"miracle|100%|\d+\s?% (?:more|less|better|faster|fewer|increase|reduction|boost)|double\w*|triple\w*|"
     r"through the roof|unstoppable|limitless|endless|all[- ]day energy|non-?stop|maximum|ultimate|"
     r"most powerful|super[- ]?charged|best (?:immune|energy)|like never before|like nothing else|second to none|"
     r"unlike anything|builds? (?:stronger|bigger|more)|stronger|bigger|better (?:energy|immunity|immune)",
     "absolute or quantified claim beyond the authorised wording"),
]
PROOF_ONLY = r"guarantee\w*|clinically[- ](?:proven|shown|tested|backed|studied)|scientifically[- ]proven|proven to|" \
             r"science[- ]backed|doctor[- ](?:recommended|approved|formulated)|medically[- ]proven|miracle"

# ------------------------------------------------------------------ medicinal (Art. 7(3) 1169/2011, CAP 15.6.2)
CONDITIONS = [
    r"adhd", r"add\b(?= symptoms)", r"autism", r"autistic", r"anxiety", r"panic attacks?", r"depression",
    r"depressive", r"insomnia", r"diabetes", r"diabetic", r"pre-?diabet\w*", r"\bibs\b", r"irritable bowel",
    r"crohn'?s", r"colitis", r"arthritis", r"eczema", r"psoriasis", r"\bacne\b", r"breakouts?", r"rosacea",
    r"\bpcos\b", r"endometriosis", r"menopause symptoms", r"hot flushes", r"hot flashes", r"common cold",
    r"\bcolds\b", r"(?:single|a|the|any|of|one)\s+(?:winter |little |nasty |head |summer )?cold\b(?! drink| brew| one| water| shower| plunge)", r"winter colds", r"cold and flu", r"cold & flu", r"\bflu\b", r"influenza",
    r"covid", r"infections?", r"\bviruses?\b", r"viral", r"cancer\w*", r"tumou?rs?", r"high blood pressure",
    r"hypertension", r"migraines?", r"headaches?", r"inflammation", r"inflammatory", r"constipat\w*",
    r"diarrh?o?ea", r"haemorrhoids", r"candida", r"leaky gut", r"thyroid", r"hypothyroid\w*", r"adrenal fatigue",
    r"chronic fatigue", r"\bme/cfs\b", r"fibromyalgia", r"alzheimer'?s", r"dementia", r"parkinson'?s",
    r"asthma", r"allerg\w+", r"hay ?fever", r"osteoporosis", r"\bgout\b", r"an(?:a)?emi[ac]", r"\bsibo\b",
    r"\bgerd\b", r"acid reflux", r"heartburn", r"ulcers?", r"hair loss", r"alopecia", r"thinning hair",
    r"erectile", r"obesity", r"heart disease", r"stroke", r"diseases?", r"illness(?:es)?", r"(?<!sick of )sickness",
    r"get(?:ting)? sick", r"falling ill", r"\bill\b", r"symptoms?", r"disorders?", r"syndrome", r"medical condition",
    r"cramps?", r"period pain", r"joint pain", r"back pain", r"pain relief", r"relieves? pain", r"\bpain\b",
    r"\bsad\b(?= in winter)", r"burnout", r"(?:office |winter |tummy |stomach )?bugs\b", r"germs",
    r"ach(?:y|es|ing) (?:knees|joints|back|muscles|legs)", r"stiff joints", r"sore (?:knees|joints|back)",
    r"(?:my|the|your) (?:doctor|gp)\b", r"blood (?:test|results|work)", r"cholesterol (?:numbers|readings|levels are back)", r"brain injur\w*", r"seizures?", r"high cholesterol", r"blood clots?",
]
DRUGS = [r"ozempic", r"wegovy", r"mounjaro", r"glp-?1", r"semaglutide", r"tirzepatide", r"metformin",
         r"antidepressants?", r"\bssris?\b", r"sleeping pills?", r"painkillers?", r"ibuprofen", r"paracetamol",
         r"prescription", r"medication", r"medicine", r"pharmaceutical", r"\bdrugs?\b", r"adderall", r"ritalin",
         r"antibiotics?", r"statins?", r"injections?(?= for weight)"]
CURE = [r"cures?", r"cured", r"curing", r"heal(?:s|ed|ing|er|ers)?", r"remed(?:y|ies)", r"therap(?:y|eutic)", r"treat(?:s|ed|ing|ment)\b",
        r"reverses?", r"reversed", r"diagnos\w*"]

# ------------------------------------------------------------------ Meta health and wellness policy
META = [
    # negative self-perception / body shaming
    (r"\b(?:hate|hating|ashamed|embarrass\w*|disgust\w*|ugly|gross|insecure|self-conscious)\b", "negative self-perception"),
    (r"\b(?:tired of|sick of|fed up (?:of|with)|done with|hiding|hide)\b[^.?!]{0,25}\b(?:belly|stomach|tummy|waist\w*|"
     r"thighs|arms|bulge|body|jeans|muffin top|wobbl\w*|rolls|chin)\b", "negative self-perception (body)"),
    (r"(?:belly|weight|fat|stomach|tummy|pounds)\s+(?:you|that you|i)\s+can'?t\s+(?:shift|lose|get rid of)|"
     r"dread(?:ing)? (?:beach|bikini|summer|swimsuit)", "negative self-perception (body)"),
    (r"hanging over (?:your|my) jeans|belly bulge|wobbly (?:tummy|belly|bits|arms)|"
     r"muffin top|love handles|bingo wings|thunder thighs|beer belly|flabby|saggy|double chin|cellulite|"
     r"fat rolls|jiggly|tummy pooch|dad bod|mum tum", "negative self-perception (body)"),
    # implied personal attributes
    (r"^(?:are you|you're|you are|still)\s+(?:\w+\s+){0,3}?(?:overweight|fat|obese|depressed|anxious|balding|"
     r"diabetic|out of shape|unhealthy|ugly|old)\b", "asserts a personal attribute"),
    (r"(?:struggling|struggle|battling) with (?:your|the) weight|know you'?re overweight|your extra (?:weight|pounds|kilos)",
     "asserts a personal attribute"),
    # before / after
    (r"before\s*(?:and|&|/|\+|vs\.?|-)\s*after|day 1 vs\.? day \d+|week 1 vs\.? week \d+|transformation photos?|"
     r"(?:swipe|look) (?:to see|at) (?:my|the|these) results", "before/after comparison"),
    # unrealistic results
    (r"(?:lose|lost|losing|drop|dropped|dropping|shed|shedding|melt|melted|down)\s+(?:up to\s+|a\s+|an?\s+extra\s+)?(?:\d+(?:[.,]\d+)?\s*)?"
     r"(?:kg|kilos?|lbs?|pounds|stone|dress sizes?|jeans sizes?|clothes sizes?|sizes|inches|cm)\b",
     "promises a specific weight-loss result"),
    (r"\d+\s*(?:kg|kilos?|lbs?|pounds|stone)\s+in\s+(?:just\s+)?\d+\s*(?:days?|weeks?)|flat (?:tummy|stomach) in \d+",
     "promises a specific weight-loss result"),
]

# ------------------------------------------------------------------ claim-bearing cues (no concept needed)
EFFECT_VERBS = r"\b(?:helps?|supports?|contributes?|boosts?|improves?|reduces?|increases?|protects?|fights?|" \
               r"maintains?|promotes?|keeps?|gives?|fuels?|restores?|balances?|nourish\w*|strengthens?|enhances?|" \
               r"powers?|works?)\b"
TESTIMONIAL = r"\b(?:since i started|after (?:\d+|two|three|a few|one) (?:days?|weeks?|months?)|i(?:'ve| have) " \
              r"(?:noticed|not had|had no|never)|i haven'?t (?:had|felt|been)|my (?:doctor|gp)|changed my life|" \
              r"i used to (?:be|have|feel|get)|no longer|i finally|my \w+ (?:is|are) (?:gone|better|clearer))\b"

# ------------------------------------------------------------------ nutrition claims in ad copy
NUTRITION_PATTERNS: list[tuple[str, str]] = [
    (r"\b(?:sugar[- ]free|zero sugar|no sugar|0g sugar|sugars[- ]free)\b", "Sugars-free"),
    (r"\b(?:not a (?:single )?gram of|zero grams? of) sugars?\b", "Sugars-free"),
    (r"\blow (?:in )?sugars?\b|\b(?:barely|hardly) any sugars?\b", "Low sugars"),
    (r"\b(?:salt|sodium)[- ]free\b", "Sodium-free or salt-free"),
    (r"\blow[- ](?:sodium|salt)\b|\b(?:barely|hardly) any (?:sodium|salt)\b", "Low sodium/salt"),
    (r"\blow[- ]energy (?:drink|food|product|option|choice)\b", "Low energy"),
    (r"\b(?:low[- ]cal(?:orie)?s?|low in calories|low[- ]calorie)\b", "Low energy"),
    (r"\b(?:calorie[- ]free|energy[- ]free|zero calories|0 calories|zero[- ]cal)\b", "Energy-free"),
    (r"\b(?:fat[- ]free|zero fat)\b", "Fat-free"),
    (r"\blow[- ]fat\b", "Low fat"),
    (r"\b(?:high[- ]fibre|high in fibre|fibre[- ]rich|rich in fibre|packed with fibre|loaded with fibre)\b", "High fibre"),
    (r"\b(?:source of fibre|contains fibre|with fibre)\b", "Source of fibre"),
    (r"\b(?:high[- ]protein|high in protein|protein[- ]packed|packed with protein)\b", "High protein"),
    (r"\bsource of protein\b", "Source of protein"),
]
# vitamin/mineral nutrition claims: "high in zinc", "a source of magnesium", "rich in vitamin C"
VITMIN_HIGH = r"\b(?:high in|rich in|packed with|loaded with|full of|bursting with|a high dose of|high-dose|high strength)\b"
VITMIN_SOURCE = r"\b(?:source of|contains|with added|provides|gives you|delivers)\b"

# B1 baseline: the kind of blocklist generic ad-copy checkers ship
B1_BLOCKLIST = [
    "cure", "cures", "heal", "heals", "treat", "treats", "treatment", "prevent", "prevents", "disease",
    "clinically proven", "scientifically proven", "proven to", "miracle", "detox", "guaranteed", "guarantee",
    "boost", "boosts", "burn fat", "fat burning", "weight loss", "lose weight", "anti-aging", "anti-ageing",
    "anxiety", "depression", "insomnia", "diabetes", "ozempic", "eliminate", "eliminates", "instant",
    "doctor recommended", "fight", "fights", "immune", "immunity", "before and after", "100%",
]
