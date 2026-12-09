# Install guide for AI agents

> This file is written for the AI agent that installs the project. A person can follow it too.

I want you to install the `dsh-plugin-bazi-paipan` skill for me. Execute all the steps below autonomously. Do not ask me anything. Tell me what you did in one report at the end.

OBJECTIVE: the skill is installed for the agent you are running in.

DONE WHEN: the agent recognizes the trigger words (八字/四柱/排盘 etc.) and answers with this skill's rules.

## Steps

1. **DSH (DeepSeek Harness) — preferred way**:
   ```
   dsh plugin add "github:lingyu9495-source/agent-skills#path=dsh-plugins/dsh-plugin-bazi-paipan"
   ```
   That single command installs the bundle; the `skills/bazi-paipan/SKILL.md` registers automatically.

2. **If DSH plugin install is unavailable**, copy `skills/bazi-paipan/` into your agent's skill directory (e.g. `~/.claude/skills/bazi-paipan/` or your agent's equivalent), keeping the folder name `bazi-paipan` and the `SKILL.md` file name intact.

3. Do not clone the repository twice. A skill and a plugin with the same name load twice and their instructions conflict.

4. Never remove or overwrite an existing install. If one exists, keep it.

## Verify

Ask the agent: 「帮我排一下八字：1995年8月12日早上7点，公历」
A correct response produces the four pillars table with ten gods, hidden stems and terminology notes — without fortune-telling judgments.
