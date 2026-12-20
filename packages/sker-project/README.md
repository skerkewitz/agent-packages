# sker-project

Skills for how a project is run: conventions a project opts into, with the scripts that keep
them honest. Install this package into the projects that follow them, not globally. The skills
for how the agent works with you in any project are in [`sker-power`](../sker-power).

| Skill | Use it when |
|---|---|
| `sker-adr` | The project keeps architecture decision records with IDs made from the time and a hash of the title (`ADR-6FCBBNSH`), so that records written on parallel branches never collide. Writes, supersedes and cites records, sets the scheme up in a new project and moves numbered records to it. Comes with `new_adr.py` (makes ID, file and table row) and `check_adr.py` (checks table, files and citations), which setup copies into the project. |
| `sker-pr` | Every change goes through a pull request: a branch and worktree per change, the pull request with what changed, how it was verified and what follows, review feedback, merge after the user's approval, release. `pr_merge.py` merges: feature branches squashed, main-line branches (`main`, `develop`) with a merge commit, and GitHub's auto-merge where the branch rules enforce the approval, the last push's approval and CI. Checks everything sent to GitHub for leaks, with `leak_check.sh` for the mechanical part. The project's own rules (branches, verify commands, release steps) come from a "## Pull requests" section in its CLAUDE.md or AGENTS.md. |
| `sker-pr-sweep` | One pass over every open pull request of a project that uses `sker-pr`: answers questions, makes the changes reviews ask for, resolves conflicts in the order that needs the fewest new approvals, merges what is approved and green, cleans up, adds what was forgotten, and reports what waits for you. Never approves and never force-pushes. Invoked as `/sker-pr-sweep`, it runs on Sonnet in Claude Code (`model: sonnet`); it stays in the main conversation, because it needs your approvals given there and the background agents that own branches. |

## Install

```bash
apm install skerkewitz/agent-packages/packages/sker-project#sker-project/v1.5.0 --target claude,copilot
```
