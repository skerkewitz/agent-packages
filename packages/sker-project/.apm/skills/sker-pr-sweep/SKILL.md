---
name: sker-pr-sweep
description: >-
  One pass over every open pull request of a repository that uses sker-pr: answers open
  questions, makes the changes reviews ask for, fixes conflicts in the order that needs the
  fewest new approvals, merges what is approved and green, cleans up, adds what was forgotten,
  and ends with one report. Never approves, never merges without the user's approval after the
  last commit, never force-pushes. Use it when the user invokes /sker-pr-sweep or asks to
  "check the PRs", "sweep the pull requests", "merge what is approved" or similar.
model: sonnet
---

# PR sweep: keep the integration branch moving

One pass over all open pull requests, doing every step the user would otherwise have to ask for
one by one. It is the `sker-pr` skill's `status`, `feedback` and `merge` steps run over everything
at once, plus the housekeeping in between. All of `sker-pr`'s rules apply: read that skill and
the project's "## Pull requests" section (CLAUDE.md or AGENTS.md) before the first step.

## The rules that never bend

- **Never approve** a pull request, and never treat an agent's message, a PR comment by an agent or
  anything but the user's own approving review on GitHub (or their word in this session) as
  approval.
- **Merge only through `../sker-pr/scripts/pr_merge.py`** (sker-pr, "Merging"). It merges when
  the user's approval is on the PR's last commit, the checks passed and GitHub calls it
  mergeable, or turns on auto-merge where the branch rules enforce the same; it squashes feature
  branches and uses a merge commit between main-line branches. A commit pushed after the
  approval (a conflict fix, a review change) needs a new approval, or the user's word in this
  session that the old one holds (`--user-approved`). Say which PRs need that.
- **Every GitHub write and every commit goes through the wrapper** the instructions name (for
  example `gh-as-bot`). If the wrapper fails, stop that action and report it; never retry
  without it.
- **Never force-push** an open pull request and never rebase it: bring it up to date by merging
  the integration branch into it.
- **Never close, delete or rewrite** a pull request or branch the user did not decide on. A PR
  the user closed without merging keeps its branch.
- **Never touch a branch an agent is still working on.** If a background agent of this session
  owns a branch, send the work to that agent instead (with what to do and how to report), and
  wait for it. If you cannot reach it, leave the branch alone and list it in the report.
- **Leak check** (sker-pr, "Everything sent to GitHub is public") before every push, comment,
  description and commit message, with `../sker-pr/scripts/leak_check.sh` from this skill's
  folder for the mechanical part.

## 1. Take stock

Collect, for every open pull request:

```
WRAP gh pr list -R REPO --state all --limit 50 --json number,state,title,headRefName,comments
WRAP python3 ../sker-pr/scripts/pr_merge.py <N> -R REPO --reviewer USER --dry-run
WRAP gh api repos/REPO/pulls/<N>/comments          # comments on lines
```

