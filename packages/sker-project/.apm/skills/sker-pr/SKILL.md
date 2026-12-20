---
name: sker-pr
description: >-
  Every change to a repository goes through a pull request: its own branch and worktree from
  the integration branch, a pull request saying what changed, how it was verified and what
  follows, answers to review comments, merge after the user's approval (auto-merge where GitHub
  enforces it), cleanup, and releases.
  Project rules come from a "## Pull requests" section in CLAUDE.md or AGENTS.md. Use it for
  every change in a repository that works this way: implementing or fixing something, opening
  or updating a pull request, review feedback, merging, releasing, or /sker-pr.
---

# sker-pr: every change through a pull request

Every change gets its own branch and worktree, made from the latest integration branch, and
reaches it only through a pull request. The user reviews and approves on GitHub; the change is
merged after the approval (by GitHub's auto-merge where the branch rules enforce the approval,
otherwise by the agent), and the agent cleans up. The main checkout stays on the integration branch, so
several sessions can work at once, each in its own worktree, and none sees half a change.

## The project's rules

Read the "## Pull requests" section of the project's CLAUDE.md (or AGENTS.md) first. It wins
over these defaults:

| Setting | Default |
|---|---|
| Integration branch (`BASE`) | `develop` if `origin/develop` exists, else the repository's default branch |
| Release branch (`RELEASE`) | `main` when `BASE` is `develop`; none otherwise, and a release is only a tag |
| Worktree folder | `<name of the main checkout>-wt/<branch>`, next to the main checkout |
| Worktree setup | nothing; the section may name commands to run after creating a worktree and before removing one |
| Reviewer (`USER`) | the user's GitHub account, from their instructions; ask if it is not there |
| Verify | none known: ask the user once, and suggest adding the command to the section |
| What follows | the documents changed and compatibility; the section adds the project's own topics |
| Never public | the list under "Everything sent to GitHub is public"; the section adds the project's own |
| Release | ask the user for the version; the section names the preparation steps and the tag format (default `v<version>`) |
| Main line | the default branch, `main` and `develop`; the section may list others (`Main line: main, develop, release/*`) |
| Auto-merge | wherever `pr_merge.py` finds it safe; the section may say `Auto-merge: off` |

If a default does not fit, ask, and offer to write the answer into the section
(`references/project-section.md` has a sketch).

## Merging

`scripts/pr_merge.py` in this skill's folder decides and merges, so the rules below need no
reading of GitHub settings by the agent. Run it through the wrapper; it prints one line:

```
WRAP python3 <skill folder>/scripts/pr_merge.py <N> -R REPO --reviewer USER [FLAGS]
```

- **Method.** A feature branch is squashed into its base. Between two main-line branches (a
  release from `develop` into `main`, a back-merge from `main` into `develop`) it is always a
  merge commit, never a squash: a squash there gives the target a commit the source lacks, and
  the next release conflicts.
- **Auto-merge** is turned on only where GitHub enforces what this skill requires: the
  repository allows it, and the base branch's rules require an approving review, approval of
  the last push (or dismiss stale approvals), and, if the repository has CI, the CI checks.
  Anything the script cannot confirm means no auto-merge.
- **Otherwise** it merges only when the user's approval is on the head commit, every check
  passed and GitHub reports it mergeable, and says what is missing if not.
- **Flags.** `--no-auto` for `Auto-merge: off`; `--mainline "<list>"` for a section's main-line
  list; `--user-approved` only when the user approved this pull request in the session, after
  its last commit; `--dry-run` to see what it would do.
- **Exit code.** 0: merged, or auto-merge is on. 3: waiting, the line says for what. 1: error,
  nothing changed.

A squashed branch never looks merged to git. Decide that a branch is merged only by
`WRAP gh pr view <N> -R REPO --json state` saying `MERGED`, then delete it with `git branch -D`.
Don't stack pull requests: after the lower one is squashed, the upper one conflicts with it.

Names used below:

- `MAIN`: the main checkout, the folder holding the repository's `.git`. From any worktree:
  `dirname "$(git rev-parse --path-format=absolute --git-common-dir)"`. It stays on `BASE`:
  never edit, build, commit or switch branches in it, except the fast-forward in `merge`.
- `WT`: the worktree of a change, `<worktree folder>/<branch>`.
- `REPO`: `owner/name` on GitHub (`gh repo view --json nameWithOwner`).
- `WRAP`: the wrapper the user's or project's instructions name for acting on GitHub, such as
  `gh-as-bot`; empty if none.

