# Bumble skill

Instructions for any AI agent that warms a signed-in Bumble account on a named Telephort device. The day is several visits on the People tab. Each profile is studied: several scrolls, a pause, a further photo when one is there. A fast flick on the upper photo then votes. Right likes, left dislikes, and dislikes stay in the majority.

The instructions are `.agents/skills/bumble/SKILL.md`.

Raw file: https://raw.githubusercontent.com/PrivetQA/bumble-skill/main/.agents/skills/bumble/SKILL.md

## Use with any agent

Point the agent at this repository, or give it the raw URL above. The agent needs the Telephort MCP session tools and the device-hand skill for taps and for leaving the app.

Agents that read `AGENTS.md` or the Agent Skills layout pick the file up when this repository is the project:

- `.agents/skills/bumble/SKILL.md` is the shared copy
- `.cursor/skills/bumble` and `.claude/skills/bumble` point at that same directory

## Visit script

`/.agents/skills/bumble/scripts/warm.py` runs one visit on a named device. The account is already signed in. Pass the team's MCP server and the device. The token stays in the MCP config.

```bash
python3 .agents/skills/bumble/scripts/warm.py \
  --mcp ~/.cursor/mcp.json \
  --server <mcp-server-name> \
  --device "<device name or id>" \
  --looks <this visit's share>
```
