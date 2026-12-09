# Resurrection Certificate — شهادة إحياء مكتبة

**Verdict / الحكم: FAIL (مرفوض)**

- Original / الأصل: `examples\fixtures\libcalc_orig.dll`
- Clone / النسخة المُحياة: `examples\fixtures\libcalc_broken.dll`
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
| calc_clamp | FAIL | 1353/2000 | 5 |
| calc_tax | FAIL | 1153/2000 | 5 |
| calc_strlen | PASS | 2000/2000 | 0 |
| calc_hypot2 | PASS | 2000/2000 | 0 |
| calc_mix | PASS | 2000/2000 | 0 |

## Counterexamples / أمثلة مضادة

### calc_clamp (FAIL)
- input=[-436, -1164949300, -822] orig=-822 clone=-823
- input=[65536, -1396662393, -727] orig=-727 clone=-728
- input=[2, -2147483648, -555] orig=-555 clone=-556
- input=[1689716836, 1496159513, 0] orig=0 clone=-1
- input=[2, -2, -100] orig=-100 clone=-101

### calc_tax (FAIL)
- input=[-185, 65535] orig=-1211 clone=-1212
- input=[65536, 63427579] orig=415678982 clone=415678981
- input=[-1343074662, -284205092] orig=1491428106 clone=1491428105
- input=[2147483647, -1] orig=-214747 clone=-214748
- input=[1906514756, -1843756584] orig=-1904980286 clone=-1904980287

> Scope / النطاق: pure value functions only (no out-pointers, structs, or stateful calls). PASS means observationally equivalent on the generated inputs for this seed — see references/proof-rules.md.
