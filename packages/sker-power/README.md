# sker-power

Skills for thinking a change through with the user, carrying it out without overreach, documenting
Java/Gosu code, writing prose for people, and giving a new reader a two-minute interactive mental
model of a codebase.

| Skill | Use it when |
|---|---|
| `sker-brainstorm` | You want to think a topic, bug or feature idea through as a dialog. Changes no files; writes a summary to `docs/brainstorm/<topic>_<date>.md` at the end. |
| `sker-explain-and-solve-problem` | The agent hits a fork it should not settle alone. It explains the problem, lays out costed options and recommends one. |
| `sker-implement-idea` | You want a brainstorm summary's Decision built: only that, with the new behaviour proven, documentation, specs and requirements updated, and the project's full verification run. |
| `sker-javadoc` | You want Java or Gosu source documented with concise, evidence-based Javadoc, including private members and instance fields. |
| `sker-natural-writing` | The agent writes prose for people: docs, commit messages, PR descriptions, emails. Lists the patterns that make text read as machine-written and what to write instead, with a check to run before handing a draft over. |
| `sker-walkthrough` | You want an interactive HTML file with a clickable Mermaid diagram that explains a feature, flow, architecture or schema in under two minutes. Based on Alexander Opalic's [walkthrough skill](https://github.com/alexanderop/walkthrough), repackaged for APM (renamed and `SKILL.md` cased). |

The brainstorm/explain/implement trio works as a chain: `sker-brainstorm` → summary →
`sker-implement-idea`, which hands forks back through `sker-explain-and-solve-problem`.
`sker-javadoc`, `sker-natural-writing` and `sker-walkthrough` stand on their own.

In Claude Code, `sker-javadoc` and `sker-walkthrough` run as a subagent on Sonnet with medium effort
(`context: fork`, `model`, `effort` in their frontmatter): both are self-contained jobs that need
neither the conversation nor the session's model. The subagent cannot ask you anything, so a
question comes back as its result. Copilot ignores these fields and uses the model you picked.

## Install

```bash
# into a project
apm install skerkewitz/agent-packages/packages/sker-power#sker-power/v1.2.0 --target claude,copilot
# user-level
apm install -g skerkewitz/agent-packages/packages/sker-power --target claude,copilot
```
