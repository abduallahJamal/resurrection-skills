#!/usr/bin/env python3
"""Install every skill in skills/ into one or more agent harnesses.

Usage:
  python install.py --target all --scope global
  python install.py --target opencode --scope project --project /path/to/project

Targets: opencode | claude | codex | dsh | all
Scopes:  global (user home) | project (inside --project, default cwd)
Core is standard-library only — no dependency step needed.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SKILLS_ROOT = ROOT / "skills"

TARGETS: dict[str, tuple[str, str]] = {
    "opencode": (".config/opencode/skills", ".opencode/skills"),
    "claude": (".claude/skills", ".claude/skills"),
    "codex": (".agents/skills", ".agents/skills"),
    "dsh": (".dsh/skills", ".dsh/skills"),
}


def canonical_skills() -> list[Path]:
    return sorted(p for p in SKILLS_ROOT.iterdir() if p.is_dir() and (p / "SKILL.md").is_file())


def install_one(target: str, scope: str, project: Path, skill_dir: Path) -> Path:
    global_rel, project_rel = TARGETS[target]
    base = (Path.home() / global_rel) if scope == "global" else (project / project_rel)
    dest = base / skill_dir.name
    base.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(skill_dir, dest, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    print(f"[ok] {target}: {dest}")
    return dest


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Install resurrection-skills skills.")
    parser.add_argument("--target", choices=[*TARGETS, "all"], default="all")
    parser.add_argument("--scope", choices=("global", "project"), default="global")
    parser.add_argument("--project", default=".", help="Project root (project scope)")
    parser.add_argument("--install-deps", action="store_true",
                        help="Accepted for parity with sibling suites (no pip deps)")
    parser.add_argument("--all", action="store_true", help="Alias for --target all")
    args = parser.parse_args(argv)

    skills = canonical_skills()
    if not skills:
        print(f"error: no skills found under {SKILLS_ROOT}", file=sys.stderr)
        return 2

    targets = list(TARGETS) if (args.target == "all" or args.all) else [args.target]
    project = Path(args.project).expanduser().resolve()
    for target in targets:
        for skill_dir in skills:
            install_one(target, args.scope, project, skill_dir)
    print("done. Restart your harness (or start a new session) so it rescans skills.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
