# Moving older records to this scheme

## From numbers to IDs

With the user's go-ahead only, since every citation changes:

1. Give each record an ID for the day it was decided at 12:00 UTC plus its former number in
   seconds, so records of one day keep their order: `python3 dev/new_adr.py --at
   2026-11-17T12:00:06Z "Title of the sixth record"`. Move its text into the new file and
   delete the old one.
2. Rewrite every citation of the old numbers in the repository, inside the records too. This is
   the one change made to existing records, and it changes no content.
3. Keep a table from the former numbers to the IDs in `docs/ADR.md`, for commit messages, pull
   requests and other projects that cite a record by number.
4. Run `check_adr.py`, then search for leftovers such as "ADR 6" or "ADR-006".

If the numbered records have statuses, go on with the next section.

## From a status table to the folders

Up to version 1.5.0 of the `sker-project` package, a table in `docs/ADR.md` kept the status of
each record, and a record could be amended or superseded in part. With the user's go-ahead:

1. Finish or merge the open branches that add a record first, or tell the user that they will
   conflict once more: their rows have no table to go to.
2. Copy the new `new_adr.py` and `check_adr.py` over the project's copies, keeping changed
   defaults. Drop `--table` wherever the project calls them.
3. Save the rows with `amended by` or `superseded in part by` where the work is tracked, such as
   the issue: they are the list for step 6, and the table is about to go.
4. For each row `Superseded; superseded by ADR-<B>`: move the file to `docs/adr/superseded/` and
   add the line `**Supersedes.** ADR-<A>` below the heading of B, with an empty line on both
   sides. This line is the one thing added to existing records. If a record was replaced by
   several, B is the one that carries its main decision.
5. Replace the text and the table of `docs/ADR.md` with the skill's `templates/ADR.md`, keeping
   what the project added, and bring the paragraph in CLAUDE.md or AGENTS.md in step
   (`setup.md`, step 6). Run `check_adr.py` until it passes.
6. Sort the amended records into two lists and show them to the user before writing anything:
   - the later record only adds something: both stay active, nothing to do;
   - the later record makes a part of the older one wrong: one new record states the whole
     decision as it is now and supersedes the older one, and every amendment it takes in.

   Records that amend each other in a chain are one case. "This amends ADR-<A>" stays in the
   text of old records as history. This step can be a change of its own after the others; until
   it is done, say in `docs/ADR.md` that some active records hold only in part.