## Working through the wrapper

With a wrapper, every `gh` command, every `git push` and every git command that writes a commit
or tag (`commit`, a non-fast-forward `merge`, `rebase`, `tag`) runs through it. A plain `gh` or
`git push` would act as someone else: never use one; if the wrapper fails, stop and tell the
user.

Give texts as files, never on standard input: `git commit -F <file>`, `--body-file <file>`. A
wrapper may read standard input itself, and a file can be leak-checked first. Write them outside
the repository: the session's scratchpad if the client has one, else a folder from `mktemp -d`.

The agent never approves a pull request, and merges only after the user's approval (see
"Merging").

## Everything sent to GitHub is public

Treat every pull request, comment, commit message and committed file as public: a private
repository can be opened or forked later, GitHub keeps the edit history of descriptions and
comments, and a merge keeps a branch's commits. Before every push, `gh pr create`, `gh pr edit`,
`gh pr comment` and `gh api ... -f body=`, check what goes out for:

- paths on the user's machine (home folders, `/mnt/<drive>/`, Windows drives, the scratchpad,
  temp folders). Name a place by its path in the repository or say where it is ("next to the
  main checkout"); paths already in the repository may be quoted;
- user names, host names, email addresses (a commit's author line excepted), anything else
  about the user's machine or accounts;
- passwords, tokens, keys, and files that hold them (`.env`, `*.pem`, credential files,
  `.claude/settings.local.json`);
- anything from memory or the conversation that the repository does not already contain; some
  plans are private on purpose, so when unsure leave it out or ask;
- what the project's section lists as never public.

`scripts/leak_check.sh WT BASE [text file ...]` in this skill's folder does the mechanical part:
the lines the branch adds, its commit messages, and each text file. Look at every hit (some are
harmless), and read the text for names and private plans, which no pattern finds. If something
has already gone out, stop and tell the user what and where; removing it takes a force-push or
deleting a revision on GitHub, which is the user's decision.

## Invocation

- `/sker-pr start <branch>`: create the branch and its worktree.
- `/sker-pr open`: verify the branch and open its pull request into `BASE`.
- `/sker-pr feedback <N>`: read the review of pull request N and answer it.
- `/sker-pr merge <N>`: merge pull request N after the user's approval, then clean up.
- `/sker-pr release`: make a release; read `references/release.md`.
- `/sker-pr status`: list open pull requests, worktrees and branches, and what each waits for.

A change asked for without naming a step starts with `start` and goes on to `open` when done.
Long unattended runs are the work between `start` and `open`.

## start

1. Branch name: short, lower case, words joined by `-`, saying what the change is (`ci`,
   `inline-once-called`). Check that no local or remote branch of that name exists.
2. Create it from the latest `BASE` without upstream tracking (with tracking, a plain
   `git push` would go to `BASE`), run the project's worktree setup, push the branch:

   ```
   git -C MAIN fetch origin
   git -C MAIN worktree add --no-track -b <branch> WT origin/BASE
   WRAP git -C WT push -u origin <branch>
   ```

3. Do all work in `WT`. Commit each step that is done and verified
   (`WRAP git -C WT commit -F <file>`) and push it.

If the work turns out to be a different change than the branch name says, tell the user; don't
fold a second change into the branch.

## open

1. Bring the branch up to date. Before any review, rebase:
   `git -C WT fetch origin && WRAP git -C WT rebase origin/BASE`, then
   `WRAP git -C WT push --force-with-lease`. Once a pull request is open, merge instead
   (`WRAP git -C WT merge origin/BASE`) and never force-push.
2. Verify in `WT` with the project's verify commands, plus what the change needs on top
   (numbers before and after for anything claimed faster or smaller). Note what ran and what
   came out.
3. Write the description to a file following the template below, and `sker-natural-writing`
   where installed. It is for the user reviewing on GitHub, who has not watched the work.
4. Leak-check the branch and the description.
5. Open it, and give the user the link. The title is a short sentence in the style of the
   commit log:

   ```
   WRAP gh pr create -R REPO --base BASE --head <branch> --reviewer USER --title "<title>" --body-file <file>
   ```

6. If the repository has CI, wait for it in the background: `WRAP gh pr checks <N> -R REPO
   --watch`. On failure, `WRAP gh run view <id> -R REPO --log-failed` shows why; fix it as a
   change to the open pull request.
7. Run `pr_merge.py` (see "Merging") and pass its line on to the user. With auto-merge on,
   GitHub merges once the user approves; the cleanup then follows in `status` or a sweep.

### Template

```markdown
## What
What the change does, in a few sentences; the reason, if the title does not say it.

## How
What a reviewer needs to read the diff: the approach, the files that matter, anything
surprising. A decision with a record is cited as `sker-adr` says.

## Verified
What was run and what came out: the build (number of tests), benchmarks before and after, a
manual check. Say what was not checked and why.

## What follows
The project's own topics from its section, the documents changed, compatibility. Leave out
lines that do not apply.

## Open
What is left to do or decide, what to look at closely. Leave out if nothing.
```

End with the attribution line the session's instructions ask for, if any. Scale it to the
change: a one-line fix gets a sentence under What and one under Verified.

## Changes to an open pull request

Every push to an open pull request gets one comment, whatever caused it (review comment, the
user's word, the agent's own finding, a merge of `BASE`, a resolved conflict), so the user can
follow what changed since they last looked:

```
🤖 <short title of the fix>

Problem: what was wrong or missing, and how it came up (review comment, own check, failed build).
Fix: what was changed and why this way.
Commits: <hash> <subject>, ...
Verified: what was run again and what came out.
```

Post it after the leak check with `WRAP gh pr comment <N> -R REPO --body-file <file>`. A merge of
`BASE` without conflicts needs one line ("Merged develop at <hash>; build passed"). If the fix
changes what the description says, update it too (`WRAP gh pr edit <N> -R REPO --body-file
<file>`) and say so in the comment. With auto-merge on, the push needs the user's new approval
before GitHub merges; the comment says so.

## feedback

1. Read everything on the pull request:

   ```
   WRAP gh pr view <N> -R REPO --comments
   WRAP gh api repos/REPO/pulls/<N>/reviews
   WRAP gh api repos/REPO/pulls/<N>/comments
   ```

   The last gives comments on diff lines, with `id`, `path`, `line` and `in_reply_to_id`.
2. The agent's own comments start with `🤖` (and, through an app wrapper, show the app's name
   with `[bot]`). A comment from the user's account without `🤖` is the user's.
3. For each point: a requested change is a new commit in `WT`, verified as in `open`, pushed. A
   question gets an answer. If you disagree, say why and leave the decision to the user. Answer
   a line comment in its thread:

   ```
   WRAP gh api repos/REPO/pulls/<N>/comments/<id>/replies -F body=@<file>
   ```

   After the push, write the comment above, one section per point of the review.

## merge

1. Run `pr_merge.py` (see "Merging"). It checks the approval, the checks and the merge state,
   and merges with the right method or turns on auto-merge. Exit 3: tell the user what it waits
   for and stop. Conflicts with a moved `BASE`: merge `origin/BASE` into the branch in `WT`,
   resolve, verify, push, tell the user what the resolution did, and run it again; the push
   needs a new approval.
2. Only when the pull request's state is `MERGED` (right away, or later after auto-merge), go on.
3. Fast-forward the main checkout only if it has no changes to tracked files (another session
   may be working there); otherwise tell the user it is behind:

   ```
   git -C MAIN fetch origin
   [ -z "$(git -C MAIN status --porcelain --untracked-files=no)" ] && git -C MAIN merge --ff-only origin/BASE
   ```

4. Clean up: the project's steps before removing a worktree, then the worktree and the branch
   (`-D`: a squashed branch never looks merged to git). If `git worktree remove` refuses
   because of changes, stop and ask. The remote branch may be gone already, when the repository
   deletes head branches on merge.

   ```
   git -C MAIN worktree remove WT
   git -C MAIN branch -D <branch>
   WRAP git -C MAIN push origin --delete <branch>
   ```

## status

Run `WRAP gh pr list -R REPO --state all --limit 50 --json number,state,headRefName,autoMergeRequest`
and `git -C MAIN worktree list`. For each open pull request, say whether it waits for the user
(review), for the agent (feedback, failed build, conflicts), has auto-merge on, or is approved
and ready (`pr_merge.py <N> --dry-run` tells). Clean up after every pull request that is
`MERGED` but still has a worktree or local branch, as `merge` steps 3 and 4 do; remove a
worktree only if it is in the worktree folder and clean, and ask about the others, which may
belong to another session.
