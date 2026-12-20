#!/usr/bin/env bash
# Mechanical part of the leak check before anything is sent to GitHub.
#
#   leak_check.sh <worktree> <base> [text file ...]
#
# Searches the lines the branch adds against origin/<base>, the messages of its new
# commits, and each text file (a description or comment about to be posted) for local
# paths, tokens, keys and passwords. Prints every hit and exits with 1, or exits with 0.
# A hit can be harmless (a path already in the repository); look at each one. Names,
# private plans and the project's "never public" list need reading, not this script.
set -u

if [ $# -lt 2 ]; then
  echo "usage: $0 <worktree> <base> [text file ...]" >&2
  exit 2
fi
wt="$1" base="$2"
shift 2

LEAK='/home/|/Users/|/mnt/[a-z]/|[A-Za-z]:\\|/tmp/claude|github_pat_|gh[opsu]_[A-Za-z0-9]{20}|PRIVATE KEY|AKIA[0-9A-Z]{16}|password *[:=]'
hits=0

out="$(git -C "$wt" diff "origin/$base..." | grep '^+' | grep -nE "$LEAK")" && { echo "== added lines"; echo "$out"; hits=1; }
out="$(git -C "$wt" log --format=%B "origin/$base.." | grep -nE "$LEAK")" && { echo "== commit messages"; echo "$out"; hits=1; }
for f in "$@"; do
  out="$(grep -nE "$LEAK" "$f")" && { echo "== $f"; echo "$out"; hits=1; }
done

[ "$hits" -eq 0 ] && echo "no hits"
exit "$hits"
