#!/usr/bin/env python3
"""resurrect: proof pipeline — PE surface parity (G1) + differential equivalence (G3).

Compares an original library against a resurrected candidate:
  G1  Export surface parity (PE files): clone must export every name the
      original exports (extras are reported, not fatal).
  G3  Differential equivalence: identical generated inputs (seeded) to both
      libraries via ctypes; outputs compared per function. 100% required.

Emits CERTIFICATE.json + CERTIFICATE.md in --out-dir. Exit codes:
0 = certified (surface parity + all functions PASS), 1 = any gate failed,
2 = load/signature/input errors.
"""

from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pe_exports  # noqa: E402
import diff_fuzz  # noqa: E402


def surface_parity(orig_path: str, clone_path: str) -> dict:
    result = {"checked": False, "missing_exports": [], "extra_exports": [],
              "note": None}
    try:
        orig_info = pe_exports.parse_pe(Path(orig_path).read_bytes())
        clone_info = pe_exports.parse_pe(Path(clone_path).read_bytes())
    except (pe_exports.PEError, struct.error, OSError) as exc:
        result["note"] = f"surface check skipped (non-PE or unreadable): {exc}"
        return result
    orig_names = {e["name"] for e in orig_info["exports"] if e["name"]}
    clone_names = {e["name"] for e in clone_info["exports"] if e["name"]}
    result["checked"] = True
    result["orig_arch"] = orig_info["machine"]
    result["clone_arch"] = clone_info["machine"]
    result["missing_exports"] = sorted(orig_names - clone_names)
    result["extra_exports"] = sorted(clone_names - orig_names)
    result["orig_export_count"] = len(orig_names)
    result["clone_export_count"] = len(clone_names)
    return result


def render_certificate_md(cert: dict) -> str:
    verdict_ar = "معتمد" if cert["verdict"] == "PASS" else "مرفوض"
    lines = [
        "# Resurrection Certificate — شهادة إحياء مكتبة",
        "",
        f"**Verdict / الحكم: {cert['verdict']} ({verdict_ar})**",
        "",
        f"- Original / الأصل: `{cert['orig']}`",
        f"- Clone / النسخة المُحياة: `{cert['clone']}`",
        f"- Seed / البذرة: {cert['seed']} | Cases per function / حالات لكل دالة: {cert['cases_per_function']}",
        "",
        "## G1 — Export surface parity / تطابق سطح الصادرات",
        "",
    ]
    surf = cert["surface"]
    if not surf["checked"]:
        lines.append(f"- Not checked: {surf.get('note')}")
    else:
        lines.append(f"- Original exports / صادرات الأصل: {surf['orig_export_count']} ({surf['orig_arch']})")
        lines.append(f"- Clone exports / صادرات النسخة: {surf['clone_export_count']} ({surf['clone_arch']})")
        lines.append(f"- Missing / مفقود: {surf['missing_exports'] or 'none'}")
        lines.append(f"- Extra / زائد: {surf['extra_exports'] or 'none'}")
    lines += ["", "## G3 — Differential equivalence / التكافؤ التفاضلي", "",
              "| Function | Verdict | Passed | Counterexamples |",
              "|---|---|---|---|"]
    for name, f in cert["functions"].items():
        lines.append(f"| {name} | {f['verdict']} | {f['passed']}/{f['cases']} | {len(f['counterexamples'])} |")
    lines.append("")
    failures = [(n, f) for n, f in cert["functions"].items() if f["verdict"] != "PASS"]
    if failures:
        lines += ["## Counterexamples / أمثلة مضادة", ""]
        for name, f in failures:
            lines.append(f"### {name} ({f['verdict']})")
            if f.get("error"):
                lines.append(f"- {f['error']}")
            for ce in f["counterexamples"]:
                lines.append(f"- input={ce['input']} orig={ce['orig']} clone={ce['clone']}")
            lines.append("")
    lines.append(
        "> Scope / النطاق: pure value functions only (no out-pointers, structs, or "
        "stateful calls). PASS means observationally equivalent on the generated "
        "inputs for this seed — see references/proof-rules.md."
    )
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Resurrection proof pipeline (surface + differential).")
    parser.add_argument("--orig", required=True, help="Original library (.dll/.so)")
    parser.add_argument("--clone", required=True, help="Resurrected candidate library")
    parser.add_argument("--signatures", required=True, help="Signatures JSON")
    parser.add_argument("--cases", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out-dir", default="./resurrect-out")
    args = parser.parse_args(argv)

    sig_path = Path(args.signatures)
    if not sig_path.is_file():
        print(f"error: signatures file not found: {sig_path}", file=sys.stderr)
        return 2
    try:
        signatures = json.loads(sig_path.read_text(encoding="utf-8")).get("functions", [])
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        print(f"error: invalid signatures JSON: {exc}", file=sys.stderr)
        return 2

    surface = surface_parity(args.orig, args.clone)
    try:
        fuzz = diff_fuzz.run_diff(args.orig, args.clone, signatures,
                                  cases=args.cases, seed=args.seed)
    except OSError as exc:
        print(f"error: cannot load library: {exc}", file=sys.stderr)
        return 2

    surface_ok = (not surface["checked"]) or not surface["missing_exports"]
    verdict = "PASS" if (surface_ok and fuzz["all_pass"]) else "FAIL"
    cert = {
        "verdict": verdict,
        "orig": args.orig,
        "clone": args.clone,
        "seed": args.seed,
        "cases_per_function": args.cases,
        "surface": surface,
        "all_pass": fuzz["all_pass"],
        "functions": fuzz["functions"],
    }

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "CERTIFICATE.json").write_text(
        json.dumps(cert, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out_dir / "CERTIFICATE.md").write_text(render_certificate_md(cert), encoding="utf-8")

    print(f"resurrect: verdict={verdict} surface_missing={surface['missing_exports']} "
          f"all_pass={fuzz['all_pass']} -> {out_dir}")
    for name, f in cert["functions"].items():
        print(f"  {name}: {f['verdict']} ({f['passed']}/{f['cases']})")
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
