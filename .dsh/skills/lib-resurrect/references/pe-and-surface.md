# PE Surface Inventory (G1) — How pe_exports.py Works

## 1. What Is Parsed (stdlib `struct` only)

- DOS header → `e_lfanew` → PE signature → COFF header (machine, section count)
- Optional header magic → PE32 (0x10B) or PE32+ (0x20B); data directories for exports (index 0) and imports (index 1)
- Section table → RVA→file-offset mapping for all directory reads
- Export directory: DLL internal name, ordinal base, function RVA table, name table + ordinal table joined by index; RVAs inside the export directory range are **forwarders** (string like `NTDLL.RtlFoo`) and reported as such, not code
- Import descriptors: DLL names + thunk walks (name hints or `#ordinal`)

Output JSON: `machine`, `is64`, `dll_name`, `exports[{name, ordinal, rva, forwarder}]`, `imports[{dll, functions[]}]`, `sections[]`.

## 2. Surface Parity Rules (G1)

| Situation | Verdict impact |
| :--- | :--- |
| Clone missing an original export name | **G1 FAIL** — CERTIFICATE verdict FAIL regardless of fuzz |
| Clone has extra exports | Reported, not fatal (extensions are legitimate; downstream linking only needs the originals) |
| Forwarded exports | Compared by name like any export; the clone may implement locally instead of forwarding |
| Ordinal-only exports (no name) | Listed with `name: null`; parity compares the named set — note ordinals in the report if the consumer links by ordinal |
| Non-PE candidate (e.g. Linux `.so`) | Surface check skipped with a note; function coverage then rests entirely on the signatures list — expand signatures accordingly |

## 3. Practical Notes

- **Internal DLL name ≠ filename.** `dll_name` comes from the export directory; a clone built as `libcalc_clone.dll` reporting `libcalc_orig.dll` internally is fine — parity is about export *names*, not the internal string.
- **Imports are hints for G2.** Callees the original imports (CRT, `KERNEL32`, vendor helpers) tell you which lifted code needs declarations/stubs in the candidate build.
- **No execution safety:** parsing is pure byte reading — safe on untrusted binaries. Loading (fuzzing) executes the code; only fuzz libraries you are authorized to run, ideally in a VM/sandbox for unknown-origin binaries.
