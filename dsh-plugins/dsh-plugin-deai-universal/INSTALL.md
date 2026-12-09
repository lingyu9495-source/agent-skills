# Install guide for AI agents

> This file is written for the AI agent that installs the project. A person can follow it too.

I want you to install the `dsh-plugin-deai-universal` skill for me. Execute all the steps below autonomously. Do not ask me anything. Tell me what you did in one report at the end.

OBJECTIVE: the skill is installed for the agent you are running in.

DONE WHEN: the agent recognizes the trigger words (去AI味/降AI率/润色 etc.) and can run the bundled scanner.

## Steps

1. **DSH (DeepSeek Harness) — preferred way**:
   ```
   dsh plugin add "github:lingyu9495-source/agent-skills#path=dsh-plugins/dsh-plugin-deai-universal"
   ```
   That single command installs the bundle; the `skills/deai-universal/SKILL.md` registers automatically.

2. **If DSH plugin install is unavailable**, copy `skills/deai-universal/` into your agent's skill directory (e.g. `~/.claude/skills/deai-universal/` or your agent's equivalent), keeping the folder name `deai-universal` and the `SKILL.md` file name intact. The `scripts/` and `references/` subfolders must travel with it.

3. Do not clone the repository twice. A skill and a plugin with the same name load twice and their instructions conflict.

4. Never remove or overwrite an existing install. If one exists, keep it.

## Verify

Run: `python skills/deai-universal/scripts/deai_scan.py --help` (or ask the agent to scan a sample paragraph).
A correct response reports AI-trace metrics (frequent words, sentence rhythm, metaphor density, paragraph uniformity) instead of a generic rewrite.
