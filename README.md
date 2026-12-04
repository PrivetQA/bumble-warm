# Bumble skill

This skill is the registration. It takes one named Telephort device from **Create an account** through the profile and the photos, until the People tab is on screen. The warming day starts on that tab.

The instructions are `.agents/skills/bumble/SKILL.md`. The screens are `.agents/skills/bumble/registration.md`.

Raw file: https://raw.githubusercontent.com/PrivetQA/bumble-skill/main/.agents/skills/bumble/SKILL.md

## Use with any agent

Point the agent at this repository, or give it the raw URL above. Creating the device, signing into Play, installing Bumble, and solving a puzzle stay with their own skills. The full path is https://github.com/PrivetQA/bumble-flow

The agent needs the device-hand skill for taps, the keyboard, and leaving the app.

Agents that read `AGENTS.md` or the Agent Skills layout pick the file up when this repository is the project:

- `.agents/skills/bumble/SKILL.md` is the shared copy
- `.cursor/skills/bumble` and `.claude/skills/bumble` point at that same directory

## Plan and visit

`scripts/prepare.py` prints one account's random plan. It does not touch a device.

`scripts/warm.py` runs one warming visit after the account is on the People tab. Pass the team's MCP server and the device. The token stays in the MCP config.

```bash
python3 .agents/skills/bumble/scripts/prepare.py

python3 .agents/skills/bumble/scripts/warm.py \
  --mcp ~/.cursor/mcp.json \
  --server <mcp-server-name> \
  --device "<device name or id>" \
  --looks <this visit's share>
```