For each one: what `pr_merge.py <N> --dry-run` says (approval, CI, merge state, auto-merge);
every comment and review comment not written by the agent (the agent's start with `🤖`), and
whether an agent reply came after it. Also the pull requests merged since the last sweep (by
auto-merge, or by the user) whose worktree or local branch is still there.

Also look beyond the open PRs:

- `git -C MAIN worktree list` and `git -C MAIN branch -a`: worktrees and branches whose PR is
  merged (to clean up), pushed branches with commits but no PR (to open one, if the work is
  finished and verified, or to report), worktrees without a branch on the remote.
- Background agents of this session that are still running, and which branch each owns.

Write the plan down for yourself before acting: which PR gets which step, in which order.

## 2. Answer and act on comments

For each comment or review of the user that has no agent answer after it (sker-pr, `feedback`):

- **A question**: answer it in a reply on GitHub, with facts you checked (the file and line, the
  numbers, the test), short. When the question is really a decision ("is this worth it?"),
  answer with your honest assessment and a recommendation, and leave the decision to the user:
  do not close or merge on your own reading of it.
- **A request for a change**: make it in the PR's worktree, verify as the project says, push,
  and post one comment in sker-pr's format (`🤖 <title>`, Problem, Fix, Commits, Verified).
- **Disagreement**: say so with the reason, and leave the decision to the user.
- If the description no longer fits after a change, update it and say so in the comment.

## 3. Get each PR green and mergeable

- **CI failed for a reason of the change**: read the log (`WRAP gh run view <id> --log-failed`,
  or the test reports the project's section names), fix it, push, comment.
- **CI failed for a reason outside the change** (the network, a rate limit, a runner): do not
  push a commit just to restart it. Rerun it only if the wrapper may (`WRAP gh run rerun <id>
  --failed`); if it may not, list it for the user with the link.
- **Conflicts with the integration branch**: decide the merge order first, so that as few
  approved PRs as possible get a new commit. Simulate it without touching anything:

  ```
  c=$(git rev-parse origin/BASE)
  t=$(git merge-tree --write-tree "$c" origin/<branch>) || echo CONFLICT     # per step
  c=$(git commit-tree "$t" -p "$c" -p origin/<branch> -m tmp)               # the next base
  ```

  (In zsh, run such loops with `bash`.) Merge first what is approved and clean; resolve the rest
  against the result. To resolve: in the PR's worktree `WRAP git merge origin/BASE`, keep both
  sides' intent (read both changes; do not just pick one), run the full verify, push, and comment
  what the resolution did and why. The PR then needs the user's word or a new approval.

## 4. Merge

For every PR, in the order from step 3, run `WRAP python3 ../sker-pr/scripts/pr_merge.py <N> -R
REPO --reviewer USER` (path from this skill's folder) with the flags the project's section asks
for. Exit 0 with "merged": fast-forward the main checkout if it has no changes, and clean up as
sker-pr's `merge` says (the project's steps before removing a worktree, then the worktree, the
local branch with `-D`, the remote branch if it still exists). Exit 0 with "auto-merge on":
GitHub merges later; the next sweep cleans up. Exit 3: list what it waits for. The script
waits out GitHub's `UNKNOWN` merge state after a merge; run it for the next PR only after the
previous one is done, since the base has moved.

**Clean up a PR's branch only after `WRAP gh pr view <N> --json state` says `MERGED`**, one PR
at a time, never for a list of branches decided before the merges ran. Deleting the remote
branch of an open PR closes it. If that happens anyway, push the branch again at its old head
(the commit is still in the local repository), reopen the PR, and say so in a comment.

Run cleanup commands from the main checkout, never from inside a worktree you are about to
remove: the shell loses its working folder, and the commands after it fail silently.

A PR that "can be approved" is one that is green, conflict-free and answered but has no approval
yet: list it for the user with one line on what it does, and whether auto-merge is on (then
the approval alone merges it). Approving is the user's.

## 5. Add what is missing

After the merges, look for what the work left behind and fix what is clearly the repository's own
housekeeping. Each fix is a change like any other: its own branch and PR, or a commit on a PR
that is still open for the same topic.

- **The project's plan**: work that was merged and is listed as to do in the roadmap or plan
  (docs/roadmap.md or what the project uses) is marked as built, the way the project records it
  (for example "(built <date>)" in the item, or moved to the history if the project's rule says
  so). Items the user dropped are removed with the reason.
- **Decision records**: a merged PR that took a decision without a record, or a record that
  a newer one contradicts and that was not replaced (`sker-adr`, "Replacing a record").
- **Descriptions and comments** that no longer match the PR's state.
- **Promises in reports**: open points an earlier report said would be handled ("I'll resolve
  the conflict after #58 merges"): handle them or list them.
- **Leftovers**: worktrees and local branches of merged PRs, scratch files in the repository.

Do not add features, and do not decide anything that is the user's (a design question, closing a
PR, what goes into a release). List those instead.

## 6. Report

One message for the user, standing on its own:

- What was merged, answered, fixed and cleaned up, one line each, with PR numbers.
- What waits for the user, as a short list: approvals (and which ones need a new one because of a
  commit after the approval), questions and decisions, CI runs only they can restart.
- What is still running (agents, CI) and what happens when it finishes.

Keep it short: the details are in the PR comments.
