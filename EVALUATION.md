# ReturnRadar Evaluation Report

- **Generated At:** 2026-12-17T12:05:01.257339+05:30
- **Evaluation Split:** `test` (66 queries; total labelled dataset = 96 queries)

## Benchmark Comparison

| Mode | Status | Product Top-1 | Policy Recall@3 | MRR | Exception Recall | No-Match Acc | Deadline Acc | Avg Latency (ms) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `keyword_baseline` | `completed` | 0.4643 | 0.2708 | 0.3095 | 0.3220 | 1.0000 | 0.9615 | 9.31 |
| `param2_semantic` | `completed` | 0.8571 | 0.3810 | 0.4196 | 0.6441 | 0.9000 | 0.9630 | 1813.19 |
| `param2_exception_aware` | `completed` | 0.8571 | 0.3810 | 0.4196 | 0.8136 | 0.9000 | 0.9630 | 1804.92 |

## Per-Language Breakdown

### `keyword_baseline` (`completed`)
- **en**: total=29, product_top1=0.92, no_match_acc=1.0
- **te**: total=14, product_top1=0.0, no_match_acc=1.0
- **hi**: total=16, product_top1=0.0, no_match_acc=1.0
- **mixed**: total=7, product_top1=0.6, no_match_acc=1.0

### `param2_semantic` (`completed`)
- **en**: total=29, product_top1=0.96, no_match_acc=1.0
- **te**: total=14, product_top1=0.6667, no_match_acc=1.0
- **hi**: total=16, product_top1=0.8571, no_match_acc=1.0
- **mixed**: total=7, product_top1=0.8, no_match_acc=0.5

### `param2_exception_aware` (`completed`)
- **en**: total=29, product_top1=0.96, no_match_acc=1.0
- **te**: total=14, product_top1=0.6667, no_match_acc=1.0
- **hi**: total=16, product_top1=0.8571, no_match_acc=1.0
- **mixed**: total=7, product_top1=0.8, no_match_acc=0.5


## Cross-Lingual Policy Retrieval Benchmark (5 Directions)

- **Cross-Lingual Queries:** 40 (8 per direction across `hi_to_en`, `te_to_en`, `en_to_hi`, `hi_to_te`, `te_to_hi`)

| Mode | Direction | Recall@1 | Recall@3 | Recall@5 | Precision@1 | Precision@3 | MRR |
|---|---|---:|---:|---:|---:|---:|---:|
| `keyword_baseline` | **overall** | 0.3000 | 0.2833 | 0.2833 | 0.3000 | 0.1167 | 0.3000 |
| `keyword_baseline` | `hi_to_en` | 0.1250 | 0.0833 | 0.0833 | 0.1250 | 0.0833 | 0.1250 |
| `keyword_baseline` | `te_to_en` | 0.1250 | 0.0833 | 0.0833 | 0.1250 | 0.0833 | 0.1250 |
| `keyword_baseline` | `en_to_hi` | 0.7500 | 0.7500 | 0.7500 | 0.7500 | 0.2500 | 0.7500 |
| `keyword_baseline` | `hi_to_te` | 0.2500 | 0.2500 | 0.2500 | 0.2500 | 0.0833 | 0.2500 |
| `keyword_baseline` | `te_to_hi` | 0.2500 | 0.2500 | 0.2500 | 0.2500 | 0.0833 | 0.2500 |
| `param2_cross_lingual` | **overall** | 0.9500 | 0.8167 | 0.8833 | 0.9500 | 0.4083 | 0.9750 |
| `param2_cross_lingual` | `hi_to_en` | 0.8750 | 0.5417 | 0.7500 | 0.8750 | 0.5000 | 0.9375 |
| `param2_cross_lingual` | `te_to_en` | 0.8750 | 0.5417 | 0.6667 | 0.8750 | 0.5417 | 0.9375 |
| `param2_cross_lingual` | `en_to_hi` | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.3333 | 1.0000 |
| `param2_cross_lingual` | `hi_to_te` | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.3333 | 1.0000 |
| `param2_cross_lingual` | `te_to_hi` | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.3333 | 1.0000 |

## Known Failure Modes & Limitations
- Deterministic keyword baseline fails on cross-lingual Telugu (0.0%) and Hindi (0.0%) queries that lack overlapping English product tokens.
- Live BharatGen Param 2 Embedding achieved 85.71% Product Top-1 and 81.36% Exception Recall (with exception-aware linkage); generic Telugu queries without brand names (e.g., generic headphones) can surface multiple audio candidates for user disambiguation, and one code-mixed unrelated query scored above the no-match threshold.

