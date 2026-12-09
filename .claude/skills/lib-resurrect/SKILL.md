---
name: lib-resurrect
description: "Resurrect a dead Windows DLL into a working replacement library with proof: inventory PE exports, lift pure functions via Ghidra decompilation, rebuild same-named exports in C, then differential-fuzz original vs clone (seeded, thousands of cases) and issue per-function PASS/FAIL certificates with counterexamples. Use when asked to احيي مكتبة DLL ميتة, اعيد بناء مكتبة بدون سورس, اثبت تكافؤ المكتبة الجديدة, or resurrect/replace a closed-source DLL."
---

# `lib-resurrect` — Dead DLL In, Proven Replacement Out

**A resurrected function is "done" only when differential fuzzing against the original passes 100% of cases for the recorded seed — anything less ships as a written spec with its counterexample attached, never as silent code.**

Decompilers output pseudo-C nobody can build; documentation outputs prose nobody can run. This skill closes the loop: lift → rebuild → *prove equivalence against the original binary itself* → certificate. The original library is the oracle; the clone earns trust by surviving identical inputs.

## 1. When to Use / When Not

| Situation | Use this skill? |
| :--- | :--- |
| Vendor DLL dead/closed, replacement needed, pure computation functions dominate | **Yes** — core case |
| Whole-application behavior documentation (screens, workflows) | Partially — exports/inventory steps help; GUI cloning is a separate future skill |
| Stateful functions (globals, files, registry, network, UI) | Spec-only outcome: fuzzing will (correctly) refuse to certify; document them |
| Any license-circumvention, anti-tamper bypass, or key extraction | **Never** — client-owned binaries and data only; protected regions are reported as unreadable |

## 2. The Proof Gates (G1–G4)

| Gate | Check | Engine |
| :--- | :--- | :--- |
| `G1` | Export surface parity: clone exports every name the original does (PE or non-PE noted) | `pe_exports.py` via `resurrect.py` |
| `G2` | Lift coverage: every targeted export is either lifted to candidate C or listed spec-only with a reason | `lift_with_ghidra.py` (optional; exit 3 = Ghidra absent) + your accounting |
| `G3` | Differential equivalence: seeded fuzz, identical inputs to both libraries, exact (ints) / tolerance (floats) comparison | `diff_fuzz.py` via `resurrect.py` |
| `G4` | Certificate honesty: per-function verdict, case counts, seed, and counterexamples (up to 5) recorded; PASS requires 100% | `CERTIFICATE.json` + `CERTIFICATE.md` |

Proof rules, tolerances and hard limits (value-args only, no out-pointers/structs/state in v1): [`references/proof-rules.md`](references/proof-rules.md). PE surface details: [`references/pe-and-surface.md`](references/pe-and-surface.md).

## 3. Procedure

1. **Inventory (G1 baseline):**
   ```bash
   python3 skills/lib-resurrect/scripts/pe_exports.py vendor.dll --out surface-orig.json
   ```
   Record export names/ordinals, forwarders, and imports (dependencies the clone may need).
2. **Split the surface:** pure value functions (numbers/strings in → value out) are resurrection candidates. File/registry/network/UI/global-state functions go to the spec list immediately — say so in the report; do not waste lift effort on them.
3. **Lift (G2, optional tool):**
   ```bash
   python3 skills/lib-resurrect/scripts/lift_with_ghidra.py --dll vendor.dll --out lifted.c
   ```
   No Ghidra? The agent lifts by whatever decompiler is at hand — gate G2 only requires the *accounting* (lifted vs spec-only), not this specific tool. Clean the pseudo-C into compilable C keeping exact export names; stubs for callees outside the DLL (imports) must be declared, not silently inlined.
4. **Build the candidate** with the same export names (`zig cc -target x86_64-windows-gnu -shared`, `cl /LD`, or `gcc -shared` for `.so` targets). Missing export = instant G1 fail later — check `dumpbin`/pe_exports on your own build before fuzzing.
5. **Write signatures JSON** for targeted functions: arg/return types from {`i32 u32 i64 u64 f32 f64 bool cstr`} (see proof-rules). Wrong signature = meaningless certificate; when unsure, derive types from the lift (Ghidra's parameter types) and cross-check edge behavior (e.g. negative inputs on unsigned args).
6. **Prove (G1+G3+G4):**
   ```bash
   python3 skills/lib-resurrect/scripts/resurrect.py \
     --orig vendor.dll --clone libvendor_clone.dll \
     --signatures signatures.json --cases 2000 --seed 42 \
     --out-dir ./resurrect-out
   ```
   Exit `0` = certified. Exit `1` = read the counterexamples in `CERTIFICATE.md`, fix the candidate C, loop to step 4. **Never** tune the fuzzer inputs to make a failing clone pass — counterexamples are the product.
7. **Deliver:** clone library + `CERTIFICATE.json/.md` + spec list for non-resurrected exports + the signatures/seed used (reproducibility is part of the deliverable).

### Defaults

- Cases: 2000/function, seed 42 (deterministic; raise cases for certification-grade runs)
- Float comparison: relative tolerance `1e-9`, NaN==NaN, infinities must match exactly
- x64 Windows DLLs primary (`WinDLL`); Linux `.so` via `CDLL` identical logic; 32-bit stdcall also via `WinDLL`

## 4. Report Contract (Final Message Must Contain)

- Verdict line: `CERTIFIED / NOT CERTIFIED — n/m functions PASS`
- Per-function table: verdict, passed/total, seed, counterexamples (input + both outputs) for every FAIL
- G1 result: missing/extra exports; G2 accounting: lifted vs spec-only counts with reasons
- Explicit limits: functions excluded from proof (stateful/out-pointer/struct) named, not buried

## 5. Failure Modes

| Symptom | Cause | Fix |
| :--- | :--- | :--- |
| `resurrect.py` exit 1, G1 missing exports | Candidate build didn't export every original name | Check dllexport/visibility + def file; re-run pe_exports on the clone |
| Function ERROR "missing export" in fuzz | Signature name typo or clone built without it | Fix signatures/build; ERROR never counts as PASS |
| Clone crashes process during fuzz | Wrong signature (pointer/struct mismatch) or candidate bug | Isolate by function (run that spec alone); a crashing clone is a FAIL with the crash as counterexample — fix candidate C, never the harness |
| Float FAILs on last-bit differences | libm/optimization differences (`-O2` vs original build) | Tolerance is 1e-9 relative; beyond that it's a real divergence — attach counterexample, decide spec vs fix consciously |
| Ghidra step exit 3 | Ghidra not installed | Install + `GHIDRA_HOME`/PATH, or lift with another decompiler; proof pipeline is unaffected |
| PASS but suspiciously perfect on stateful API | Function reads hidden global state both libs happen to share... they don't share — equal outputs on fresh processes are meaningful only per-process | Keep processes separate per library (ctypes load does this); document stateful exclusions in G2 accounting |
