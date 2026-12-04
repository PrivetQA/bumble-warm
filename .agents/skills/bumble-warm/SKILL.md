---
name: bumble-warm
description: >-
  Warm a signed-in Bumble account on one named Telephort device for a day:
  several visits on the People tab. Study each profile, then a fast right
  swipe to like or a fast left swipe to dislike, dislikes in the majority.
  Use when the user asks to open Bumble, warm or прогреть an account, or
  like and dislike profiles. Does not create a device, install Bumble,
  register, pay, or send a message. Registration is the bumble-signup skill.
compatibility: Any agent with the Telephort MCP session tools and the device-hand skill.
---

# Bumble warm

This skill is the warming, the прогрев. Speak the user's language. One start is one day on one named device. Registration and the profile are the bumble-signup skill, not this one.

Taps, the keyboard, and leaving the app follow the device-hand skill. The People scroll and the vote are the fast physical strokes in this skill: the device-hand stroke and `action.scroll` did not change the card. Bumble is an attended app: open it by tapping its icon. Do not open it with `action_launch_app` or a shell start.

This skill does not create a device, start a stopped device, stop a device, install Bumble, register, sign in, pass verification, pay, or send a message.

## Script

`scripts/warm.py`, next to this file, is the visit. Run it for the looks. It opens a session on the named device, studies each profile, and votes. The same script is used on every account: pass that account's device and that team's MCP server. It does not start the device, install Bumble, log in, pay, or send a message, and it does not wait out the day. The agent still owns the window, the pauses between visits, and the report.

```bash
python3 scripts/warm.py \
  --mcp ~/.cursor/mcp.json \
  --server <mcp-server-name> \
  --device "<device name or id>" \
  --looks <this visit's share>
```

`--server` is a key under `mcpServers` in that file. The token stays there. Do not pass a token on the command line and do not commit one. The device must already be running. `--looks` is this visit's share, or the count the person just named.

The script prints one line per look, without a profile name, and a final JSON object: looks, likes, dislikes, visits. A hard stop prints the reason and the same four counts.

The MCP server named with `--server` has to list this device. When it does not, the script stops and asks for that access. Ask the person for MCP access to this device and wait. Do not pick another device.

The first visit passes 15 to 20 as `--looks`. The script then checks the Liked You icon for a red badge. When the badge is missing it closes Bumble, opens it again, and checks the icon and the Liked You tab. When nobody is there it stops with `no likes`. Tell the person that there are no likes. Later visits pass `--no-liked-check`.

A sheet **Let's get verified** that has a close control is closed, and the visit continues. A screen that asks the person to stand in a pose, or for a live photo, stops the day.

## Before the day

Read `.repeat-memory/memory.jsonl` when it exists. Use a record only for this kind of work. Follow the latest one that worked. A failed record only says not to do it that way. Do not follow a path that broke a stop rule below. The first day has no memory.

The person names the device. If they do not, ask. Do not pick one.

Read the device. If it is missing or not running, write the report and stop. Likes cannot be performed because the device is not running. Do not start it.

See the home screen with the hand's sight. If the Bumble icon is absent, write the report and stop. Likes cannot be performed because Bumble is not installed. Do not install it.

Draw the plan once and keep it for the day:

- A look total from 30 to 60, inclusive.
- A visit count of 3, 4, or 5.
- Split the look total into that many shares. Each share is at least 1. The shares are not all equal.
- A like share of the look total from 15% to 40%, so dislikes stay the majority. Place those likes on different looks. Do not place them on a fixed step.
- Give each visit its own share of looks, and the likes that were placed on those looks. A visit may have no likes.
- Place visit starts across the window, about 10:00–22:00 on the device clock, with unequal gaps. Every planned start is before 22:00.

Read the device clock with a shell that only reads. Do not set the clock.

## Window

The first visit starts as soon as preparation has the People tab on screen. The clock does not hold that visit. It looks through 15 to 20 profiles. `warm.py` then checks the Liked You icon for a red badge, reopens Bumble once when the badge is missing, and stops with `no likes` when nobody is there. Tell the person, and stop the day. Visits after that first one pass `--no-liked-check` and follow the window below.

Before 10:00, a later visit waits on the home screen. Bumble stays closed.

A visit whose planned start is still ahead, and before 22:00, runs at that time.

When the day starts inside the window, a visit whose planned start has already passed does not run. Its looks are a remainder. They are not moved onto a visit that still fits.

If the clock is before 22:00 and every remaining start has already passed, run one share now: the next share that was not a remainder. After 22:00 a new visit does not start.

A visit that has started finishes its share even after 22:00. Then close Bumble and stay on the home screen.

## Pause

Between visits, and while waiting for the window, Bumble is closed and the hand is on the home screen.

Close it with the hand. Leave the app, open Recents, swipe the Bumble card away, and land on the home screen. Do not leave Bumble open. Do not force-stop it from the shell.