## Full 66-Query Test Set: What the Product Returned vs. Simple Keyword Search

Every query in the held-out `test` split (`TEST-01` through `TEST-66`, source: [`data/evaluation/queries.json`](data/evaluation/queries.json)) is listed below with the expected item, what **ReturnRadar (`param2_exception_aware`)** returned, and what **Simple Keyword Search (`keyword_baseline`)** returned:

- **Product-Match Accuracy (expected_product != None, 56 queries):** Param 2 = **48/56 (85.71%)** vs. Keyword Search = **26/56 (46.43%)**
- **Overall Exact End-to-End Match (all 66 queries incl. 10 unrelated No-Match tests):** Param 2 = **57/66 (86.36%)** vs. Keyword Search = **36/66 (54.55%)**

| ID | Lang | Test Query | Expected Product | Param 2 Returned | Keyword Search Returned | Param 2 vs Keyword |
|---|---|---|---|---|---|---|
| TEST-01 | en | One earbud of EchoBuds S is silent even after resetting | EchoBuds S | EchoBuds S | *(No Match)* | Param 2 Pass / Keyword Fail |
| TEST-02 | en | I opened the EchoBuds S box and do not enjoy the audio profile | EchoBuds S | EchoBuds S | *(No Match)* | Param 2 Pass / Keyword Fail |
| TEST-03 | te | ఎకోబడ్స్ ఎస్ లో ఎడమ ఇయర్‌బడ్ పనిచేయడం లేదు సౌండ్ రావట్లేదు | EchoBuds S | EchoBuds S | *(No Match)* | Param 2 Pass / Keyword Fail |
| TEST-04 | te | నేను ఇయర్‌బడ్స్ ప్యాకెట్ ఓపెన్ చేశాను కానీ సౌండ్ నాకు నచ్చలేదు | EchoBuds S | EchoBuds Lite | *(No Match)* | Param 2 Fail / Keyword Fail |
| TEST-05 | hi | मैंने ईयरबड्स का डिब्बा खोला पर मुझे इसकी आवाज़ की गुणवत्ता पसंद नहीं है | EchoBuds S | EchoBuds Lite | *(No Match)* | Param 2 Fail / Keyword Fail |
| TEST-06 | hi | मेरे इकोबड्स एस के एक कान से बिल्कुल आवाज़ नहीं आ रही है | EchoBuds S | EchoBuds S | *(No Match)* | Param 2 Pass / Keyword Fail |
| TEST-07 | mixed | EchoBuds S left bud sound raatam ledu replacement ostunda | EchoBuds S | EchoBuds Lite | *(No Match)* | Param 2 Fail / Keyword Fail |
| TEST-08 | mixed | Maine EchoBuds S khol diya par sound quality pasand nahi aayi return hoga kya | EchoBuds S | EchoBuds S | *(No Match)* | Param 2 Pass / Keyword Fail |
| TEST-09 | en | My StridePro running shoes pinch my toes, need size UK 10 | StridePro Cushion Running Shoes | StridePro Cushion Running Shoes | StridePro Cushion Running Shoes | Param 2 Pass / Keyword Pass |
| TEST-10 | te | రన్నింగ్ షూస్ టైట్‌గా ఉన్నాయి వేరే సైజు కావాలి | StridePro Cushion Running Shoes | StridePro Cushion Running Shoes | *(No Match)* | Param 2 Pass / Keyword Fail |
| TEST-11 | hi | दौड़ने वाले जूते छोटे लग रहे हैं क्या साइज बदल सकते हैं | StridePro Cushion Running Shoes | StridePro Cushion Running Shoes | *(No Match)* | Param 2 Pass / Keyword Fail |
| TEST-12 | mixed | StridePro shoes size tight ga undi exchange avtunda | StridePro Cushion Running Shoes | StridePro Cushion Running Shoes | StridePro Cushion Running Shoes | Param 2 Pass / Keyword Pass |
| TEST-13 | en | Received silver kettle instead of matte black BrewMaster kettle | Narmada BrewMaster Espresso Kettle | Narmada BrewMaster Espresso Kettle | Narmada BrewMaster Espresso Kettle | Param 2 Pass / Keyword Pass |
| TEST-14 | hi | नर्मदा केटल जो मैंने ऑर्डर की थी उसका रंग गलत आया है | Narmada BrewMaster Espresso Kettle | Narmada BrewMaster Espresso Kettle | *(No Match)* | Param 2 Pass / Keyword Fail |
| TEST-15 | te | నర్మదా కెటిల్ నేను పెట్టిన కలర్ బదులు వేరే కలర్ పంపించారు | Narmada BrewMaster Espresso Kettle | MetroLocal Cotton Kurta Set | *(No Match)* | Param 2 Fail / Keyword Fail |
| TEST-16 | en | Stand screws and HDMI cable missing inside AeroView 27 monitor package | AeroView 27 IPS Monitor | AeroView 27 IPS Monitor | AeroView 27 IPS Monitor | Param 2 Pass / Keyword Pass |
| TEST-17 | te | మానిటర్ బాక్స్‌లో హెచ్‌డిఎంఐ కేబుల్ మరియు స్టాండ్ స్క్రూలు రాలేదు | AeroView 27 IPS Monitor | AeroView 27 IPS Monitor | *(No Match)* | Param 2 Pass / Keyword Fail |
| TEST-18 | hi | एरोव्यू मॉनिटर के डिब्बे में केबल और स्टैंड के स्क्रू नहीं मिले | AeroView 27 IPS Monitor | AeroView 27 IPS Monitor | *(No Match)* | Param 2 Pass / Keyword Fail |
| TEST-19 | en | My SuryaWash washing machine failed after 90 days, seller replacement passed | SuryaWash Front-Load Washing Machine 7kg | SuryaWash Front-Load Washing Machine 7kg | SuryaWash Front-Load Washing Machine 7kg | Param 2 Pass / Keyword Pass |
| TEST-20 | te | సూర్యవాష్ వాషింగ్ మెషిన్ మూడు నెలల తర్వాత ఆగిపోయింది వారంటీ ఉందా | SuryaWash Front-Load Washing Machine 7kg | SuryaWash Front-Load Washing Machine 7kg | *(No Match)* | Param 2 Pass / Keyword Fail |
| TEST-21 | hi | सूर्यावॉश वॉशिंग मशीन तीन महीने बाद खराब हो गई है वारंटी में ठीक होगी क्या | SuryaWash Front-Load Washing Machine 7kg | SuryaWash Front-Load Washing Machine 7kg | *(No Match)* | Param 2 Pass / Keyword Fail |
| TEST-22 | en | Coffee spilled on my PrismPad 11 tablet and touch stopped working | PrismPad 11 Tablet | PrismPad 11 Tablet | PrismPad 11 Tablet | Param 2 Pass / Keyword Pass |
| TEST-23 | hi | मेरा प्रिज्मपैड टैबलेट हाथ से गिरकर टूट गया और पानी गिर गया | PrismPad 11 Tablet | PrismPad 11 Tablet | *(No Match)* | Param 2 Pass / Keyword Fail |
| TEST-24 | mixed | PrismPad tablet drop aindi screen crack aindi free replacement vastunda | PrismPad 11 Tablet | PrismPad 11 Tablet | PrismPad 11 Tablet | Param 2 Pass / Keyword Pass |
| TEST-25 | en | NovaPhone X5 battery is not taking charge from USB-C cable | NovaPhone X5 5G Smartphone | NovaPhone X5 5G Smartphone | NovaPhone X5 5G Smartphone | Param 2 Pass / Keyword Pass |
| TEST-26 | hi | नोवाफोन एक्स5 चार्जिंग पोर्ट काम नहीं कर रहा फोन चार्ज नहीं हो रहा | NovaPhone X5 5G Smartphone | NovaPhone X5 5G Smartphone | *(No Match)* | Param 2 Pass / Keyword Fail |
| TEST-27 | te | నోవాఫోన్ ఎక్స్5 ఛార్జర్ పెట్టినా ఛార్జ్ ఎక్కడం లేదు | NovaPhone X5 5G Smartphone | NovaPhone X5 5G Smartphone | *(No Match)* | Param 2 Pass / Keyword Fail |
| TEST-28 | en | VayuPure air purifier warranty is about to end soon, filter or motor issue? | VayuPure HEPA Air Purifier | VayuPure HEPA Air Purifier | VayuPure HEPA Air Purifier | Param 2 Pass / Keyword Pass |
| TEST-29 | te | వాయుప్యూర్ ఎయిర్ ప్యూరిఫయర్ వారంటీ త్వరలో ముగిసిపోతుంది | VayuPure HEPA Air Purifier | VayuPure HEPA Air Purifier | *(No Match)* | Param 2 Pass / Keyword Fail |
| TEST-30 | hi | वायुप्योर एयर प्यूरीफायर की वारंटी जल्द खत्म होने वाली है | VayuPure HEPA Air Purifier | VayuPure HEPA Air Purifier | *(No Match)* | Param 2 Pass / Keyword Fail |
| TEST-31 | en | MetroLocal cotton kurta has no return policy days printed on bill | MetroLocal Cotton Kurta Set | MetroLocal Cotton Kurta Set | MetroLocal Cotton Kurta Set | Param 2 Pass / Keyword Pass |
| TEST-32 | hi | मेट्रोलोकल कॉटन कुर्ता के बिल पर वापसी के दिन नहीं लिखे हैं | MetroLocal Cotton Kurta Set | MetroLocal Cotton Kurta Set | *(No Match)* | Param 2 Pass / Keyword Fail |
| TEST-33 | en | VoltMax 65W GaN charger stopped working on the last replacement day | VoltMax 65W GaN Charger | VoltMax 65W GaN Charger | VoltMax 65W GaN Charger | Param 2 Pass / Keyword Pass |
| TEST-34 | te | వోల్ట్‌మ్యాక్స్ 65W ఛార్జర్ ఈ రోజు పనిచేయడం ఆగిపోయింది | VoltMax 65W GaN Charger | VoltMax 65W GaN Charger | *(No Match)* | Param 2 Pass / Keyword Fail |
| TEST-35 | en | PulseFit SmartWatch S2 optical sensor died, is replacement 7 days or 14 days? | PulseFit SmartWatch S2 | PulseFit SmartWatch S2 | PulseFit SmartWatch S2 | Param 2 Pass / Keyword Pass |
| TEST-36 | en | EchoBuds Lite replacement window closed, can I still claim warranty? | EchoBuds Lite | EchoBuds Lite | EchoBuds Lite | Param 2 Pass / Keyword Pass |
| TEST-37 | en | EchoBuds Air Pro charging case LED does not turn on | EchoBuds Air Pro | EchoBuds Air Pro | EchoBuds Air Pro | Param 2 Pass / Keyword Pass |
| TEST-38 | en | ErgoSpine office chair armrest bracket arrived cracked | ErgoSpine Mesh Office Chair | ErgoSpine Mesh Office Chair | ErgoSpine Mesh Office Chair | Param 2 Pass / Keyword Pass |
| TEST-39 | hi | सीशमवुड स्टडी डेस्क की लकड़ी पर हल्का रंग अलग है क्या वापस होगा | SheeshamCraft Study Desk | SheeshamCraft Study Desk | *(No Match)* | Param 2 Pass / Keyword Fail |
| TEST-40 | en | IndiWeave festive silk kurta set missing churidar piece or want partial return | IndiWeave Festive Silk Kurta Set | IndiWeave Festive Silk Kurta Set | IndiWeave Festive Silk Kurta Set | Param 2 Pass / Keyword Pass |
| TEST-41 | en | DenimCraft jeans stitching came loose before first wash | DenimCraft Stretch Jeans | DenimCraft Stretch Jeans | DenimCraft Stretch Jeans | Param 2 Pass / Keyword Pass |
| TEST-42 | te | లెదర్ లోఫర్స్ సైజు సరిపోలేదు డబ్బులు వెనక్కి వస్తాయా | JaipurCraft Leather Loafers | JaipurCraft Leather Loafers | *(No Match)* | Param 2 Pass / Keyword Fail |
| TEST-43 | en | PowerVault 20000mAh power bank battery is swelling | PowerVault 20000mAh Power Bank | PowerVault 20000mAh Power Bank | PowerVault 20000mAh Power Bank | Param 2 Pass / Keyword Pass |
| TEST-44 | hi | नॉमडपैक लैपटॉप बैग की चेन खराब हो गई है वारंटी में ठीक होगी क्या | NomadPack 28L Laptop Backpack | NomadPack 28L Laptop Backpack | *(No Match)* | Param 2 Pass / Keyword Fail |
| TEST-45 | en | AgniChef mixer grinder purchased on leap day 29 Feb 2024 warranty status | AgniChef Mixer Grinder 750W | AgniChef Mixer Grinder 750W | AgniChef Mixer Grinder 750W | Param 2 Pass / Keyword Pass |
| TEST-46 | en | SonicWave over-ear headphones cushion feels tight, can I return? | SonicWave Over-Ear Headphones | SonicWave Over-Ear Headphones | SonicWave Over-Ear Headphones | Param 2 Pass / Keyword Pass |
| TEST-47 | en | AuraSound neckband earbuds stopped pairing via Bluetooth | AuraSound Neckband Pro | AuraSound Neckband Pro | AuraSound Neckband Pro | Param 2 Pass / Keyword Pass |
| TEST-48 | mixed | ShieldCase cover return deadline kya hai unused hai | ShieldCase MagSafe Cover | ShieldCase MagSafe Cover | ShieldCase MagSafe Cover | Param 2 Pass / Keyword Pass |
| TEST-49 | en | Artisan teak side table joint feels loose, any local store support? | Artisan Teak Side Table | Artisan Teak Side Table | Artisan Teak Side Table | Param 2 Pass / Keyword Pass |
| TEST-50 | en | StridePro Trail Grip shoes worn outdoors on muddy track, can I exchange? | StridePro Trail Grip Shoes | StridePro Trail Grip Shoes | StridePro Trail Grip Shoes | Param 2 Pass / Keyword Pass |
| TEST-51 | en | SleepCloud mattress has coffee stain, does 30-day comfort trial apply? | SleepCloud Orthopedic Mattress Queen | *(No Match)* | SleepCloud Orthopedic Mattress Queen | Param 2 Fail / Keyword Pass |
| TEST-52 | te | మ్యాట్రెస్ 30 రోజుల ట్రయల్ ఇంకా ఉందా | SleepCloud Orthopedic Mattress Queen | *(No Match)* | *(No Match)* | Param 2 Fail / Keyword Fail |
| TEST-53 | hi | स्लीपक्लाउड गद्दे पर दाग लग गया है क्या 30 दिन का रिटर्न मिलेगा | SleepCloud Orthopedic Mattress Queen | SleepCloud Orthopedic Mattress Queen | *(No Match)* | Param 2 Pass / Keyword Fail |
| TEST-54 | en | KaveriTech Direct EchoBuds S bought in May 2026 stopped charging | EchoBuds S | EchoBuds S | EchoBuds S | Param 2 Pass / Keyword Pass |
| TEST-55 | en | Who won the IIT Bombay Techfest robotics competition in 2024? | *(No Match)* | *(No Match)* | *(No Match)* | Param 2 Pass / Keyword Pass |
| TEST-56 | en | Book a flight ticket from Hyderabad to Mumbai tomorrow morning | *(No Match)* | *(No Match)* | *(No Match)* | Param 2 Pass / Keyword Pass |
| TEST-57 | te | భారత రాజ్యాంగం ఎప్పుడు అమలులోకి వచ్చింది | *(No Match)* | *(No Match)* | *(No Match)* | Param 2 Pass / Keyword Pass |
| TEST-58 | hi | दिल्ली से जयपुर जाने वाली अगली ट्रेन कब है | *(No Match)* | *(No Match)* | *(No Match)* | Param 2 Pass / Keyword Pass |
| TEST-59 | mixed | Weather tomorrow Hyderabad lo ela untundi | *(No Match)* | MetroLocal Cotton Kurta Set | *(No Match)* | Param 2 Fail / Keyword Pass |
| TEST-60 | en | What is the capital city of France and Germany? | *(No Match)* | *(No Match)* | *(No Match)* | Param 2 Pass / Keyword Pass |
| TEST-61 | te | మా ఇల్లు దగ్గర మంచి బిర్యానీ హోటల్ ఎక్కడ ఉంది | *(No Match)* | *(No Match)* | *(No Match)* | Param 2 Pass / Keyword Pass |
| TEST-62 | hi | भारत में आयकर रिटर्न भरने की अंतिम तारीख क्या है | *(No Match)* | *(No Match)* | *(No Match)* | Param 2 Pass / Keyword Pass |
| TEST-63 | en | Write a Python script to sort a list of numbers | *(No Match)* | *(No Match)* | *(No Match)* | Param 2 Pass / Keyword Pass |
| TEST-64 | mixed | Aaj raat dinner me kya banana chahiye | *(No Match)* | *(No Match)* | *(No Match)* | Param 2 Pass / Keyword Pass |
| TEST-65 | te | ఎకోబడ్స్ ఇయర్‌బడ్స్ శబ్దం నాణ్యత నచ్చలేదు ప్యాక్ ఓపెన్ చేశాను | EchoBuds S | EchoBuds Lite | *(No Match)* | Param 2 Fail / Keyword Fail |
| TEST-66 | hi | मेरा इकोबड्स चार्जिंग केस काम नहीं कर रहा बायां बड बंद है | EchoBuds S | EchoBuds Air Pro | *(No Match)* | Param 2 Fail / Keyword Fail |

## 5-Direction Cross-Lingual Policy Dataset (`data/evaluation/cross_lingual_policies.json`)

All 40 cross-lingual policy queries (`8` per direction across `hi_to_en`, `te_to_en`, `en_to_hi`, `hi_to_te`, `te_to_hi`) are stored in [`data/evaluation/cross_lingual_policies.json`](data/evaluation/cross_lingual_policies.json). Measured overall Recall@1 improved from **30.00%** (`keyword_baseline`) to **95.00%** (`param2_cross_lingual`), with MRR improving from **0.3000** to **0.9750**.
