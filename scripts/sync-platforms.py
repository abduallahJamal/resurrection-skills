#!/usr/bin/env python3
"""Mirror every canonical skill into the 4 harness trees and verify SHA-256 parity.

Canonical source: skills/<skill-name>/
Mirrors:          .opencode/skills/  .claude/skills/  .agents/skills/  .dsh/skills/

Run after every edit to a canonical skill. Exits non-zero on any mismatch.
"""

from __future__ import annotations

import hashlib
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS_ROOT = ROOT / "skills"
MIRROR_ROOTS = [
    ROOT / ".opencode" / "skills",
    ROOT / ".claude" / "skills",
    ROOT / ".agents" / "skills",
    ROOT / ".dsh" / "skills",
]


def tree_hashes(base: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for path in sorted(base.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
            out[str(path.relative_to(base))] = hashlib.sha256(path.read_bytes()).hexdigest()
    return out


def canonical_skills() -> list[Path]:
    return sorted(p for p in SKILLS_ROOT.iterdir() if p.is_dir() and (p / "SKILL.md").is_file())


def main() -> int:
    skills = canonical_skills()
    if not skills:
        print(f"error: no skills under {SKILLS_ROOT}", file=sys.stderr)
        return 2

    failures = 0
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc")
    for skill_dir in skills:
        source = tree_hashes(skill_dir)
        for mirror_root in MIRROR_ROOTS:
            dest = mirror_root / skill_dir.name
            if dest.exists():
                shutil.rmtree(dest)
            shutil.copytree(skill_dir, dest, ignore=ignore)
            if tree_hashes(dest) == source:
                print(f"[ok] {dest.relative_to(ROOT)} ({len(source)} files, SHA-256 parity)")
            else:
                failures += 1
                print(f"[FAIL] {dest} differs from canonical source", file=sys.stderr)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
