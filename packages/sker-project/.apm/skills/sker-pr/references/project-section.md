# A "## Pull requests" section for a project's CLAUDE.md or AGENTS.md

Write one when the user agrees to record a setting that differs from the defaults in
`SKILL.md`. Keep only the lines that differ. A sketch:

```markdown
## Pull requests

The steps are the `sker-pr` skill. For this project:

- Branches: changes go into `develop`; a release goes from `develop` into `main`, tagged `v<version>`.
- Worktrees: in `myproject-wt/<branch>`. After creating one, `ln -s MAIN/.cache WT/.cache`;
  before removing it, `rm -f WT/.cache`.
- Verify: `./gradlew build`. Changes to the output also run the benchmark, with numbers before and after.
- What follows: the generated code (size), the style guide, the book pages that go stale.
- Never public: the customer's data.
- Release preparation: version by the rule in docs/roadmap.md, raised in build.gradle.kts.
- Main line: main, develop, release/*
- Auto-merge: off
```

`Main line` is passed to `pr_merge.py` as `--mainline "main,develop,release/*"` (the default
branch always counts), `Auto-merge: off` as `--no-auto`.
