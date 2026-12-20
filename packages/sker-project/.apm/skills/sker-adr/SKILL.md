---
name: sker-adr
description: >-
  Architecture decision records with IDs made from the time and a hash of the title
  (ADR-<8 characters>), so records from parallel branches never collide: a status table in
  docs/ADR.md, one file per record in docs/adr/, made by new_adr.py and checked by check_adr.py.
  Use it when a project has such a docs/ADR.md and a decision is to be recorded, superseded,
  amended or cited (in chat, pull requests and docs as well), when the user asks to set up
  decision records or to move numbered ADRs to these IDs, or invokes /sker-adr.
---

# Decision records with time-and-title IDs

Numbered records collide when several branches or sessions each take the next number. Here a
record's ID needs nobody else: 8 characters of Crockford's Base32, 6 for the second it was made
and 2 for a hash of its title. IDs sort by time; the title is hashed once, so retitling keeps
the ID. IDs of one day share their first 4 or 5 characters: copy an ID, never type it.

A record is cited as `ADR-<ID>`. Its file is `docs/adr/<ID>-<start of the title>.md`, starting
with `# ADR-<ID>: Title`. The table in `docs/ADR.md` lists every record in ID order with its
status and the UTC day of its ID.

The project has its own copies of the scripts, usually `dev/new_adr.py` and `dev/check_adr.py`;
use those. Where the project's CLAUDE.md or AGENTS.md names other paths or tools, it wins. The
originals are in this skill's `scripts/` folder (Python 3.9+, standard library only).

Setting the scheme up in a project, only when the user asks: read `references/setup.md`.
Moving numbered records to IDs, only with the user's go-ahead: read `references/migrate.md`.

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
   into develop"), not the topic ("Branching"), and has no `|`.
2. Fill in the parts the script wrote:
   - **Context.** The situation and what forced a decision; facts and numbers where there are.
   - **Decision.** What was decided, concretely enough to check against. A list is fine.
   - **Alternatives.** What was weighed and why it lost. Delete the heading if nothing was.
   - **Consequences.** What follows, costs included: code, docs, workflow, what gets harder.
3. Cite related records by ID. If the new record changes an older one, change the status of
   both in the table. Never edit the text of a merged record; a changed or reversed decision
   gets a new record.
4. Run `python3 dev/check_adr.py`, then commit the record with the change it is about.

## Status

The table holds the status, never the record: `Accepted` or `Superseded`, followed by any number
of `; <relation> ADR-<ID>, ADR-<ID>` clauses. Relations: `amends`, `amended by`, `supersedes`,
`superseded by`, `superseded in part by`. Clauses add up.

| B does to A | A's status | B's status |
|---|---|---|
| replaces it | `Superseded; superseded by ADR-<B>` | `Accepted; supersedes ADR-<A>` |
| changes part of it | `Accepted; amended by ADR-<B>` | `Accepted; amends ADR-<A>` |
| replaces part of it | `Accepted; superseded in part by ADR-<B>` | `Accepted; supersedes ADR-<A>` |

## Citing

In text for people (chat replies, pull request descriptions and comments, release notes, docs),
the first mention of a record says what it decides, then the ID in brackets:

- a short title, quoted as it is: as "Records get an ID made from the time and the title"
  (ADR-<ID>) predicts, the second merge conflicts in the table;
- a long title, in a few words of your own without quotes: the move of the workflow into the
  shared package (ADR-<ID>) changed where the steps live.

Later mentions use the ID alone. In Markdown, link the ID to the record's file,
`([ADR-<ID>](docs/adr/<file>))`, relative to the document.

In dense places the ID stands alone: code comments, commit subjects, tables, rule lists such as
CLAUDE.md, the status column. A record of another project gets that project's name in front
("otherproject's ADR-6FCBBNSH"); the check skips those.

## Checking

`python3 dev/check_adr.py` checks rows, file names, that table and files agree, that each ID
decodes to its row's date, table order, headings, parts, statuses, and that every `ADR-<ID>`
cited in the repository exists. It exits with 1 and lists each problem. `--table` and `--dir`
set other paths; `--skip <path>` leaves vendored or generated files out of the citation check.

Two branches that each add a record both append a row, and the second merge conflicts there.
Keep both rows, in ID order.
