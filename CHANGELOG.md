# Changelog

All notable changes to `resurrection-skills` are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versioning is [SemVer](https://semver.org/).

## [Unreleased]

### Roadmap
- Clean-room GUI behavioral cloning skill (black-box screen/workflow resurrection with trace-replay diffing) as a sibling in this suite.

## [1.0.0] — 2026-12-09

### Added
- `lib-resurrect` skill: proof-carrying DLL resurrection — stdlib PE export-surface parser (G1), optional Ghidra-headless lift (G2, graceful skip exit 3), seeded differential fuzzer original-vs-clone (G3), and bilingual CERTIFICATE.json/.md output with per-function verdicts and counterexamples (G4).
- Fixture libraries (`examples/fixtures/`): original/clone/broken C sources + prebuilt Windows DLLs + signatures; committed PASS/FAIL sample certificates under `examples/sample-output/`.
- Suite infrastructure mirroring sibling suites: canonical `skills/` tree, synchronized harness mirrors, `install.{sh,ps1,py}`, deterministic `scripts/validate.py` CI gate (stdlib core; builds `.so` fixtures with `cc` on Linux), bilingual READMEs, MIT license.
