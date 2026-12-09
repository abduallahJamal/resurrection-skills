#!/usr/bin/env python3
"""lift_with_ghidra: decompile chosen exports of a PE library via Ghidra headless.

Locates Ghidra's analyzeHeadless ($GHIDRA_HOME, PATH, or common install
locations), imports the library, and runs the bundled ExportFunctions.java
script to dump decompiled C for the requested functions (default: all named
exports from pe_exports) into one C file — the starting point an agent then
cleans into a compilable candidate library.

Exit codes: 0 = lifted, 2 = bad input, 3 = Ghidra not found (SKIP, with guidance).
"""

from __future__ import annotations

import argparse
import glob
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pe_exports  # noqa: E402

SCRIPT_DIR = Path(__file__).resolve().parent
JAVA_SCRIPT = SCRIPT_DIR / "ghidra" / "ExportFunctions.java"


def find_analyze_headless(override: str | None) -> Path | None:
    candidates: list[Path] = []
    if override:
        candidates.append(Path(override))
    env_home = os.environ.get("GHIDRA_HOME")
    if env_home:
        candidates.append(Path(env_home))
    which = shutil.which("analyzeHeadless") or shutil.which("analyzeHeadless.bat")
    if which:
        candidates.append(Path(which))
    for pattern in (
        "/opt/ghidra*/support/analyzeHeadless*",
        "/usr/local/ghidra*/support/analyzeHeadless*",
        str(Path.home() / "ghidra*/support/analyzeHeadless*"),
        str(Path.home() / "Downloads" / "ghidra*/support/analyzeHeadless*"),
        "C:/ghidra*/support/analyzeHeadless*",
        "C:/Program Files/ghidra*/support/analyzeHeadless*",
    ):
        candidates.extend(Path(p) for p in glob.glob(pattern))
    on_win = sys.platform.startswith("win")
    for home in candidates:
        headless = home if home.is_file() else home / "support" / (
            "analyzeHeadless.bat" if on_win else "analyzeHeadless")
        if headless.is_file():
            if on_win and headless.suffix.lower() not in (".bat", ".exe"):
                # Extensionless launcher is the POSIX script; Windows needs the .bat sibling
                bat = headless.with_suffix(".bat")
                if bat.is_file():
                    return bat
                continue
            return headless
    return None


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Decompile library exports via Ghidra headless (optional step).")
    parser.add_argument("--dll", required=True, help="Library to lift (.dll)")
    parser.add_argument("--out", required=True, help="Output C file with decompiled functions")
    parser.add_argument("--functions", default=None,
                        help="Comma-separated export names (default: all named exports)")
    parser.add_argument("--ghidra-home", default=None, help="Path to Ghidra home or analyzeHeadless")
    parser.add_argument("--project-dir", default=None, help="Scratch Ghidra project dir (default: temp)")
    args = parser.parse_args(argv)

    dll = Path(args.dll)
    if not dll.is_file():
        print(f"error: library not found: {dll}", file=sys.stderr)
        return 2
    if not JAVA_SCRIPT.is_file():
        print(f"error: bundled Ghidra script missing: {JAVA_SCRIPT}", file=sys.stderr)
        return 2

    try:
        info = pe_exports.parse_pe(dll.read_bytes())
        names = [e["name"] for e in info["exports"] if e["name"]]
    except Exception:
        names = []
    if args.functions:
        names = [n.strip() for n in args.functions.split(",") if n.strip()]
    if not names:
        print("error: no named exports found (pass --functions explicitly)", file=sys.stderr)
        return 2

    headless = find_analyze_headless(args.ghidra_home)
    if headless is None:
        print("SKIP: Ghidra not found. Install Ghidra (https://ghidra-sre.org) and either "
              "put analyzeHeadless on PATH or set GHIDRA_HOME, then re-run. "
              "The proof pipeline (resurrect.py) does NOT need Ghidra.", file=sys.stderr)
        return 3

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    project_dir = Path(args.project_dir) if args.project_dir else Path(tempfile.mkdtemp(prefix="ghidra-lift-"))
    project_dir.mkdir(parents=True, exist_ok=True)

    cmd = [str(headless), str(project_dir), "ResurrectLift", "-import", str(dll),
           "-scriptPath", str(JAVA_SCRIPT.parent),
           "-postScript", JAVA_SCRIPT.name, str(out_path), *names]
    print("running:", " ".join(cmd))
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True)
    except OSError as exc:
        print(f"error: cannot launch Ghidra headless ({exc}). "
              "On Windows point --ghidra-home at the folder containing analyzeHeadless.bat.",
              file=sys.stderr)
        return 2
    if proc.returncode != 0 or not out_path.is_file():
        print(proc.stdout[-2000:])
        print(proc.stderr[-2000:], file=sys.stderr)
        print("error: Ghidra lift failed (see output above)", file=sys.stderr)
        return 2
    print(f"lifted functions -> {out_path} (requested: {', '.join(names)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
