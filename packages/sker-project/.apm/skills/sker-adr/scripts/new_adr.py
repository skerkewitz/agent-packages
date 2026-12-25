#!/usr/bin/env python3
"""Make a new architecture decision record: its ID and its file.

    python3 dev/new_adr.py "The decision, as a sentence"
    python3 dev/new_adr.py --supersedes ADR-<ID> "The decision that replaces it"

The ID is 8 characters of Crockford's Base32 (0-9 and A-Z without I, L, O and U): 6 for the
seconds since 2020-01-01 00:00:00 UTC, then 2 for the first 10 bits of the SHA-256 of the
title, so that two records made in the same second still differ. IDs sort by time and last
until 2054. Cite a record as ADR-<ID>.

The file is <dir>/<ID>-<start of the title>.md with the parts of a record to fill in. The folder
is the status: active records lie in <dir>, replaced ones in <dir>/superseded. With --supersedes
the new record names the ones it replaces, and their files move there. Paths are relative to the
root of the git repository the current directory is in (the current directory outside git).

Options:
  --supersedes ID  a record this one replaces as a whole; can be repeated
  --dir PATH       the folder of the active records (default docs/adr)
  --at TIME        make the ID for this moment instead of now, such as 2026-11-17T12:00:01Z, for
                   a decision taken before records were kept; a time without a zone is UTC

Python 3.9 or later, standard library only. Kept in step with check_adr.py.
"""

import argparse
import datetime
import hashlib
import os
import re
import subprocess
import sys
import unicodedata

ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
EPOCH = datetime.datetime(2020, 1, 1, tzinfo=datetime.timezone.utc)
SLUG_LENGTH = 50
TRANSLITERATE = {"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss", "æ": "ae", "ø": "oe", "å": "aa"}


def encode(value, width):
    out = ""
    for _ in range(width):
        out = ALPHABET[value % 32] + out
        value //= 32
    return out


def make_id(when, title):
    seconds = int((when - EPOCH).total_seconds())
    if not 0 <= seconds < 32 ** 6:
        raise SystemExit("new_adr: the time must lie between 2020-01-01 and 2054-01-09 UTC")
    digest = hashlib.sha256(title.encode("utf-8")).digest()
    bits = (digest[0] << 8 | digest[1]) >> 6
    return encode(seconds, 6) + encode(bits, 2)


def slug(title):
    text = "".join(TRANSLITERATE.get(c, c) for c in title.lower())
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    out = ""
    for word in re.split(r"[^a-z0-9]+", text):
        if not word:
            continue
        longer = f"{out}-{word}" if out else word
        if len(longer) > SLUG_LENGTH:
            break
        out = longer
    return out


def root():
    try:
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True)
        return top.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return os.getcwd()


def parse_time(text):
    when = datetime.datetime.fromisoformat(text.replace("Z", "+00:00"))
    if when.tzinfo is None:
        when = when.replace(tzinfo=datetime.timezone.utc)
    return when.astimezone(datetime.timezone.utc)


def record_file(folder, record_id):
    """The path of a record in the folder, or None."""
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if name.startswith(record_id + "-") and name.endswith(".md"):
            return os.path.join(folder, name)
    return None


def main():
    parser = argparse.ArgumentParser(description="Make a new architecture decision record.")
    parser.add_argument("title", help="the decision, as a sentence")
    parser.add_argument("--supersedes", action="append", default=[], metavar="ID", help="a record this one replaces")
    parser.add_argument("--dir", default="docs/adr")
    parser.add_argument("--at", type=parse_time, help="UTC time of the decision, default now")
    args = parser.parse_args()

    title = " ".join(args.title.split())
    if not title:
        raise SystemExit("new_adr: the title is empty")
    when = args.at or datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
    new_id = make_id(when, title)
    name = slug(title)
    if not name:
        raise SystemExit("new_adr: no file name can be made from the title")

    os.chdir(root())
    if not os.path.isdir(args.dir):
        raise SystemExit(f"new_adr: {args.dir} does not exist; set up the records first")
    superseded = os.path.join(args.dir, "superseded")
    if record_file(args.dir, new_id) or record_file(superseded, new_id):
        raise SystemExit(f"new_adr: a record ADR-{new_id} exists already; try again in a second")

    # Everything is checked before anything is written or moved.
    replaced = {}
    for named in args.supersedes:
        old_id = named[4:] if named.startswith("ADR-") else named
        old = record_file(args.dir, old_id)
        if old is None:
            why = "is superseded already" if record_file(superseded, old_id) else f"is not in {args.dir}"
            raise SystemExit(f"new_adr: ADR-{old_id} {why}")
        if old_id > new_id:
            raise SystemExit(f"new_adr: ADR-{old_id} is newer than the record that would replace it")
        replaced[old_id] = old

    path = os.path.join(args.dir, f"{new_id}-{name}.md")
    line = f"**Supersedes.** {', '.join('ADR-' + old_id for old_id in replaced)}\n\n" if replaced else ""
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(f"# ADR-{new_id}: {title}\n\n{line}**Context.**\n\n**Decision.**\n\n**Alternatives.**\n\n**Consequences.**\n")
    print(f"ADR-{new_id}  {path.replace(os.sep, '/')}")
    for old_id, old in replaced.items():
        os.makedirs(superseded, exist_ok=True)
        moved = os.path.join(superseded, os.path.basename(old))
        os.replace(old, moved)
        print(f"ADR-{old_id}  moved to {moved.replace(os.sep, '/')}")


if __name__ == "__main__":
    sys.exit(main())
