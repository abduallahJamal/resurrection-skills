#!/usr/bin/env python3
"""Deterministic validation suite for resurrection-skills (CI gate).

Checks:
  1. README link guard (no absolute repo raw/blob links — double-prefix bug).
  2. Per-skill frontmatter: no BOM, parses, name matches folder, description sane.
  3. Mirror parity: harness copies SHA-256 identical to canonical trees.
  4. PE parser e2e: committed fixture DLL exports/imports parsed correctly.
  5. Resurrection proof e2e:
       Windows: committed .dll fixtures. Linux/other: build .so from the same
       C sources with cc/gcc/clang. Identical clone must PASS (exit 0);
       broken clone must FAIL (exit 1) with calc_clamp + calc_tax counterexamples.
  6. Ghidra lift graceful-skip: exit 0 (found) or 3 (not found, with guidance).

Exit 0 only if every check passes. Stdlib core; cc needed off-Windows.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS_ROOT = ROOT / "skills"
SKILL_DIR = SKILLS_ROOT / "lib-resurrect"
FIXTURES = ROOT / "examples" / "fixtures"
MIRROR_ROOTS = [
    ROOT / ".opencode" / "skills",
    ROOT / ".claude" / "skills",
    ROOT / ".agents" / "skills",
    ROOT / ".dsh" / "skills",
]
EXPECTED_EXPORTS = {"calc_add", "calc_clamp", "calc_tax", "calc_strlen", "calc_hypot2", "calc_mix"}

FAILURES: list[str] = []


def check(label: str, ok: bool, detail: str = "") -> None:
    print(f"[{'PASS' if ok else 'FAIL'}] {label}" + (f" -- {detail}" if detail and not ok else ""))
    if not ok:
        FAILURES.append(label)


def tree_hashes(base: Path) -> dict[str, str]:
    return {
        str(p.relative_to(base)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(base.rglob("*"))
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
    }


def canonical_skills():
    return sorted(p for p in SKILLS_ROOT.iterdir() if p.is_dir() and (p / "SKILL.md").is_file())


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def parse_frontmatter(text: str) -> dict[str, str]:
    if not text.startswith("---\n"):
        raise ValueError("SKILL.md does not start with a --- fence")
    block = text.split("---\n", 2)[1]
    fields: dict[str, str] = {}
    for line in block.splitlines():
        if ":" in line and not line.startswith((" ", "\t")):
            key, _, value = line.partition(":")
            fields[key.strip()] = value.strip().strip('"').strip("'")
    return fields


def check_readme_links() -> None:
    for name in ("README.md", "README.ar.md"):
        path = ROOT / name
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        bad = re.findall(r"\]\(/(?:[\w.-]+/){2}(?:raw|blob)/", text)
        check(f"{name}: no absolute repo raw/blob links (double-prefix guard)", not bad,
              f"found={bad[:3]}")
        check(f"{name}: banner uses relative path", "(assets/banner.svg)" in text)


def check_frontmatter(skill_dir: Path) -> None:
    raw = (skill_dir / "SKILL.md").read_bytes()
    check(f"{skill_dir.name}: frontmatter no BOM", not raw.startswith(b"\xef\xbb\xbf"))
    text = raw.decode("utf-8")
    try:
        fm = parse_frontmatter(text)
    except ValueError as exc:
        check(f"{skill_dir.name}: frontmatter parses", False, str(exc))
        return
    check(f"{skill_dir.name}: name matches folder", fm.get("name") == skill_dir.name,
          f"name={fm.get('name')!r}")
    desc = fm.get("description", "")
    check(f"{skill_dir.name}: description 120-1024 chars, one line",
          120 <= len(desc) <= 1024 and "\n" not in desc, f"len={len(desc)}")
    for rel in sorted(set(re.findall(r"\]\(([^)]+)\)", text))):
        if rel.startswith(("http", "#", "/")):
            continue
        check(f"{skill_dir.name}: reference exists {rel}", (skill_dir / rel).is_file())


def prepare_libraries(tmp: Path) -> tuple[Path, Path, Path] | None:
    if sys.platform.startswith("win"):
        orig = FIXTURES / "libcalc_orig.dll"
        clone = FIXTURES / "libcalc_clone.dll"
        broken = FIXTURES / "libcalc_broken.dll"
        if all(p.is_file() for p in (orig, clone, broken)):
            return orig, clone, broken
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if not cc:
        return None
    ext = ".dll" if sys.platform.startswith("win") else ".so"
    built = []
    for stem, src_name in (("orig", "calc.c"), ("clone", "clone.c"), ("broken", "broken.c")):
        out = tmp / f"libcalc_{stem}{ext}"
        proc = subprocess.run(
            [cc, "-O2", "-fPIC", "-shared", "-o", str(out), str(FIXTURES / src_name)],
            capture_output=True, text=True,
        )
        if proc.returncode != 0:
            print(proc.stderr[-500:])
            return None
        built.append(out)
    return built[0], built[1], built[2]


def check_resurrection(tmp: Path) -> None:
    libs = prepare_libraries(tmp)
    check("resurrect e2e: fixture libraries available (committed .dll on Windows, cc-built otherwise)",
          libs is not None)
    if libs is None:
        return
    orig, clone, broken = libs
    script = SKILL_DIR / "scripts" / "resurrect.py"
    sig = FIXTURES / "signatures.json"

    out_pass = tmp / "pass"
    proc = subprocess.run(
        [sys.executable, str(script), "--orig", str(orig), "--clone", str(clone),
         "--signatures", str(sig), "--cases", "500", "--seed", "42", "--out-dir", str(out_pass)],
        capture_output=True, text=True,
    )
    check("resurrect e2e: identical clone exit 0", proc.returncode == 0,
          f"exit={proc.returncode} {proc.stdout[-200:]} {proc.stderr[-200:]}")
    if proc.returncode == 0:
        cert = json.loads((out_pass / "CERTIFICATE.json").read_text(encoding="utf-8"))
        check("resurrect e2e: identical clone verdict PASS", cert["verdict"] == "PASS")
        check("resurrect e2e: all functions PASS",
              all(f["verdict"] == "PASS" for f in cert["functions"].values()))

    out_fail = tmp / "fail"
    proc = subprocess.run(
        [sys.executable, str(script), "--orig", str(orig), "--clone", str(broken),
         "--signatures", str(sig), "--cases", "500", "--seed", "42", "--out-dir", str(out_fail)],
        capture_output=True, text=True,
    )
    check("resurrect e2e: broken clone exit 1", proc.returncode == 1,
          f"exit={proc.returncode}")
    if proc.returncode == 1:
        cert = json.loads((out_fail / "CERTIFICATE.json").read_text(encoding="utf-8"))
        fn = cert["functions"]
        check("resurrect e2e: broken verdict FAIL", cert["verdict"] == "FAIL")
        check("resurrect e2e: calc_clamp FAIL with counterexamples",
              fn["calc_clamp"]["verdict"] == "FAIL" and len(fn["calc_clamp"]["counterexamples"]) >= 1)
        check("resurrect e2e: calc_tax FAIL with counterexamples",
              fn["calc_tax"]["verdict"] == "FAIL" and len(fn["calc_tax"]["counterexamples"]) >= 1)
        check("resurrect e2e: calc_add still PASS", fn["calc_add"]["verdict"] == "PASS")


def check_clean_room(tmp: Path) -> None:
    import py_compile

    skill = SKILLS_ROOT / "clean-room-clone"
    mod = load_module("explore_ui", skill / "scripts" / "explore_ui.py")
    controls = [{"class": "Button", "text": "حفظ", "id": 1},
                {"class": "Edit", "text": "", "id": 2}]
    fp1 = mod.fingerprint_controls(controls)
    fp2 = mod.fingerprint_controls(list(reversed(controls)))
    check("clean-room unit: fingerprint stable under ordering", fp1 == fp2)
    changed = [{"class": "Button", "text": "حذف", "id": 1},
               {"class": "Edit", "text": "", "id": 2}]
    check("clean-room unit: fingerprint changes with content",
          mod.fingerprint_controls(changed) != fp1)
    check("clean-room unit: destructive detection (حذف/Delete vs حفظ)",
          mod.is_destructive_text("حذف صنف") and mod.is_destructive_text("Delete")
          and not mod.is_destructive_text("حفظ"))

    exploration = ROOT / "examples" / "sample-exploration.json"
    check("clean-room e2e: sample exploration present", exploration.is_file())
    if not exploration.is_file():
        return
    skeleton_out = tmp / "clone_app.py"
    spec_out = tmp / "SPEC.md"
    proc = run([sys.executable, str(skill / "scripts" / "generate_skeleton.py"),
                "--exploration", str(exploration),
                "--out", str(skeleton_out), "--spec-out", str(spec_out)])
    check("clean-room e2e: skeleton generation exit 0", proc.returncode == 0,
          proc.stderr.strip()[:300])
    if proc.returncode != 0:
        return
    try:
        py_compile.compile(str(skeleton_out), doraise=True)
        compiled = True
    except py_compile.PyCompileError:
        compiled = False
    check("clean-room e2e: generated skeleton compiles", compiled)
    src = skeleton_out.read_text(encoding="utf-8")
    check("clean-room e2e: screens present in skeleton",
          "screen-login" in src and "screen-add-item" in src and "screen-reports" in src)
    check("clean-room e2e: transitions wired (show targets)",
          "self.show(" in src and "screen-main" in src)
    check("clean-room e2e: destructive button is a stub, not wired",
          "_stub('حذف صنف')" in src or '_stub("حذف صنف")' in src)
    spec = spec_out.read_text(encoding="utf-8")
    check("clean-room e2e: SPEC lists screens + skipped destructive",
          "تسجيل الدخول" in spec and "حذف صنف" in spec)

    live_out = tmp / "live-exploration.json"
    if sys.platform.startswith("win"):
        proc = run([sys.executable, str(skill / "scripts" / "explore_ui.py"),
                    "--exe", "notepad.exe", "--wait", "5", "--out", str(live_out)])
        check("clean-room live e2e (win32): notepad exploration exit 0", proc.returncode == 0,
              f"exit={proc.returncode} {proc.stderr.strip()[:200]}")
        if proc.returncode == 0 and live_out.is_file():
            live = json.loads(live_out.read_text(encoding="utf-8"))
            check("clean-room live e2e (win32): >=1 screen recorded (fallback pid resolution)",
                  len(live.get("screens", [])) >= 1, str(live.get("app")))
    else:
        proc = run([sys.executable, str(skill / "scripts" / "explore_ui.py"),
                    "--exe", "notepad.exe", "--out", str(live_out)])
        check("clean-room live e2e (non-win32): graceful SKIP exit 3", proc.returncode == 3,
              f"exit={proc.returncode}")


def main() -> int:
    check_readme_links()
    skills = canonical_skills()
    check("at least one canonical skill present", len(skills) >= 1,
          f"found={[s.name for s in skills]}")

    for skill_dir in skills:
        check_frontmatter(skill_dir)
        source = tree_hashes(skill_dir)
        for mirror_root in MIRROR_ROOTS:
            mirror = mirror_root / skill_dir.name
            check(f"mirror parity: {mirror.relative_to(ROOT)}",
                  mirror.is_dir() and tree_hashes(mirror) == source)

    if SKILL_DIR.is_dir():
        pe = load_module("pe_exports", SKILL_DIR / "scripts" / "pe_exports.py")
        info = pe.parse_pe((FIXTURES / "libcalc_orig.dll").read_bytes())
        names = {e["name"] for e in info["exports"] if e["name"]}
        check("pe parser e2e: arch x64", info["machine"] == "x64", str(info["machine"]))
        check("pe parser e2e: export surface exact", names == EXPECTED_EXPORTS, str(sorted(names)))
        check("pe parser e2e: imports include KERNEL32",
              any(i["dll"].upper() == "KERNEL32.DLL" for i in info["imports"]))

        with tempfile.TemporaryDirectory() as tmp_name:
            tmp = Path(tmp_name)
            check_resurrection(tmp)
            if (SKILLS_ROOT / "clean-room-clone").is_dir():
                (tmp / "cleanroom").mkdir(parents=True, exist_ok=True)
                check_clean_room(tmp / "cleanroom")
            proc = subprocess.run(
                [sys.executable, str(SKILL_DIR / "scripts" / "lift_with_ghidra.py"),
                 "--dll", str(FIXTURES / "libcalc_orig.dll"), "--out", str(tmp / "lifted.c")],
                capture_output=True, text=True,
            )
            check("lift e2e: graceful skip (3) or lift success (0), never crash",
                  proc.returncode in (0, 3), f"exit={proc.returncode}")
            if proc.returncode == 3:
                check("lift e2e: skip message names Ghidra",
                      "Ghidra not found" in (proc.stderr + proc.stdout))

    print()
    if FAILURES:
        print(f"VALIDATION FAILED: {len(FAILURES)} check(s): {FAILURES}")
        return 1
    print("ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
