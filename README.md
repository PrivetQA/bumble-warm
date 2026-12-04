# Bumble warm

This skill is the warming, the прогрев. It runs a day of visits on the People tab of a Bumble account that is already signed in.

The instructions are `.agents/skills/bumble-warm/SKILL.md`.

Raw file: https://raw.githubusercontent.com/PrivetQA/bumble-warm/main/.agents/skills/bumble-warm/SKILL.md

Registration and the profile are https://github.com/PrivetQA/bumble-signup

## Use with any agent

Point the agent at this repository, or give it the raw URL above. The agent needs the device-hand skill for taps and for leaving the app.

Agents that read `AGENTS.md` or the Agent Skills layout pick the file up when this repository is the project:

- `.agents/skills/bumble-warm/SKILL.md` is the shared copy
- `.cursor/skills/bumble-warm` and `.claude/skills/bumble-warm` point at that same directory

## Visit script

`scripts/warm.py` runs one visit. The account is already signed in. Pass the team's MCP server and the device. The token stays in the MCP config.

```bash
python3 .agents/skills/bumble-warm/scripts/warm.py \
  --mcp ~/.cursor/mcp.json \
  --server <mcp-server-name> \
  --device "<device name or id>" \
  --looks <this visit's share>
```
