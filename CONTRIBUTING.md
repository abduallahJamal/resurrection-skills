# Contributing

## Rules of the repo

1. **Canonical source is `skills/<skill-name>/`** — never edit harness mirrors by
   hand; run `python3 scripts/sync-platforms.py` after canonical edits.
2. **Core stays dependency-light.** Deterministic scripts use the Python standard
   library (`struct` PE parsing, `ctypes` fuzzing). External tools (Ghidra,
   compilers) are optional steps with graceful, documented skip behaviour —
   never hard requirements for the proof pipeline.
3. **Certificates are earned, not claimed.** Any change to generators, tolerances
   or comparison rules must be reflected in `references/proof-rules.md` and must
   keep the committed PASS/FAIL fixture expectations in `scripts/validate.py`
   meaningful (identical clone PASSes; broken clone FAILs exactly `calc_clamp`
   and `calc_tax`).
4. **Scope ethics are part of the product.** No license circumvention, no key
   extraction, no protection bypass — owned/authorized binaries only. Loading
   unknown binaries for fuzzing belongs in a sandbox; say so in any doc you add.

## Before opening a PR

```bash
python3 scripts/sync-platforms.py
python3 scripts/validate.py   # must print ALL CHECKS PASSED
```

## Adding a skill

Mirror an existing skill folder (portable frontmatter `SKILL.md`, `scripts/`,
`references/`, `agents/openai.yaml`), add its end-to-end check to
`scripts/validate.py`, a row to both READMEs, and an `.opencode/commands/` file.
