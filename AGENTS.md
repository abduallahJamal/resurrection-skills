# AGENTS.md — resurrection-skills

Instructions for any coding agent working in this repository.

## Layout law

- `skills/<skill-name>/` is the **only canonical source** (depth-1 flat).
  Copies under `.opencode/skills/`, `.claude/skills/`, `.agents/skills/`,
  `.dsh/skills/` are generated mirrors — regenerate with
  `python3 scripts/sync-platforms.py`, never hand-edit.

## Proof contract (do not weaken)

- A function is resurrected only at **100% differential PASS** for the recorded
  seed/cases. Counterexamples are deliverables — never tune fuzz inputs,
  tolerances, or generators to make a failing clone pass.
- Stateful / out-pointer / struct / UI / network functions are spec-only (G2
  accounting). Never issue certificates for them.
- Core scripts stay **standard-library only**. Ghidra and C compilers are
  optional external steps with documented skip behaviour (lift exit 3).
- Work only on binaries the user owns or is authorized to analyze. No license
  circumvention, no key extraction, no protection bypass — ever.

## Verify before claiming done

```bash
python3 scripts/sync-platforms.py   # if you touched a canonical skill
python3 scripts/validate.py         # must print ALL CHECKS PASSED
```

Fixture invariants validate.py depends on: identical clone PASSes everything;
broken clone FAILs exactly `calc_clamp` and `calc_tax`. If you change fixture C
sources, rebuild the committed DLLs and update expectations in the same commit.
