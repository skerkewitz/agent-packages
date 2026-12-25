# agent-packages

My AI agent primitives (skills, prompts, instructions, agents, hooks), split into several
independent [APM](https://microsoft.github.io/apm/) packages grouped by topic.

Each folder under `packages/` is one package and can be installed on its own.
The repo root is **not** a package (no `apm.yml` here).

## Packages

| Package | Description |
|---|---|
| [`sker-power`](packages/sker-power) | How the agent works with you in any project: brainstorm a change, hand decisions back with costed options, implement a brainstorm decision, write Javadoc, write prose that reads as human, build interactive codebase walkthroughs |
| [`sker-project`](packages/sker-project) | How a project is run, installed per project: decision records with IDs that do not collide across branches, every change through a pull request, a sweep over all open pull requests |

## Install

```bash
# into the current project, pinned to a release, for Claude Code and GitHub Copilot
apm install skerkewitz/agent-packages/packages/sker-power#sker-power/v<version> --target claude,copilot

# user-level (all projects on this machine)
apm install -g skerkewitz/agent-packages/packages/sker-power --target claude,copilot
```

Each package's README names its current release; all releases are the tags `<name>/v*`.

`--target` matters: the `targets:` in a package's `apm.yml` does not carry over to the project
that installs it, and without `--target` APM guesses the client from files such as `CLAUDE.md`
or `.github/copilot-instructions.md`, and stops if it finds none. The target is saved in the
project's `apm.yml`, so later installs there need no flag. Skills go to `.claude/skills/` for
Claude Code and to `.agents/skills/` for Copilot.

## Layout

```
packages/<name>/
├── apm.yml
├── README.md
└── .apm/
    ├── skills/<skill>/SKILL.md   (+ reference files, scripts)
    ├── instructions/*.instructions.md
    ├── prompts/*.prompt.md
    ├── agents/*.agent.md
    └── hooks/*.json
```

## Versioning

Per-package tags: `<name>/vX.Y.Z` (e.g. `gosu/v1.2.0`). Bump `version` in the
package's `apm.yml` before tagging.

## Development

```bash
python3 tools/check_skills.py   # frontmatter as strict YAML, names, description length, file references
tools/smoke_install.sh          # installs every package for claude,copilot into a temp project
python3 tools/test_pr_merge.py  # decisions of sker-pr's pr_merge.py, no GitHub access
python3 tools/test_adr.py       # sker-adr's new_adr.py and check_adr.py, in temporary repositories
```

CI runs all of them on every pull request. Claude Code accepts frontmatter that a strict YAML parser
rejects (an unquoted `: ` inside `description:`), Copilot does not; write long descriptions as a
folded block (`description: >-`). `apm compile --validate` does not help here: it checks only
instructions and agents and fails on a package that has neither.

Generated output (`.claude/`, `.agents/`, `apm_modules/`, `AGENTS.md`, …) is git-ignored and
must never be committed.
