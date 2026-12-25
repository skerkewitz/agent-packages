#!/usr/bin/env python3
"""Check the architecture decision records, their links and every citation, or list them.

    python3 dev/check_adr.py
    python3 dev/check_adr.py --list

The folder is the status: active records lie in the record folder, replaced ones in its folder
superseded/. There is no table, so that branches which each add a record have no line in common.
This checks that

- every file in both folders is <ID>-<start of the title>.md, and each ID is there once;
- a record starts with "# ADR-<ID>: Title", has the parts **Context.**, **Decision.** and
  **Consequences.**, and has no status of its own;
- a record that replaces others says so in one line, "**Supersedes.** ADR-<ID>, ADR-<ID>", and
  those are older and lie in superseded/;
- every record in superseded/ is named in exactly one such line. Two of them come from branches
  that replaced the same record without knowing of each other;
- Markdown links to a record's file lead to where it lies;
- every ADR-<ID> cited in a text file of the repository exists. A record of another project is
  cited with its name in front ("gosu-flint's ADR-6F0R61EZ") and is skipped;
- no table of records is left in the ADR.md beside the folder, from before the folders.

Prints what is wrong and exits with 1, or prints how many records it checked and exits with 0. A
citation of a replaced record outside the records is a note and no error: it may be history.

Options:
  --list          print all records instead, the replaced ones with what replaced them
  --dir PATH      the folder of the active records (default docs/adr)
  --skip PREFIX   leave files under this path out of the link and citation check; can be repeated

Paths are relative to the root of the git repository the current directory is in. In a git
repository the citation check reads the files git tracks or would track; outside one, every
file below the root except hidden folders. Python 3.9 or later, standard library only. Kept in
step with new_adr.py.
"""

import argparse
import datetime
import os
import posixpath
import re
import subprocess
import sys

ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
EPOCH = datetime.datetime(2020, 1, 1, tzinfo=datetime.timezone.utc)
ID = "[0-9A-HJKMNP-TV-Z]{8}"
FILE_NAME = re.compile(rf"({ID})-([a-z0-9]+(?:-[a-z0-9]+)*)\.md")
HEADING = re.compile(rf"# ADR-({ID}): (.+)")
SUPERSEDES = re.compile(rf"\*\*Supersedes\.\*\* (ADR-{ID}(?:, ADR-{ID})*)")
LINK = re.compile(rf"\]\(([^)\s#:]*?({ID})-[a-z0-9-]+\.md)(?:#[^)\s]*)?\)")
TABLE_ROW = re.compile(rf"^\| ADR-{ID} \|", re.MULTILINE)
CITED = re.compile(r"\bADR-([0-9A-Za-z]{8})\b")
OTHER_PROJECT = re.compile(r"[\w-]+'s\s+$")
PARTS = ("**Context.**", "**Decision.**", "**Consequences.**")
OLD = "superseded"


def made(record_id):
    seconds = 0
    for c in record_id[:6]:
        seconds = seconds * 32 + ALPHABET.index(c)
    return EPOCH + datetime.timedelta(seconds=seconds)


def root():
    try:
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True)
        return top.stdout.strip(), True
    except (OSError, subprocess.CalledProcessError):
        return os.getcwd(), False


def documents(in_git):
    if in_git:
        listed = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                                capture_output=True, check=True).stdout.decode("utf-8")
        files = [f for f in listed.split("\0") if f]
    else:
        files = []
        for top, dirs, names in os.walk("."):
            dirs[:] = sorted(d for d in dirs if not d.startswith("."))
            files += [os.path.relpath(os.path.join(top, n)).replace(os.sep, "/") for n in names]
    return sorted(f for f in files if os.path.isfile(f))


def read_text(path):
    try:
        with open(path, "rb") as f:
            data = f.read()
        if b"\0" in data:
            return None
        return data.decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return None


class Record:
    def __init__(self, record_id, path, old):
        self.id = record_id
        self.path = path
        self.old = old
        self.text = read_text(path) or ""
        heading = HEADING.fullmatch(self.text.split("\n", 1)[0].rstrip())
        self.title = heading.group(2) if heading and heading.group(1) == record_id else None
        self.supersedes = []


def read_records(record_dir):
    """All records by ID, with what is wrong with each by itself."""
    records, problems = {}, []
    for folder, old in ((record_dir, False), (f"{record_dir}/{OLD}", True)):
        for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
            path = f"{folder}/{name}"
            if not old and name == OLD and os.path.isdir(path):
                continue
            m = FILE_NAME.fullmatch(name)
            if not m or len(m.group(2)) > 50:
                problems.append(f"{path}: not <ID>-<start of the title>.md with at most 50 characters after the ID")
            elif m.group(1) in records:
                problems.append(f"{path}: a second file for ADR-{m.group(1)}, beside {records[m.group(1)].path}")
            else:
                records[m.group(1)] = Record(m.group(1), path, old)

    for r in records.values():
        if r.title is None:
            problems.append(f"{r.path}: does not start with \"# ADR-{r.id}: Title\"")
        for part in PARTS:
            if part not in r.text:
                problems.append(f"{r.path}: has no {part}")
        if re.search(r"^\**Status[:.]", r.text, re.MULTILINE):
            problems.append(f"{r.path}: has a status; the folder says it")
        lines = [line.rstrip() for line in r.text.split("\n") if line.startswith("**Supersedes")]
        m = SUPERSEDES.fullmatch(lines[0]) if len(lines) == 1 else None
        if m:
            r.supersedes = [named[4:] for named in m.group(1).split(", ")]
        elif lines:
            problems.append(f"{r.path}: what it replaces is not one line such as \"**Supersedes.** ADR-<ID>, ADR-<ID>\"")
    return records, problems


