---
name: sker-adr
description: >-
  Architecture decision records with IDs made from the time and a hash of the title
  (ADR-<8 characters>), so records from parallel branches never collide: one file per record,
  the active ones in docs/adr/ and the replaced ones in docs/adr/superseded/, made by new_adr.py
  and checked by check_adr.py. Use it when a project has such records and a decision is to be
  recorded, replaced or cited (in chat, pull requests and docs as well), when the user asks to
  set up decision records, to move numbered ADRs to these IDs or to drop the status table of
  before, or invokes /sker-adr.
---

# Decision records with time-and-title IDs

Numbered records collide when several branches or sessions each take the next number. Here a
record's ID needs nobody else: 8 characters of Crockford's Base32, 6 for the second it was made
and 2 for a hash of its title. IDs sort by time; the title is hashed once, so retitling keeps
the ID. IDs of one day share their first 4 or 5 characters: copy an ID, never type it.

A record is cited as `ADR-<ID>`. Its file is `<ID>-<start of the title>.md`, starting with
`# ADR-<ID>: Title`. The folder is its status:

| Folder | Holds |
|---|---|
| `docs/adr/` | the active records: this is how it is |
| `docs/adr/superseded/` | the replaced ones |

There is no table of records, because every branch with a new record would edit it.
`python3 dev/check_adr.py --list` prints all of them with full titles and dates, and for the
replaced ones what replaced them. `docs/ADR.md` only explains the scheme.

The project has its own copies of the scripts, usually `dev/new_adr.py` and `dev/check_adr.py`;
use those. Where the project's CLAUDE.md or AGENTS.md names other paths or tools, it wins. The
originals are in this skill's `scripts/` folder (Python 3.9+, standard library only).

Setting the scheme up in a project, only when the user asks: read `references/setup.md`.
Moving numbered records to IDs, or a project whose `docs/ADR.md` still has a table with a status
column to the folders, only with the user's go-ahead: read `references/migrate.md`. Until then a
project with the table keeps its own scripts and the rules in its `docs/ADR.md`.

## When a decision gets a record

A record answers a later reader's question: why is it like this? Write one for a decision with
consequences beyond the change at hand: architecture, a tool or library, a workflow rule, a
trade-off that costs something. Not for a bug fix or what the code explains by itself.

Only decisions get records; an open question stays in the roadmap, an issue or its document
until it is decided. A decision of this weight is the user's (hand it back with
`sker-explain-and-solve-problem` where installed). Once taken, write the record in the same
change and say so in the pull request. Record the reasons the user gave; don't invent better
ones. One record holds one decision; rules that belong together may share it.

## Writing a record

1. From the project's root: `python3 dev/new_adr.py "The decision, as a sentence"`. It prints
   the ID and the file. The title states the decision ("Every change goes through a pull request
   into develop"), not the topic ("Branching"). If it replaces a record, see the next section.
2. Fill in the parts the script wrote:
   - **Context.** The situation and what forced a decision; facts and numbers where there are.
   - **Decision.** What was decided, concretely enough to check against. A list is fine.
   - **Alternatives.** What was weighed and why it lost. Delete the heading if nothing was.
   - **Consequences.** What follows, costs included: code, docs, workflow, what gets harder.
3. Cite related records by ID.
4. Run `python3 dev/check_adr.py`, then commit the record with the change it is about.

## Replacing a record

A merged record is never edited and never amended. It is active as a whole or replaced as a
whole, so nobody has to put together from several records what holds today. Ask what the new
decision does to the older record:

| The new decision | What to do |
|---|---|
| makes something the older one decided wrong, however small | Replace it. The new record states the whole decision as it is now, with the parts that stay |
| only adds to it or builds on it | An ordinary new record that cites the older one, which stays active |

To replace: `python3 dev/new_adr.py --supersedes ADR-<old> "The decision, as a sentence"`. The
new record gets the line `**Supersedes.** ADR-<old>` below its heading, and the old file moves to
`superseded/`. Repeat the option when one record replaces several. Then:

- Carry over what still holds, with its reasons, so that nobody needs the old record to follow
  the new one. Context says what changed since.
- Run `check_adr.py`. Correct the links it reports, also those inside the moved file; that is the
  only edit a merged record gets. Its notes list where the old record is still cited: let code,
  docs and rules cite the new one, and leave history (changelogs, archives) alone.

A record is replaced by exactly one other. To split a decision, let one new record replace it and
write the rest as ordinary new records. If two branches replaced the same record, the check
fails after the second merge: make one record of the two decisions, or let the later replace the
earlier.

If replacing means repeating a lot of text for a small change, the old record held more than one
decision: split it as above.

## Citing

In text for people (chat replies, pull request descriptions and comments, release notes, docs),
the first mention of a record says what it decides, then the ID in brackets:

- a short title, quoted as it is: as "Records get an ID made from the time and the title"
  (ADR-<ID>) says, both branches keep theirs;
- a long title, in a few words of your own without quotes: the move of the workflow into the
  shared package (ADR-<ID>) changed where the steps live.

Later mentions use the ID alone. In Markdown, link the ID to the record's file,
`([ADR-<ID>](docs/adr/<file>))`, relative to the document.

In dense places the ID stands alone: code comments, commit subjects, tables, rule lists such as
CLAUDE.md. A record of another project gets that project's name in front
("otherproject's ADR-6FCBBNSH"); the check skips those.

## Checking

`python3 dev/check_adr.py` checks file names, headings, parts, that the folders and the
`**Supersedes.**` lines agree, that no record is replaced twice, links to record files, and that
every `ADR-<ID>` cited in the repository exists. It exits with 1 and lists each problem.
Citations of replaced records are notes and do not fail it. `--dir` sets another folder;
`--skip <path>` leaves vendored, generated or archived files out of the link and citation check.