The next visit starts by tapping the Bumble icon.

During a pause, do not poll the screen in a tight loop. Wait, then read the clock.

## Visit

Tap the Bumble icon. The account is already signed in.

On a permission prompt:

- Notifications: allow or deny, a new choice each time the prompt appears.
- Location: always allow.
- Contacts: always deny.

Those presses follow the device-hand waits for a permission dialog.

### Hard stop

Stop the day and name the reason when the screen shows any of these:

- the account is logged out
- the account is banned
- Bumble asks the person to stand in a pose, or for a live photo
- Bumble asks for payment

Likes cannot be performed. Do not log in, pass verification, or pay. Do not carry leftover looks.

### Recovery

When a like or a dislike cannot be made and the screen is not a hard stop, make one pass back to the People tab. Leave that screen, move through Bumble, and open Bumble once more if it is not in front. Do not change filters, the account profile, its photos, its bio, or Bumble settings. Discover is not the feed.

If the feed is back, the visit goes on. If the pass ends and the feed is still absent, stop the day and name that screen. Likes cannot be performed.

A second pass is a broken stop rule.

### Sheets

A match sheet, including a prompt to write, is closed. The hand returns to the feed. Send no message.

A sheet for a superswipe, a rose, a compliment, an undo, or a boost is closed. The hand returns to the profile or the feed. Do not use those controls.

### Look

The feed is the People tab. Likes and dislikes happen there. Do not decide on Discover, and do not press Like, Not for me, Send note, or SuperSwipe.

Every like and every dislike follows a look. Do not vote on the first glance. The same person keeps the same name while the card scrolls and while a further photo is open. A vote counts only when that name changes, or a match sheet appears.

Study the profile:

- Pause on the opening photo for a few seconds.
- Scroll down several times. Each scroll has its own length. Pause a few seconds after each one so the next part of the profile is actually seen. A like gets more scrolls than a dislike.
- When a further photo is on screen, a photo that is not the main photo, open it. Tap the left-of-center of that photo, away from SuperSwipe and Send note. Stay on it for a few seconds, then dismiss it. A like tries to open a further photo. If the profile has no further photo, the scrolls are still the look.
- Return toward the top of the card so the vote lands on the upper photo.

Then swipe. A swipe to the right is a like. A swipe to the left is a dislike. The only decisions are those two swipes.

The vote is one fast flick on the upper photo, in physical pixels on the 1440×3120 display. It travels most of the photo's width in about 50–80 ms, with a small vertical drift. It stays off the navigation bar. A new start and a new shape every time. Three shapes changed the person: high and nearly flat, a burst that starts nearer the middle of the photo, and a slight rise. Send it as one `input swipe`. Do not reuse a path.

A slower stroke does not vote. A slow drag opens the fullscreen photo or does nothing. `action.scroll` does not vote. If the flick opens the fullscreen photo, dismiss it and try one different fast shape. If the name does not change, try one different fast shape. Do not keep repeating a miss.

### Counted run

When the person names a count for the run already open, that count replaces the day's 30–60 total. It is one visit of that many looks. Still study each profile. Still keep dislikes in the majority, with the like share about 15–40%, and do not place the likes on a fixed step. If the MCP session is unknown, open a new session on the named device. Do not start the device.

If the feed is still on screen and this visit stops with looks left in its share, those looks move onto a later visit that still fits in the window. They do not pile onto the visit already underway. A hard stop carries nothing.

After the share is done, close Bumble and return to the pause.

## Report

When the day ends, write four counts in the user's language: looks, likes, dislikes, and visits. Do not name profiles. Do not describe photos.

Also name the reason when likes cannot be performed, or when the window closed with a remainder. On a remainder, include how many looks remain.

## After the day

Append one line to `.repeat-memory/memory.jsonl`. `work` is `bumble`. `summary` is the step that worked, or the problem. `outcome` is `worked` or `failed`. Do not store a gesture's coordinates or a secret. Do not commit that file.

A fix for a step this skill missed is a skill change. Propose it and wait. The skill changes only after the person agrees.

## Stop rules

- Do not start, stop, or create the device.
- Do not install Bumble, log in, pass verification, or pay.
- Do not send a message.
- Do not use a superswipe, a rose, a compliment, an undo, or a boost.
- Do not change filters, the profile, its photos, its bio, or settings.
- Do not decide on Discover, or by pressing Like, Not for me, Send note, or SuperSwipe.
- Do not decide before the look: several scrolls, pauses, and a further photo when one is there.
- Do not vote with a slow drag or with `action.scroll`.
- Do not reuse one flick.
- Do not start a visit after about 22:00.
- Do not open Bumble while waiting for the window.
- Do not make a second recovery pass.
- Do not move a remainder onto the visit that still fits.
- Inside Bumble, taps and leaving the app follow the hand. The People scroll and the vote are the fast physical strokes above.
