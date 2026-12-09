# Exploration Protocol — Recording Honestly

Read this before disputing a screen/transition record or extending coverage.

## 1. What the Explorer Sees (and only this)

`explore_ui.py` uses plain Win32 window messages against the target's own windows:

- `EnumWindows` filtered by process id → top-level screens (visible only)
- `EnumChildWindows` → controls with class name, window text, dialog control id, visible/enabled flags
- `SendMessage(BM_CLICK)` for button actions named in `--actions`

It never opens the executable file, reads its memory, installs hooks, or injects code. If a control draws its label itself (owner-drawn buttons, Qt/Electron surfaces), its text simply does not exist for this recorder — the SPEC gap list must say so.

## 2. Screen Identity

A screen = one visible top-level window. Identity = fingerprint: SHA-256 (16 hex chars) over the sorted list of `(class, text, control-id)` triples of its descendants. Same dialog reopened with same contents ⇒ same screen id; different contents (e.g. a list filled with rows) ⇒ different fingerprint and a new screen record. Dynamic lists therefore multiply screens — acceptable in v1, disclosed in SPEC.

## 3. Actions & Safety

- Actions are exact-visible-text button names, clicked in list order; each attempt is recorded: `clicked`, `not_found`, or `skipped_destructive`.
- **Destructive rule:** any button whose text contains حذف / مسح / إفراغ / تهيئة / إيقاف / إنهاء / إزالة / تنسيق القرص / delete / remove / erase / format / shutdown / clear all / wipe is **not clicked** unless `--allow-destructive`. Exploration against production data must never pass that flag.
- After each click, all top windows are re-snapshotted; the transition target is the first screen id different from the source (`primary` stays if none changed — e.g. a button that only toggles a checkbox).
- Launched processes are terminated at the end (`--keep-open` to opt out). Attach mode (`--pid`) never terminates anything.

## 4. Screenshots (optional)

`--screenshots DIR` captures each top window via `PrintWindow` (fallback `BitBlt`) into 24-bit BMP files named `screen-<n>-<fingerprint8>.bmp`. Best-effort per window: failures land in the screen record as `screenshot_error`, never abort the exploration.

## 5. Known Blind Spots (disclose, don't paper over)

- UAC-elevated targets seen from a non-elevated explorer: zero windows (integrity isolation) — match levels or attach after manual launch
- Secure desktop / lock screen: nothing enumerable
- Custom-drawn surfaces (Qt, Electron, Direct2D apps): often a single child surface with no per-button HWNDs
- Icon-only buttons: empty text; clickable only if another visible control shares the flow — recorded as gaps
