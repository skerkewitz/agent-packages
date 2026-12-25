# Setting up decision records in a project

Do this only when the user asks for it. Paths below that start with `scripts/` or `templates/`
are in the skill's folder, one level above this file.

1. Look for existing records first. If the project has numbered ADRs or another layout, stop
   and agree with the user whether to migrate (`migrate.md`, next to this file) or to leave
   them.
2. Agree on the paths. The defaults are `docs/ADR.md`, `docs/adr/` and the scripts in `dev/`;
   follow the project's layout if it already has a folder for such scripts, and pass `--dir` or
   change its default in the copies if the records go elsewhere.
3. Copy `scripts/new_adr.py` and `scripts/check_adr.py` into the project and
   `templates/ADR.md` to `docs/ADR.md`, and make the folder `docs/adr/`. Adjust the template's
   first paragraph and paths to the project.
4. Make the first record, about this scheme: `python3 dev/new_adr.py "Decisions are recorded as
   ADRs with IDs made from the time and the title"`. Its context is why the project keeps
   records and why numbers would collide; fill it from what the user said.
5. Run `check_adr.py` in the project's verification, the way the project already runs checks:
   a CI step, a test that calls it, a make, npm or Gradle task. Ask if there is no obvious place.
6. Add a paragraph to the project's CLAUDE.md (or AGENTS.md), adapted to its paths:

   > Why a decision was taken is in `docs/adr/<ID>-<start-of-title>.md`, one file per record
   > (`# ADR-<ID>: Title`, then **Context.**, **Decision.**, **Alternatives.** where there were
   > any, **Consequences.**). The records in `docs/adr/` are the active ones; replaced ones lie
   > in `docs/adr/superseded/`. `python3 dev/new_adr.py "Title"` makes the ID and the file. A
   > record is never edited or amended. A decision that makes an older one wrong, even in part,
   > replaces it as a whole: `python3 dev/new_adr.py --supersedes ADR-<ID> "Title"`, and the new
   > record states everything that holds now. One that only adds something is an ordinary new
   > record. An open question becomes a record only when it is decided.
   > `python3 dev/check_adr.py` checks files and citations, `--list` prints all records. In
   > text for people (chat, pull requests, docs) the first mention of a record says what it
   > decides, then the ID in brackets: as "Short title" (ADR-<ID>) says, or a few words of your
   > own for a long title. Code comments, commit subjects, tables and rule lists use the ID
   > alone (`ADR-<ID>`).

7. Commit all of it as one change.

The project's scripts are copies. When the skill's scripts change, compare them and update the
copies on purpose. Checks only one project needs go into a test of its own, not into the copy
of `check_adr.py`.
