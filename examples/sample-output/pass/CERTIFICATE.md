# Resurrection Certificate — شهادة إحياء مكتبة

**Verdict / الحكم: PASS (معتمد)**

- Original / الأصل: `examples\fixtures\libcalc_orig.dll`
- Clone / النسخة المُحياة: `examples\fixtures\libcalc_clone.dll`
- Seed / البذرة: 42 | Cases per function / حالات لكل دالة: 2000

## G1 — Export surface parity / تطابق سطح الصادرات

- Original exports / صادرات الأصل: 6 (x64)
- Clone exports / صادرات النسخة: 6 (x64)
- Missing / مفقود: none
- Extra / زائد: none

## G3 — Differential equivalence / التكافؤ التفاضلي

| Function | Verdict | Passed | Counterexamples |
|---|---|---|---|
| calc_add | PASS | 2000/2000 | 0 |
| calc_clamp | PASS | 2000/2000 | 0 |
| calc_tax | PASS | 2000/2000 | 0 |
| calc_strlen | PASS | 2000/2000 | 0 |
| calc_hypot2 | PASS | 2000/2000 | 0 |
| calc_mix | PASS | 2000/2000 | 0 |

> Scope / النطاق: pure value functions only (no out-pointers, structs, or stateful calls). PASS means observationally equivalent on the generated inputs for this seed — see references/proof-rules.md.
