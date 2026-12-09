# Changelog

All notable changes to `resurrection-skills` are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versioning is [SemVer](https://semver.org/).

## [Unreleased]

### Roadmap
- UIA-deep exploration for custom-drawn/Qt/Electron surfaces (beyond Win32 HWND enumeration).

## [1.1.0] — 2026-12-09

### Added
- `clean-room-clone` skill: black-box GUI behavioral cloning — Win32 screen/control recording, safe click-transitions (destructive buttons skipped by default), bilingual SPEC.md, and a runnable Tkinter clone skeleton with wired transitions. Includes packaged-app pid fallback (image-name resolution) proven live against modern Notepad.

## [1.0.0] — 2026-12-09

### Added
- `lib-resurrect` skill: proof-carrying DLL resurrection — stdlib PE export-surface parser (G1), optional Ghidra-headless lift (G2, graceful skip exit 3), seeded differential fuzzer original-vs-clone (G3), and bilingual CERTIFICATE.json/.md output with per-function verdicts and counterexamples (G4).
- Fixture libraries (`examples/fixtures/`): original/clone/broken C sources + prebuilt Windows DLLs + signatures; committed PASS/FAIL sample certificates under `examples/sample-output/`.
- Suite infrastructure mirroring sibling suites: canonical `skills/` tree, synchronized harness mirrors, `install.{sh,ps1,py}`, deterministic `scripts/validate.py` CI gate (stdlib core; builds `.so` fixtures with `cc` on Linux), bilingual READMEs, MIT license.
