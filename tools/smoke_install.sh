#!/usr/bin/env bash
# Install every package into a throwaway project for Claude Code and Copilot and
# check that each skill lands in both places: .claude/skills/ (Claude Code) and
# .agents/skills/ (the shared folder APM deploys to for Copilot).
#
# Usage: tools/smoke_install.sh   (from anywhere; needs apm on the PATH)
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
sandbox="$(mktemp -d)"
trap 'rm -rf "$sandbox"' EXIT

cd "$sandbox"
git init -q
apm install "$root"/packages/*/ --target claude,copilot

fail=0
for skill in "$root"/packages/*/.apm/skills/*/; do
  name="$(basename "$skill")"
  for dir in .claude/skills .agents/skills; do
    if [ ! -f "$dir/$name/SKILL.md" ]; then
      echo "missing: $dir/$name/SKILL.md"
      fail=1
    elif ! diff -rq -x __pycache__ "$skill" "$dir/$name" >/dev/null; then
      echo "differs from source: $dir/$name"
      fail=1
    fi
  done
done

[ "$fail" -eq 0 ] && echo "all skills deployed for claude and copilot"
exit "$fail"
