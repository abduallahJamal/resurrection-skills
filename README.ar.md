[![resurrection-skills — إحياء المكتبات الميتة بشهادات إثبات](assets/banner.svg)](assets/banner.svg)

**إحياء مثبت للملفات الثنائية: حوّل DLL مقفول ميت لمكتبة بديلة شغالة — نفس الـ exports، معاد بناؤها من كود مفكوك — و**اثبت** التكافؤ ضد الأصلية نفسها باختبار تفاضلي مزروع ببذرة ثابتة. كل دالة ليها شهادة: PASS على كل الحالات أو FAIL مع المثال المضاد مرفق. سكيلز لـ OpenCode وClaude Code وCodex CLI وDeepSeek Harness.**

[![CI](https://github.com/abduallahJamal/resurrection-skills/actions/workflows/validate.yml/badge.svg?label=CI)](https://github.com/abduallahJamal/resurrection-skills/actions/workflows/validate.yml) [![Skills](https://img.shields.io/badge/Skills-2-8250DF?style=flat-square)](#السكيلز) [![Core](https://img.shields.io/badge/Core-Python%203.9%2B%20stdlib%20only-3776AB?style=flat-square)](#التثبيت) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=flat-square)](LICENSE) [![English Docs](https://img.shields.io/badge/English%20Docs-1E2F83?style=flat-square)](README.md)

**[🇬🇧 English](README.md)** · **🇪🇬 العربية**

---

## 📌 ليه إحياء مثبت بدل التوثيق؟

أدوات الهندسة العكسية طرفين وكلاهما طريق مسدود: المفككات بتطلع pseudo-C ميت محدش بيبنيه، والمحللين بيكتبوا كلام سلوك محدش بيشغّله. لما الشركة المنفذة تقفل والـ DLL هي اللي النظام واقف عليها، الاتنين ميوصّلوش.

`resurrection-skills` بتقفل الحلقة **بالإثبات**:

1. **جرد** سطح الصادرات بمحلل PE قياسي (من غير أي مكتبات، وآمن على ملفات غير موثوقة)
2. **رفع** الدوال الصرفة عبر فك Ghidra (اختياري — تخطي راقي عند غيابه)
3. **بناء** نسخة مرشحة بنفس أسماء الصادرات
4. **إثبات التكافؤ** باختبار تفاضلي: نفس المدخلات المزروعة للأصلية والنسخة — الأصلية هي الـ oracle
5. **شهادة** لكل دالة: PASS معناها 100%، والفشل بييجي مع أمثلة مضادة (مدخلات + مخرجين) مش بصمت

## 🧩 السكيلز

| السكيلز | الدور | CLI المرفق | المحرك الحتمي |
| :--- | :--- | :--- | :--- |
| **[`lib-resurrect`](skills/lib-resurrect/SKILL.md)** | DLL ميتة ← بديلة مثبتة: تطابق سطح (G1) + محاسبة رفع (G2) + تكافؤ تفاضلي (G3) + شهادات (G4) | `pe_exports.py` · `diff_fuzz.py` · `resurrect.py` · `lift_with_ghidra.py` | محلل PE قياسي + مفاضل ctypes ببذرة ثابتة قابلة للإعادة |
| **[`clean-room-clone`](skills/clean-room-clone/SKILL.md)** | تطبيق واجهات قديم ← مواصفة سلوكية + هيكل استنساخ شغال: تسجيل شاشات وعناصر وانتقالات نقر من غير قراءة الباينري (B1–B4) | `explore_ui.py` · `generate_skeleton.py` | تعداد نوافذ Win32 (من غير قراءة ملفات) + توليد هيكل حتمي |

النطاق صريح: الدوال الصرفة قيماً بتاخد شهادات؛ والدوال ذات الحالة/الواجهات/الشبكة بتاخد مواصفات مكتوبة — شوف [`references/proof-rules.md`](skills/lib-resurrect/references/proof-rules.md).

## 🛡️ بوابات الإثبات (G1–G4)

| البوابة | الفحص | المحرك |
| :--- | :--- | :--- |
| `G1` | تطابق سطح الصادرات — كل اسم عند الأصل موجود عند النسخة | `pe_exports.py` |
| `G2` | محاسبة تغطية الرفع — مرفوع مقابل مواصفات فقط مع السبب | `lift_with_ghidra.py` (اختياري) |
| `G3` | تكافؤ تفاضلي — مدخلات مزروعة متطابقة، مقارنة دقيقة/متسامحة للفلات | `diff_fuzz.py` |
| `G4` | أمانة الشهادة — حكم وبذرة وعدادات وأمثلة مضادة مسجلة | `CERTIFICATE.json/.md` |

## 🚀 التثبيت

النواة تحتاج `Python 3.9+` فقط (مكتبة قياسية). بناء النسخ المرشحة يحتاج مترجم C (`zig cc` أو MSVC أو gcc)، وخطوة Ghidra اختيارية.

```
git clone https://github.com/abduallahJamal/resurrection-skills.git
cd resurrection-skills
.\install.ps1 --target all --scope global
```

## 🧪 تجربة سريعة (مكتبات اختبار مرفقة)

`examples/fixtures/` فيها سورسات C وDLLs ويندوز مبنية مسبقاً: أصلية، ونسخة مطابقة سليمة، ونسخة فيها bug مقصود في دالتين (`calc_clamp` و`calc_tax`).

```
python skills/lib-resurrect/scripts/pe_exports.py examples/fixtures/libcalc_orig.dll

python skills/lib-resurrect/scripts/resurrect.py --orig examples/fixtures/libcalc_orig.dll --clone examples/fixtures/libcalc_clone.dll --signatures examples/fixtures/signatures.json --cases 2000 --seed 42 --out-dir ./resurrect-out
# المتوقع: PASS كامل وخروج 0

python skills/lib-resurrect/scripts/resurrect.py --orig examples/fixtures/libcalc_orig.dll --clone examples/fixtures/libcalc_broken.dll --signatures examples/fixtures/signatures.json --cases 2000 --seed 42 --out-dir ./resurrect-out
# المتوقع: FAIL في calc_clamp وcalc_tax مع أمثلة مضادة وخروج 1

python scripts/validate.py
```

الشهادات المولّدة والمثبتة (بذرة 42، 2000 حالة) في `examples/sample-output/pass/` و`fail/`. على لينكس، الـ validate بيعيد بناء نفس المكتبات `.so` بـ `cc` وبيشغّل نفس خط الإثبات.

## 📂 هيكل الريبو

```
resurrection-skills/
├── skills/lib-resurrect/              # SKILL.md + scripts/ (pe · fuzz · resurrect · lift)
│   ├── references/                    # proof-rules.md · pe-and-surface.md
│   └── agents/openai.yaml
├── examples/fixtures/                 # calc.c · clone.c · broken.c · signatures.json · *.dll
├── examples/sample-output/            # شهادات pass/ وfail/ المثبتة
├── .opencode/ .claude/ .agents/ .dsh/   # نسخ متزامنة للمصدر
├── scripts/                           # sync-platforms.py · validate.py
└── install.sh / install.py / install.ps1
```

## 🌍 عربي وإنجليزي

الشهادات ثنائية اللغة (`CERTIFICATE.md` فيه أسطر حكم عربية جنب الإنجليزية)، ونصوص الاختبار العشوائية تشمل سلاسل عربية UTF-8 أصلية، وكل التوثيق باللغتين. دلالات الإثبات مستقلة عن اللغة — نفس المدخلات = نفس المخرجات في أي بيئة.

## 📄 الترخيص

[MIT](LICENSE) — نفس تنسيق `book-studio-skills` و`doc-pack-audit` و`doc-format-skills`. شغل الإحياء على ملفات تملكها أو مخوّل بتحليلها فقط — قواعد النطاق مكتوبة جوه السكيلز.
