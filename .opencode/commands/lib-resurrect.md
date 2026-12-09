---
description: Resurrect a dead DLL into a proven replacement library
argument-hint: "[library.dll] [--signatures signatures.json]"
---

Load the `lib-resurrect` skill and follow it exactly.

Target library: $ARGUMENTS

Pipeline:
1. `python3 skills/lib-resurrect/scripts/pe_exports.py <library.dll>`
2. Lift pure exports (`lift_with_ghidra.py` if Ghidra present) and write candidate C with identical export names; build the clone.
3. Prove: `python3 skills/lib-resurrect/scripts/resurrect.py --orig <library.dll> --clone <clone.dll> --signatures <signatures.json> --out-dir ./resurrect-out`

Deliver the clone + CERTIFICATE.md/json. Quote per-function verdicts and every
counterexample. Never tune fuzz inputs to make a failing clone pass.
