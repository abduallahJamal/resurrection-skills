# Clean-Room Behavior Spec — مواصفة سلوكية (غرفة نظيفة)

- Source application / البرنامج الأصلي: `InventoryLegacy.exe`
- Method / المنهج: clean-room: Win32 window texts/classes + BM_CLICK only; no binary reading
- Screens recorded / شاشات مسجلة: 4
- Transitions recorded / انتقالات مسجلة: 7

## Screens / الشاشات

### screen-login — تسجيل الدخول

| Widget | Text | Win32 class | Clone wiring |
|---|---|---|---|
| Label | اسم المستخدم | Static | — |
| Entry |  | Edit | — |
| Label | كلمة المرور | Static | — |
| Entry |  | Edit | — |
| Button | دخول | Button | → screen-main |
| Button | إلغاء | Button | stub |

### screen-main — نظام المخزون — الرئيسية

| Widget | Text | Win32 class | Clone wiring |
|---|---|---|---|
| Label | مرحباً بك في نظام المخزون | Static | — |
| Button | إضافة صنف | Button | → screen-add-item |
| Button | التقارير | Button | → screen-reports |
| Button | حذف صنف | Button | stub |
| Listbox |  | ListBox | — |

### screen-add-item — إضافة صنف

| Widget | Text | Win32 class | Clone wiring |
|---|---|---|---|
| Label | اسم الصنف | Static | — |
| Entry |  | Edit | — |
| Label | الكمية | Static | — |
| Entry |  | Edit | — |
| Button | حفظ | Button | → screen-main |
| Button | إلغاء | Button | → screen-main |

### screen-reports — التقارير

| Widget | Text | Win32 class | Clone wiring |
|---|---|---|---|
| Label | اختر التقرير | Static | — |
| Combobox |  | ComboBox | — |
| Button | عرض | Button | stub |
| Button | عودة | Button | → screen-main |

## Workflows / مسارات العمل (transitions)

- `screen-login` --[دخول]--> `screen-main` (clicked)
- `screen-main` --[إضافة صنف]--> `screen-add-item` (clicked)
- `screen-main` --[حذف صنف]--> `screen-main` (skipped_destructive)
- `screen-add-item` --[حفظ]--> `screen-main` (clicked)
- `screen-add-item` --[إلغاء]--> `screen-main` (clicked)
- `screen-main` --[التقارير]--> `screen-reports` (clicked)
- `screen-reports` --[عودة]--> `screen-main` (clicked)

## Skipped destructive actions / إجراءات مدمرة تم تخطيها

- حذف صنف (لم يُنقر — destructive-looking, skipped by safety rule)

## Clone checklist / قائمة بناء النسخة

- [ ] Screen `screen-login` (تسجيل الدخول)
- [ ] Screen `screen-main` (نظام المخزون — الرئيسية)
- [ ] Screen `screen-add-item` (إضافة صنف)
- [ ] Screen `screen-reports` (التقارير)
- [ ] Run the skeleton, open every screen, and replace stubs with real behavior
- [ ] Re-explore the clone and diff its exploration.json against this spec

