# Skills and prompts for AI agents

Practical, tested instructions you can give to an AI agent. Each one does a single job.

- **Skills** are for jobs with several steps that you will run more than once. You install them, and your agent uses them when they fit.
- **Prompts** are for one-time asks. You copy and paste them.

Skills follow the open [Agent Skills](https://agentskills.io/specification) format, so they work in any agent that supports it, including Claude, ChatGPT, Codex, Cursor, GitHub Copilot and Gemini CLI.

## Skills

| Skill | What it does | Works in |
| --- | --- | --- |
| [agent-readiness-check](skills/agent-readiness-check/SKILL.md) | Reviews an AI agent project in six areas, cites the code for every finding, and proves the riskiest gap with a crash-and-replay test | Any agent |
| [open-source-swap-check](skills/open-source-swap-check/SKILL.md) | Checks whether an open-source tool can really replace a paid one: the job, the bill behind it, the licence, what it can touch by default and who looks after it | Any agent |

## Prompts

None yet.

## Install

**Any agent.** This finds the agents on your machine and asks where to install. It needs Node.js.

```bash
npx skills add sarkeranik/skills
```

To pick one skill and one agent:

```bash
npx skills add sarkeranik/skills --skill agent-readiness-check --agent codex
```

**Claude Code, as a plugin**

```bash
claude plugin marketplace add sarkeranik/skills
claude plugin install sarkeranik-skills@sarkeranik
```

**By hand.** Copy a folder from `skills/` into the folder your agent reads. For example, `.agents/skills/` for Codex or `.claude/skills/` for Claude Code.

**Claude or ChatGPT in the browser.** If your plan lets you upload skills, zip one folder from `skills/` and upload it. If not, use the next option.

**Without installing.** Paste this into any agent that can open web pages:

```text
Read https://raw.githubusercontent.com/sarkeranik/skills/main/skills/agent-readiness-check/SKILL.md
and the files it links to in the same folder. Then follow it for my project.
If you cannot see my code, ask me for what you need.
```

## Use

Ask in your own words. The agent picks the skill from its description.

```text
Check whether this agent is ready for production.
```

```text
Our agent refunded a customer twice after a restart. Find out why and prove it.
```

```text
Can OpenCode replace my paid coding assistant? Check it before I cancel.
```

## Safety

A skill is a set of instructions that your agent follows with your permissions, so read it before you install it. The skills here do not send data anywhere. Any script they include uses only the standard library.

## Contributing

See [AGENTS.md](AGENTS.md) for the rules. Every change must pass the checks in [validate.yml](.github/workflows/validate.yml).

## License

[MIT](LICENSE)
