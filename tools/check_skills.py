#!/usr/bin/env python3
"""Check the skills of every package against the Agent Skills format.

Claude Code reads SKILL.md frontmatter leniently; GitHub Copilot and other
clients use a strict YAML parser. This check holds every skill to the strict
reading, so a skill that loads in one client also loads in the others:

- packages/<name>/apm.yml has `name` equal to the folder name and a `version`;
- each SKILL.md starts with YAML frontmatter that a strict parser accepts;
- `name` matches the skill's folder, is lower case with `-`, at most 64 characters;
- `description` is a string of 1 to 1024 characters;
- every `references/...`, `scripts/...` or `templates/...` path the skill names exists
  in the skill's folder.

Usage: python3 tools/check_skills.py   (from the repository root; needs PyYAML)
Exits with 1 and lists each problem.
"""

import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
LOCAL_PATH = re.compile(r"(?<![\w/.-])((?:references|scripts|templates)/[\w./-]*\w)")


def frontmatter(text):
    """Return the frontmatter block of a SKILL.md, or None if there is none."""
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---\n", 4)
    return None if end < 0 else text[4:end]


def check_skill(skill_md, problems):
    rel = skill_md.relative_to(ROOT)
    text = skill_md.read_text(encoding="utf-8")
    block = frontmatter(text)
    if block is None:
        problems.append(f"{rel}: no frontmatter between --- lines")
        return
    try:
        meta = yaml.safe_load(block)
    except yaml.YAMLError as e:
        problems.append(f"{rel}: frontmatter is not valid YAML: {str(e).splitlines()[0]}")
        return
    if not isinstance(meta, dict):
        problems.append(f"{rel}: frontmatter is not a mapping")
        return

    folder = skill_md.parent.name
    name = meta.get("name")
    if name != folder:
        problems.append(f"{rel}: name {name!r} differs from folder {folder!r}")
    elif not NAME.match(name) or len(name) > 64:
        problems.append(f"{rel}: name {name!r} must be lower case words joined by -, max 64")

    desc = meta.get("description")
    if not isinstance(desc, str) or not desc.strip():
        problems.append(f"{rel}: description missing or not a string")
    elif len(desc) > 1024:
        problems.append(f"{rel}: description has {len(desc)} characters, max 1024")

    for path in sorted(set(LOCAL_PATH.findall(text))):
        if not (skill_md.parent / path).exists():
            problems.append(f"{rel}: names {path}, which is not in the skill's folder")


def check_package(pkg, problems):
    manifest = pkg / "apm.yml"
    if not manifest.is_file():
        problems.append(f"{pkg.relative_to(ROOT)}: no apm.yml")
        return
    meta = yaml.safe_load(manifest.read_text(encoding="utf-8")) or {}
    if meta.get("name") != pkg.name:
        problems.append(f"{manifest.relative_to(ROOT)}: name {meta.get('name')!r} differs from folder")
    if not meta.get("version"):
        problems.append(f"{manifest.relative_to(ROOT)}: no version")
    skills = sorted((pkg / ".apm" / "skills").glob("*/SKILL.md"))
    for skill_md in skills:
        check_skill(skill_md, problems)
    return len(skills)


def main():
    problems = []
    count = 0
    for pkg in sorted(p for p in (ROOT / "packages").iterdir() if p.is_dir()):
        count += check_package(pkg, problems) or 0
    for p in problems:
        print(p)
    print(f"{count} skills checked, {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