def replacements(records):
    """For each ID that a record replaces, the IDs of those that say so."""
    by = {}
    for r in sorted(records.values(), key=lambda r: r.id):
        for named in r.supersedes:
            by.setdefault(named, []).append(r.id)
    return by


def place(path, text, match):
    return f"{path}:{text.count(chr(10), 0, match.start()) + 1}"


def check(record_dir, skips, in_git):
    records, problems = read_records(record_dir)
    notes = []

    by = replacements(records)
    for named, new in sorted(by.items()):
        where = records[new[0]].path
        old = records.get(named)
        if old is None:
            problems.append(f"{where}: supersedes ADR-{named}, which does not exist")
            continue
        if any(named >= n for n in new):
            problems.append(f"{where}: supersedes ADR-{named}, which is not older")
        if not old.old:
            problems.append(f"{old.path}: superseded by ADR-{new[0]}, so it belongs into {record_dir}/{OLD}/")
        if len(new) > 1:
            problems.append(f"{old.path}: superseded more than once, by {', '.join('ADR-' + n for n in new)}")
    for r in records.values():
        if r.old and r.id not in by:
            problems.append(f"{r.path}: no record says \"**Supersedes.** ADR-{r.id}\"")

    table = posixpath.join(posixpath.dirname(record_dir), "ADR.md")
    if TABLE_ROW.search(read_text(table) or ""):
        problems.append(f"{table}: has a table of records; the folders took its place")

    for path in documents(in_git):
        if any(path == p or path.startswith(p.rstrip("/") + "/") for p in skips):
            continue
        text = read_text(path)
        if text is None:
            continue
        in_records = path.startswith(record_dir + "/")
        for m in LINK.finditer(text) if path.endswith(".md") else ():
            target = records.get(m.group(2))
            here = posixpath.dirname(path)
            if target and posixpath.normpath(posixpath.join(here, m.group(1))) != target.path:
                problems.append(f"{place(path, text, m)}: links to {m.group(1)}, but the record is at {posixpath.relpath(target.path, here or '.')}")
        for m in CITED.finditer(text):
            if OTHER_PROJECT.search(text[max(0, m.start() - 40):m.start()]):
                continue
            cited = records.get(m.group(1))
            if cited is None:
                problems.append(f"{place(path, text, m)}: cites ADR-{m.group(1)}, which does not exist")
            elif cited.old and not in_records:
                notes.append(f"{place(path, text, m)}: cites ADR-{cited.id}, superseded by {', '.join('ADR-' + n for n in by.get(cited.id, [])) or 'no record'}")

    return problems, notes, records


def show(records):
    by = replacements(records)
    for title, old in (("Active", False), ("Superseded", True)):
        chosen = sorted((r for r in records.values() if r.old == old), key=lambda r: r.id)
        if not chosen:
            continue
        print(f"{title} ({len(chosen)})")
        for r in chosen:
            new = f"  -> {', '.join('ADR-' + n for n in by.get(r.id, [])) or '?'}" if old else ""
            print(f"  ADR-{r.id}  {made(r.id).date()}  {r.title or r.path}{new}")


def main():
    parser = argparse.ArgumentParser(description="Check the architecture decision records, or list them.")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--dir", default="docs/adr")
    parser.add_argument("--skip", action="append", default=[], metavar="PREFIX")
    args = parser.parse_args()

    top, in_git = root()
    os.chdir(top)
    record_dir = posixpath.normpath(args.dir.replace(os.sep, "/"))
    if not os.path.isdir(record_dir):
        print(f"check_adr: {record_dir} does not exist", file=sys.stderr)
        return 1
    if args.list:
        show(read_records(record_dir)[0])
        return 0
    problems, notes, records = check(record_dir, args.skip, in_git)
    for note in notes:
        print(f"note: {note}")
    for problem in problems:
        print(problem)
    if problems:
        sys.stdout.flush()
        print(f"check_adr: {len(problems)} problem(s) in {len(records)} records", file=sys.stderr)
        return 1
    replaced = sum(r.old for r in records.values())
    print(f"check_adr: {len(records)} records, {replaced} of them superseded, all in order")
    return 0


if __name__ == "__main__":
    sys.exit(main())
