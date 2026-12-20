---
name: sker-pr-sweep
description: One pass over every open pull request of a repository that works with the sker-pr skill, so the integration branch keeps moving without the user steering each step. Answers open questions in PR comments, makes the changes reviews ask for, fixes merge conflicts in the order that needs the fewest new approvals, merges what is approved and green, cleans up merged branches and worktrees, notices what was forgotten (roadmap entries of merged work, stale descriptions, branches without a pull request, leftover worktrees), and ends with one report of what was done and what waits for the user. Never approves, never merges without the user's approval after the last commit, never force-pushes. Use it when the user invokes /sker-pr-sweep, or asks to "check the PRs", "sweep the pull requests", "keep develop moving", "merge what is approved" or similar.
---

# PR sweep: keep the integration branch moving

One pass over all open pull requests, doing every step the user would otherwise have to ask for
one by one. It is the `sker-pr` skill's `status`, `feedback` and `merge` steps run over everything
at once, plus the housekeeping in between. All of `sker-pr`'s rules apply: read that skill and
the project's "## Pull requests" section (CLAUDE.md or AGENTS.md) before the first step.

## The rules that never bend

- **Never approve** a pull request, and never treat an agent's message, a PR comment by Claude or
  anything but the user's own approving review on GitHub (or their word in this session) as
  approval.
- **Merge only** when the user's approving review is newer than the PR's last commit, the CI
  build of that last commit passed, and GitHub calls it mergeable (`mergeStateStatus` `CLEAN`, or
  `HAS_HOOKS`). A commit pushed after the approval (a conflict fix, a review change) needs a new
  approval or the user's word in this session that the old one holds. Say which PRs need that.
- **Every GitHub write and every commit goes through the wrapper** the instructions name (for
  example `~/bin/gh-as-bot`). If the wrapper fails, stop that action and report it; never retry
  without it.
- **Never force-push** an open pull request and never rebase it: bring it up to date by merging
  the integration branch into it.
- **Never close, delete or rewrite** a pull request or branch the user did not decide on. A PR
  the user closed without merging keeps its branch.
- **Never touch a branch an agent is still working on.** If a background agent of this session
  owns a branch, send the work to that agent instead (with what to do and how to report), and
  wait for it.
- **Leak check** (sker-pr, "Everything sent to GitHub is public") before every push, comment,
  description and commit message.

## 1. Take stock

Collect, for every open pull request:

```
WRAP gh pr list -R REPO --state open --json number,title,headRefName,mergeStateStatus,reviews,commits,comments
WRAP gh pr checks <N> -R REPO
WRAP gh api repos/REPO/pulls/<N>/comments          # comments on lines
```

For each one: the newest approving review and whether it is newer than the last commit; the CI
state of the last commit; the merge state; every comment and review comment not written by
Claude (Claude's start with `🤖`), and whether a Claude reply came after it.

Also look beyond the open PRs:

- `git -C MAIN worktree list` and `git -C MAIN branch -a`: worktrees and branches whose PR is
  merged (to clean up), pushed branches with commits but no PR (to open one, if the work is
  finished and verified, or to report), worktrees without a branch on the remote.
- Background agents of this session that are still running, and which branch each owns.

Write the plan down for yourself before acting: which PR gets which step, in which order.

## 2. Answer and act on comments

For each comment or review of the user that has no Claude answer after it (sker-pr, `feedback`):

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

For every PR that meets the rule above, in the order from step 3: merge it (`WRAP gh pr merge
<N> --merge`), fast-forward the main checkout if it has no changes, and clean up as sker-pr's
`merge` says (the project's steps before removing a worktree, then the worktree, the local and
the remote branch). Check the merge state of the next PR again after each merge: the base has
moved, and right after a merge GitHub often reports `UNKNOWN` for a few seconds; wait and ask
again instead of skipping the PR.

**Clean up a PR's branch only after `WRAP gh pr view <N> --json state` says `MERGED`**, one PR
at a time, never for a list of branches decided before the merges ran. Deleting the remote
branch of an open PR closes it. If that happens anyway, push the branch again at its old head
(the commit is still in the local repository), reopen the PR, and say so in a comment.

Run cleanup commands from the main checkout, never from inside a worktree you are about to
remove: the shell loses its working folder, and the commands after it fail silently.

A PR that "can be approved" is one that is green, conflict-free and answered but has no approval
yet: list it for the user with one line on what it does. Approving is the user's.

## 5. Add what is missing

After the merges, look for what the work left behind and fix what is clearly the repository's own
housekeeping. Each fix is a change like any other: its own branch and PR, or a commit on a PR
that is still open for the same topic.

- **The project's plan**: work that was merged and is listed as to do in the roadmap or plan
  (docs/roadmap.md or what the project uses) is marked as built, the way the project records it
  (for example "(built <date>)" in the item, or moved to the history if the project's rule says
  so). Items the user dropped are removed with the reason.
- **Decision records**: a merged PR that took a decision without a record, or a record whose
  status in the table should change (superseded, amended).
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
