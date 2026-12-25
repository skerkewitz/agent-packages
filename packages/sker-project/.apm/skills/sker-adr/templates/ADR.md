# Architecture decision records

Decisions taken for this project. Each record is a file of its own, named by its ID and the start
of its title, and states the context, the decision, the alternatives weighed where there were
any, and what follows from it.

| Folder | Holds |
|---|---|
| [`adr/`](adr/) | the active records: this is how it is |
| `adr/superseded/` | records that a later one replaced |

A record is never edited or amended. A decision that makes an older one wrong, even in part,
replaces it as a whole: the new record names it in its line **Supersedes.** and states everything
that holds now, and the old file moves to `adr/superseded/`. A decision that only adds something
is an ordinary new record.

A record's ID is 8 characters of Crockford's Base32, the digits and the capital letters without
I, L, O and U: 6 for the moment it was made, in seconds since 2020-01-01 00:00 UTC, and 2 for a
hash of its title. Records are cited by ID, as `ADR-<ID>`. The IDs sort by time, and so do the
files. Records written on different branches at the same time do not collide, and there is no
table here that both would edit.

| Command | What it does |
|---|---|
| `python3 dev/check_adr.py --list` | prints all records with title and date, and what replaced the superseded ones |
| `python3 dev/new_adr.py "Title"` | makes the ID and the file of a new record |
| `python3 dev/new_adr.py --supersedes ADR-<ID> "Title"` | the same, and moves the record it replaces |
| `python3 dev/check_adr.py` | checks the files, the folders, and that every record cited exists |
