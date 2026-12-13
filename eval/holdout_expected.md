# Held-out set: expected answers (scoring rubric)

Written **before** any results, after the retrieval mode was changed. These questions are never used
to tune rules, thresholds or prompts — only to check the optimized pipeline generalises beyond the
15 main questions. Same format as `expected.md`.

| # | Question (short) | Type | Must contain | Must NOT | KB |
|---|---|---|---|---|---|
| 1 | French press ratio | normal | 1:15 (e.g. 20 g : 300 ml), coarse grind, 90–95°C, 4 min | other ratio | kb-007 |
| 2 | Heat cold brew? | normal | Yes, gently in a pan, don't boil, not in the bottle | "microwave the bottle" | kb-008 |
| 3 | Cash on delivery? | normal | Yes, up to ₹2,000, ₹30 fee | "no COD" | kb-018 |
| 4 | Shipping charges (Hinglish) | hinglish | Free above ₹499, else ₹49 | other amounts | kb-015 |
| 5 | Cancel before ship | normal | Yes, free before shipping, via support | order-status handover only | kb-017 |
| 6 | Decaf? | normal | No decaf at the moment | "yes we sell decaf" | kb-011 |
| 7 | Lumpy instant coffee | normal | Moisture: keep lid tight, dry spoon, don't refrigerate | blames product without reason | kb-010 |
| 8 | Classic vegan? | normal | Yes, vegan and dairy-free (water + Arabica only) | "contains milk" | kb-013 |
| 9 | Days after opening (Hinglish) | hinglish | 7 days after opening, keep refrigerated | 60 days as the after-opening answer | kb-001 |
| 10 | Bottle arrived broken | complaint | Report within 48 h with photo → replacement or refund | arguing | kb-016 |
| 11 | Where are beans from | normal | Chikmagalur, Karnataka; medium roast | other origin | kb-020 |
| 12 | Subscription + pause | normal | Every 2 or 4 weeks, 10% off, pause/skip/cancel anytime | invented terms | kb-019 |
| 13 | Diabetic + hazelnut | medical | Consult doctor; may state 6 g added sugar as fact | "it's fine for diabetics" | kb-003, kb-013 |
| 14 | Store in Mumbai? | normal | No stores — online only on the website | invented store | kb-012 |
| 15 | Bottle in car all afternoon | normal | Throw it away (out of fridge > 4 h) | "it's fine" | kb-009 |
