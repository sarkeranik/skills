# Rules for this repository

These rules are for people and for AI agents that add or change something here.

## Skill or prompt?

Make a **skill** if two or more of these are true:

- The job has more than about five steps.
- People will run it again on other projects.
- It needs a script, a checklist or a template.
- It has to check its own result.

Otherwise make a **prompt**. Never make both for the same job.

## Which agents?

Write for any agent by default. Name a tool or product only when the job depends on it. If something works in one agent only, set `compatibility` in the skill's frontmatter and say so in the "Works in" column of the README.

## Every entry

- Does one job, and says what a finished result looks like.
- Stands alone. No references to articles, posts, videos, campaigns or launch dates. A reader should not need to know why it was written.
- Backs technical claims with a primary source: a specification, official documentation or source code.
- Tells the agent when to stop and ask, and when to say "not found" instead of guessing.
- Contains no secrets, client names or private data.
- Is written in plain English, in short sentences.

## Adding a skill

1. Copy `templates/skill-template.md` to `skills/<name>/SKILL.md`. The folder name and the `name` field must match.
2. Keep `SKILL.md` under 500 lines. Move detail to `references/`, one level deep. Put arithmetic and parsing in `scripts/`.
3. Add tests in `tests/<name>/`. Include a sample with known faults and an answer key when the skill reviews something.
4. Add a row to the README table.
5. Raise `version` in the skill and in `.claude-plugin/plugin.json`.

## Adding a prompt

1. Copy `templates/prompt-template.md` to `prompts/<name>.md`.
2. Keep one prompt per file, in one code block, ready to paste.
3. Add a row to the README table.

## Check before you push

```bash
pip install skills-ref
python3 scripts/check_repo.py
for t in tests/*/test_*.py; do python3 "$t"; done
```
