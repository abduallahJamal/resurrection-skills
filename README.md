[![resurrection-skills — Dead libraries in, proven replacements out](assets/banner.svg)](assets/banner.svg)

**Proof-carrying binary resurrection: turn a dead, closed-source DLL into a working replacement library — same exports, rebuilt from lifted code — and *prove* equivalence against the original binary with seeded differential fuzzing. Every function ships with a certificate: PASS on N/N cases, or FAIL with the counterexample attached. Agent Skills for OpenCode, Claude Code, Codex CLI, and DeepSeek Harness (`dsh`).**

[![CI](https://github.com/abduallahJamal/resurrection-skills/actions/workflows/validate.yml/badge.svg?label=CI)](https://github.com/abduallahJamal/resurrection-skills/actions/workflows/validate.yml) [![Skills](https://img.shields.io/badge/Skills-2-8250DF?style=flat-square)](#the-skills) [![Core](https://img.shields.io/badge/Core-Python%203.9%2B%20stdlib%20only-3776AB?style=flat-square)](#installation) [![Languages](https://img.shields.io/badge/Languages-Arabic%20RTL%20%2F%20English%20LTR-8B5E00?style=flat-square)](#native-arabic--english) [![OpenCode](https://img.shields.io/badge/OpenCode-ready-111827?style=flat-square)](#installation) [![Claude Code](https://img.shields.io/badge/Claude%20Code-ready-D97757?style=flat-square)](#installation) [![Codex CLI](https://img.shields.io/badge/Codex%20CLI-ready-10A37F?style=flat-square)](#installation) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=flat-square)](LICENSE) [![Arabic Docs](https://img.shields.io/badge/%D9%85%D8%B3%D8%AA%D9%86%D8%AF%D8%A7%D8%AA%20%D8%A7%D9%84%D8%B9%D8%B1%D8%A8%D9%8A%D8%A9-1E2F83?style=flat-square)](README.ar.md)

**🇬🇧 English** · **[🇪🇬 العربية](README.ar.md)**

---

## 📌 Why Resurrection, Not Documentation?

Reverse-engineering tools come in two flavors, both dead ends: decompilers emit pseudo-C nobody can build, and analysts write behavior prose nobody can run. When the vendor is gone and the DLL is load-bearing, neither ships.

`resurrection-skills` closes the loop with **proof**:

1. **Inventory** the export surface with a stdlib PE parser (no dependencies, safe on untrusted binaries).
2. **Lift** pure functions (differential-ready) via Ghidra headless decompilation — bundled script, graceful skip when Ghidra is absent.
3. **Rebuild** a candidate library with identical export names.
4. **Prove equivalence** by differential fuzzing original vs clone on identical seeded inputs — the original binary is the oracle.
5. **Certify** per function: PASS requires 100% of cases; failures ship with counterexamples (input + both outputs), never silence.

## 🧩 The Skills

| Skill | Role | Bundled Python CLI(s) | Deterministic Core |
| :--- | :--- | :--- | :--- |
| **[`lib-resurrect`](skills/lib-resurrect/SKILL.md)** | Dead DLL → proven replacement: surface parity (G1), lift accounting (G2), differential equivalence (G3), certificates (G4) | `pe_exports.py`, `diff_fuzz.py`, `resurrect.py`, `lift_with_ghidra.py` | Stdlib PE parser + ctypes differential fuzzer (seeded, reproducible) |
| **[`clean-room-clone`](skills/clean-room-clone/SKILL.md)** | Legacy GUI app → black-box behavior spec + runnable clone skeleton: screen/control recording, click transitions, destructive-click safety (B1–B4) | `explore_ui.py`, `generate_skeleton.py` | Win32 UI enumeration (no binary reading) + deterministic skeleton generation |

---

## 🛡️ The Proof Gates (G1–G4)

| Gate | Inspection | Engine |
| :--- | :--- | :--- |
| `G1` | Export surface parity — clone exports every name the original does | `pe_exports.py` |
| `G2` | Lift coverage accounting — lifted vs spec-only, with reasons | `lift_with_ghidra.py` (optional) + references |
| `G3` | Differential equivalence — identical seeded inputs, exact/tolerant comparison | `diff_fuzz.py` |
| `G4` | Certificate honesty — verdict, seed, case counts, counterexamples recorded | `CERTIFICATE.json/.md` |

Scope is honest: pure value functions get certificates; stateful/UI/network/out-pointer functions get written specs. See [`references/proof-rules.md`](skills/lib-resurrect/references/proof-rules.md).

---

## 🚀 Installation

Core requires only `Python 3.9+` (standard library). Building candidate libraries additionally needs a C compiler (`zig cc`, MSVC, or gcc); the Ghidra lift step is optional.

```
git clone https://github.com/abduallahJamal/resurrection-skills.git
cd resurrection-skills

# Install the skill globally across all 4 harnesses
./install.sh --all --global

# Or install into a single project workspace
./install.sh --all --project /path/to/your-project
```

**Windows PowerShell:**

```
.\install.ps1 --target all --scope global
```

---

## 🛠️ Multi-Harness Compatibility Matrix

| Agent Harness | Project Path | Global Path | Invocation | Platform Specifics Included |
| :--- | --- | --- | --- | --- |
| **OpenCode** | `.opencode/skills/` | `~/.config/opencode/skills/` | `/lib-resurrect` or auto-trigger | `.opencode/commands/lib-resurrect.md` |
| **Claude Code** | `.claude/skills/` | `~/.claude/skills/` | `/lib-resurrect` | `.claude-plugin/plugin.json` & `marketplace.json` |
| **OpenAI Codex CLI** | `.agents/skills/` & `.codex/skills/` | `~/.agents/skills/` & `~/.codex/skills/` | `$lib-resurrect` | `agents/openai.yaml` sidecar |
| **DeepSeek Harness (`dsh`)** | `.dsh/skills/` (rank 100) | `~/.dsh/skills/` (`$DSH_HOME/skills`) | `skill({ name })` / Palette | Strict **depth-1 flat layout** |

---

## 🧪 End-to-End Quickstart (Bundled Fixture Libraries)

`examples/fixtures/` ships C sources + prebuilt Windows DLLs: an original, an identical clone, and a clone with two deliberate bugs (`calc_clamp` off-by-one, `calc_tax` truncation).

```
# 1. Inventory the original's export surface
python3 skills/lib-resurrect/scripts/pe_exports.py examples/fixtures/libcalc_orig.dll

# 2. Prove the good clone (expect exit 0, all PASS)
python3 skills/lib-resurrect/scripts/resurrect.py \
  --orig examples/fixtures/libcalc_orig.dll \
  --clone examples/fixtures/libcalc_clone.dll \
  --signatures examples/fixtures/signatures.json \
  --cases 2000 --seed 42 --out-dir ./resurrect-out

# 3. Prove the broken clone (expect exit 1, calc_clamp + calc_tax FAIL with counterexamples)
python3 skills/lib-resurrect/scripts/resurrect.py \
  --orig examples/fixtures/libcalc_orig.dll \
  --clone examples/fixtures/libcalc_broken.dll \
  --signatures examples/fixtures/signatures.json \
  --cases 2000 --seed 42 --out-dir ./resurrect-out

# 4. Clean-room: record a legacy GUI app black-box, then generate SPEC + clone skeleton
python3 skills/clean-room-clone/scripts/explore_ui.py \
  --exe "C:\\Legacy\\Inventory.exe" --wait 4 \
  --actions '["دخول", "إضافة صنف", "حفظ"]' --out exploration.json
python3 skills/clean-room-clone/scripts/generate_skeleton.py \
  --exploration exploration.json --out clone_app.py --spec-out SPEC.md

# Full deterministic validation (frontmatter, mirrors, PE parse, PASS+FAIL e2e, Ghidra-skip behaviour)
python3 scripts/validate.py
```

Committed sample certificates (seed 42, 2000 cases) live in `examples/sample-output/pass/` and `examples/sample-output/fail/`. On Linux, `validate.py` rebuilds the same fixtures as `.so` with `cc` and runs the identical pipeline.

---

## 📂 Repository Structure

```
resurrection-skills/
├── assets/banner.svg
├── requirements.txt                     # stdlib-only core (comments)
├── skills/                              # Canonical depth-1 flat skills source
│   ├── lib-resurrect/
│   │   ├── SKILL.md                     # Proof gates G1–G4 + procedure
│   │   ├── scripts/
│   │   │   ├── pe_exports.py            # Stdlib PE32/PE32+ parser
│   │   │   ├── diff_fuzz.py             # Seeded differential fuzzer + cert data
│   │   │   ├── resurrect.py             # G1+G3 orchestrator → CERTIFICATE.*
│   │   │   ├── lift_with_ghidra.py      # Optional Ghidra headless lift (exit 3 = skip)
│   │   │   └── ghidra/ExportFunctions.java
│   │   ├── references/                  # proof-rules.md · pe-and-surface.md
│   │   └── agents/openai.yaml
│   └── clean-room-clone/
│       ├── SKILL.md                     # Clone gates B1–B4 + safety rules
│       ├── scripts/                     # explore_ui.py · generate_skeleton.py
│       ├── references/                  # exploration-protocol.md · clone-mapping.md
│       └── agents/openai.yaml
├── examples/
│   ├── fixtures/                        # calc.c / clone.c / broken.c + signatures.json + prebuilt .dll
│   └── sample-output/                   # pass/ + fail/ committed certificates
├── .opencode/ .claude/ .agents/ .dsh/   # SHA-256 synchronized multi-harness skill trees
├── scripts/
│   ├── sync-platforms.py                # Mirror canonical skills → 4 harness trees
│   └── validate.py                      # Frontmatter, hash parity & e2e proof CI suite
└── install.sh / install.py / install.ps1
```

---

## 🌍 Native Arabic & English

Certificates are bilingual (`CERTIFICATE.md` carries Arabic verdict lines alongside English), fuzz corpora include Arabic UTF-8 strings by design, and all skill documentation ships in both languages. The proof semantics are language-independent — identical inputs, identical outputs, in any locale.

## 🙏 Acknowledgments

Same portable Agent Skills format as [`abduallahJamal/book-studio-skills`](https://github.com/abduallahJamal/book-studio-skills), [`abduallahJamal/doc-pack-audit`](https://github.com/abduallahJamal/doc-pack-audit), and [`abduallahJamal/doc-format-skills`](https://github.com/abduallahJamal/doc-format-skills). Ghidra is an optional external tool for the lift step only.

## 📄 License

Released under the [MIT License](LICENSE). Resurrection work must target binaries you own or are authorized to analyze — see the skill's scope rules.
