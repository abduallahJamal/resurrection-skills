---
name: clean-room-clone
description: "Clean-room behavioral cloning of a Windows GUI application: record screens, controls and click-transitions black-box via Win32 window messages (no binary reading), emit a bilingual behavior SPEC and a runnable Tkinter clone skeleton with wired transitions, safely skipping destructive-looking buttons. Use when asked to استنسخ برنامج من واجهته, اعمل نسخة من شاشات البرنامج القديم, وثق شاشات البرنامج بدون سورس, or clone a GUI app clean-room from its observable UI."
---

# `clean-room-clone` — Rebuild the Screens, Never Touch the Binary

**Clean-room law: everything recorded comes from what any user can see — window titles, control texts/classes, and the transitions buttons cause. No binary bytes are read, no hooks, no injection. If a control's text is invisible to Win32 enumeration, it is reported as unobservable, never guessed.**

The vendor is gone but the application still runs. This skill treats the running program as the only specification: it explores the UI like a user would, records a screen/transition map, writes a bilingual behavior spec, and generates a runnable clone skeleton whose recorded transitions are already wired.

## 1. When to Use / When Not

| Situation | Use this skill? |
| :--- | :--- |
| Legacy GUI app still executes; source lost; screens/workflows must be reimplemented | **Yes** — core case |
| Library/DLL with pure functions to resurrect with proof | No — use `lib-resurrect` (function-level certificates) |
| Custom-drawn / Qt / Electron surface with no child HWNDs | Partially — explorer reports the thin surface honestly; UIA-based deep exploration is future work, say so |
| Anything requiring reading binary bytes, memory, or traffic | **Never** under this skill — that is a different, explicitly-authorized engagement |

## 2. The Clone Gates (B1–B4)

| Gate | Check | Engine |
| :--- | :--- | :--- |
| `B1` | Black-box purity: recordings contain only Win32-visible titles/classes/texts | `explore_ui.py` (no file reads of the target binary) |
| `B2` | Exploration coverage: every attempted action recorded as clicked / not_found / skipped_destructive | `explore_ui.py` transitions + errors |
| `B3` | Spec completeness: SPEC.md renders every screen, control, transition and the clone checklist | `generate_skeleton.py --spec-out` |
| `B4` | Skeleton fidelity: generated app compiles, every recorded transition wired to a screen switch, unwired buttons explicit stubs | `generate_skeleton.py` output (py_compile in CI) |

Exploration protocol, screen fingerprinting, and the destructive-click safety rule: [`references/exploration-protocol.md`](references/exploration-protocol.md). Widget mapping and skeleton conventions: [`references/clone-mapping.md`](references/clone-mapping.md).

## 3. Procedure

1. **Safety first:** decide the click script. Destructive-looking buttons (حذف، مسح، delete، format…) are skipped and recorded by default — only pass `--allow-destructive` on a throwaway copy of the data, never on production data.
2. **Explore:**
   ```bash
   python3 skills/clean-room-clone/scripts/explore_ui.py \
     --exe "C:\\Legacy\\Inventory.exe" --wait 4 \
     --actions '["دخول", "إضافة صنف", "حفظ"]' \
     --out exploration.json
   ```
   Attach mode (`--pid`) for an already-running app never kills it; launched processes are terminated afterwards unless `--keep-open`. On a locked/UAC-elevated target the explorer sees nothing — report that instead of retrying blindly.
3. **Generate spec + skeleton:**
   ```bash
   python3 skills/clean-room-clone/scripts/generate_skeleton.py \
     --exploration exploration.json --out clone_app.py --spec-out SPEC.md
   ```
4. **Verify the skeleton:** `python -m py_compile clone_app.py`, run it, walk every screen. Buttons marked stub = behavior not yet recorded/implemented — list them from SPEC.md.
5. **Close the loop (recommended):** explore *your clone* the same way and diff the two `exploration.json` files screen-by-screen; mismatches are your remaining work list. (Manual diff in v1 — no automated differ yet.)

### Defaults

- Launch wait 3s, action wait 0.8s; screenshots off (`--screenshots DIR` opts into best-effort BMP captures)
- Click matching: exact text first, substring fallback; `BM_CLICK` message only — no synthetic mouse coordinates
- Screen identity: fingerprint of sorted (class, text, control-id) per top-level window

## 4. Report Contract (Final Message Must Contain)

- Verdict line: `RECORDED — n screens, m transitions, k skipped-destructive`
- Screen inventory (id + title) and transition list (from --[button]--> to)
- Honest gaps: actions not_found, controls with empty text (icon-only), surfaces invisible to Win32 enumeration, screenshot errors
- Deliverables: exploration.json + SPEC.md + clone_app.py paths, skeleton compile status

## 5. Failure Modes

| Symptom | Cause | Fix |
| :--- | :--- | :--- |
| Exit `3` SKIP | Not running on Windows | Run on Windows; generator half works anywhere from a recorded JSON |
| 0 screens found | App elevated (UAC), wrong pid, or startup splash still showing | Match integrity level (run explorer elevated), extend `--wait`, or attach via `--pid` after manual login |
| One giant screen, few controls | Custom-drawn/Qt/Electron surface (single child surface window) | Recorded honestly as such; deep UIA exploration is out of v1 scope — disclose, don't fabricate controls |
| Button "not found" | Owner-drawn button text lives outside HWND text | Note it in SPEC gaps; click by coordinates is deliberately unsupported in v1 |
| Click did nothing visible | Button needs keyboard focus/real mouse message on this framework | Try the action after focusing the window (manual pre-step), record result honestly either way |
| Skeleton buttons all stub | Exploration recorded no transitions (no `--actions` given) | Re-explore with a click script; transitions are the wiring source |
