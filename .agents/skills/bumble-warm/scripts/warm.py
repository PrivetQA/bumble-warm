#!/usr/bin/env python3
"""One Bumble People visit on a named Telephort device.

The account is already signed in. The device is already running.
This file is the worked example of a look:

1. Pause on the opening photo.
2. Scroll down several times, a different length each time, and pause.
   A like scrolls more than a dislike.
3. If a further photo is on screen (not the main photo), open it left of
   center, away from SuperSwipe, look, then dismiss it.
4. Return toward the top of the card.
5. Vote with one fast flick on the upper photo. Right likes, left dislikes.
   The flick travels most of the photo width in about 50-80 ms, with a small
   vertical drift. The shape is high, burst, or rise, and it is never reused.
   A slower drag does not vote.

Coordinates below are for a 1440x3120 display and are scaled to `wm size`.
"""

import argparse
import base64
import json
import random
import re
import subprocess
import sys
import time
from xml.etree import ElementTree as ET

POSE = (
    "strike a pose",
    "copy this pose",
    "copy the pose",
    "hold still",
    "match this pose",
    "take a live photo",
    "live photo of you",
)
OFFER = ("let's get verified", "lets get verified", "verified members")
ASK_MCP = (
    "Ask the person for MCP access to this device. "
    "The script cannot run until that MCP server lists it. "
    "Do not pick another device."
)

REF_W, REF_H = 1440, 3120


def load_server(path, name):
    cfg = json.load(open(path))
    servers = cfg.get("mcpServers") or {}
    if name not in servers:
        raise SystemExit(f"no MCP server {name}")
    entry = servers[name]
    token = (entry.get("headers") or {}).get("Authorization") or ""
    if not token:
        raise SystemExit(f"MCP server {name} has no Authorization header")
    url = entry.get("url") or "https://demo.telephort.app/api/mcp"
    return url, token


class Visit:
    def __init__(self, url, token, rng):
        self.url = url
        self.token = token
        self.rng = rng
        self.sid = ""
        self.used = set()
        self.sx = 1.0
        self.sy = 1.0
        self.width = REF_W
        self.height = REF_H
        self.recovered = False

    def call(self, name, args, timeout=30):
        body = json.dumps(
            {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": args}}
        )
        proc = subprocess.run(
            [
                "curl", "--max-time", str(timeout), "-sS", "-X", "POST", self.url,
                "-H", f"Authorization: {self.token}",
                "-H", "Content-Type: application/json",
                "-H", "Accept: application/json, text/event-stream",
                "-H", "MCP-Protocol-Version: 2024-11-05",
                "-d", body,
            ],
            capture_output=True, text=True,
        )
        raw = proc.stdout
        i = raw.find("data: ")
        if i < 0:
            raise RuntimeError(f"no sse from {name}")
        obj = json.loads(raw[i + 6:].splitlines()[0])
        if "error" in obj:
            message = obj["error"].get("message") or "mcp error"
            raise RuntimeError(message[:300])
        return json.loads(obj["result"]["content"][0]["text"])

    def shell(self, cmd, timeout_ms=8000):
        return self.call("adb.shell", {"session_id": self.sid, "command": cmd, "timeout_ms": timeout_ms})

    def tree(self):
        return ET.fromstring(self.call("ui.get_uiautomator_xml", {"session_id": self.sid})["xml"])

    def open_session(self, device_id):
        data = self.call("session.open", {"device_id": device_id}, timeout=40)
        self.sid = data["session_id"]
        self.read_size()

    def read_size(self):
        out = (self.shell("wm size").get("output") or "")
        match = re.search(r"Physical size:\s*(\d+)x(\d+)", out)
        if not match:
            return
        self.width, self.height = int(match.group(1)), int(match.group(2))
        self.sx = self.width / REF_W
        self.sy = self.height / REF_H

    def px(self, x, y):
        return int(round(x * self.sx)), int(round(y * self.sy))

    def parse(self, bounds):
        a, c = bounds.split("][")
        x1, y1 = map(int, a.strip("[]").split(","))
        x2, y2 = map(int, c.strip("[]").split(","))
        return x1, y1, x2, y2

    def read(self):
        labels = []
        photo = ""
        name = ""
        close = None
        dismiss = None
        extras = []
        people_tab = None
        bumble = None
        card = None
        liked = None
        header = ""
        confirm = None
        yes_box = None
        for node in self.tree().iter("node"):
            bounds = node.attrib.get("bounds", "")
            if "[-" in bounds or bounds.count("[") < 2:
                continue
            try:
                x1, y1, x2, y2 = self.parse(bounds)
            except ValueError:
                continue
            if x1 > self.width + 40:
                continue
            text = (node.attrib.get("text") or "").strip()
            desc = (node.attrib.get("content-desc") or "").strip()
            label = text or desc
            if label:
                labels.append(label)
            if "main photo" in desc and not photo:
                photo = desc
            parts = text.rsplit(", ", 1)
            if name == "" and len(parts) == 2 and parts[1].isdigit() and len(text) < 28 and x1 < self.width * 0.7 and y1 < self.height * 0.85:
                name = text
            low = label.lower()
            if confirm is None and low == "not interested":
                confirm = (x1, y1, x2, y2)
            if yes_box is None and low == "yes":
                yes_box = (x1, y1, x2, y2)
            if close is None and low in ("close", "закрыть"):
                close = ((x1 + x2) // 2, (y1 + y2) // 2)
            if dismiss is None and "dismiss" in low:
                dismiss = ((x1 + x2) // 2, (y1 + y2) // 2)
            if desc and "photo" in desc.lower() and "main photo" not in desc.lower():
                if (y2 - y1) > 420 * self.sy and y1 < self.height * 0.8 and y2 > self.height * 0.2:
                    extras.append((x1, y1, x2, y2, desc))
            if low == "people" and y1 > self.height * 0.8 and people_tab is None:
                people_tab = ((x1 + x2) // 2, (y1 + y2) // 2)
            if low == "liked you" and y1 > self.height * 0.75 and liked is None:
                liked = (x1, y1, x2, y2)
            if low == "bumble" and bumble is None and (y2 - y1) < 700 and y1 < self.height * 0.7:
                bumble = (x1, y1, x2, y2)
            if card is None and "bumble" in low and (y2 - y1) > self.height * 0.45:
                card = (x1, y1, x2, y2)
            if low in ("people", "discover", "liked you", "chats", "profile") and y1 < self.height * 0.15 and not header:
                header = low
        person = ""
        for src in [photo, *[item[4] for item in extras]]:
            match = re.match(r"(.+?)'s (main )?photo", src, re.I)
            if match:
                person = match.group(1)
                break
        if not person and name:
            person = name.split(",")[0].strip()
        blob = " | ".join(labels).lower()
        pose = any(s in blob for s in POSE)
        offer = any(s in blob for s in OFFER) and (close or dismiss) and not pose
        if "what a match" in blob or "make your move" in blob:
            kind = "match"
        elif "fullscreen photo" in blob or "double tap to dismiss" in blob:
            kind = "photo"
        elif pose or any(s in blob for s in ("verify your", "verification", "banned", "suspended", "log in", "sign in", "add a card", "payment method")):
            kind = "hard"
        elif offer:
            kind = "offer"
        elif "not interested?" in blob and confirm:
            kind = "confirm"
        elif "interested?" in blob and "not interested?" not in blob and yes_box:
            kind = "confirm"
            confirm = yes_box
        elif "little glitch" in blob or "restarting the app" in blob:
            kind = "glitch"
        elif photo or header == "people":
            kind = "feed"
        elif header == "liked you":
            kind = "liked"
        else:
            kind = "other"
        reason = ""
        if kind == "hard":
            reason = "a pose check is on screen" if pose else hard_reason(blob)
        return {
            "kind": kind, "person": person, "close": close, "dismiss": dismiss,
            "extras": extras, "people_tab": people_tab, "bumble": bumble,
            "card": card, "liked": liked, "labels": labels, "blob": blob,
            "reason": reason, "confirm": confirm,
        }

    def confirm_pass(self, state):
        box = state.get("confirm")
        if not box:
            return state
        x1, y1, x2, y2 = box
        if x2 <= x1 or y2 <= y1 or y1 >= 3070:
            return state
        x = self.rng.randint(x1, x2 - 1)
        y = self.rng.randint(y1, min(y2, 3070) - 1)
        print("YES" if "interested?" in (state.get("blob") or "") and "not interested?" not in (state.get("blob") or "") else "NOT INTERESTED", flush=True)
        self.tap(x, y)
        time.sleep(self.rng.uniform(0.9, 1.6))
        return self.read()

    def tap(self, x, y):
        self.shell(f"input tap {int(x)} {int(y)}")

    def gesture(self, x1, y1, x2, y2, dur):
        a, b = self.px(x1, y1)
        c, d = self.px(x2, y2)
        key = (a, b, c, d, int(dur))
        if key in self.used:
            return None
        if abs(c - a) < int(self.width * 0.12) and abs(d - b) < int(self.height * 0.12):
            return None
        self.used.add(key)
        self.shell(f"input swipe {a} {b} {c} {d} {int(dur)}")
        return key

    def scroll_down(self):
        for _ in range(8):
            x = self.rng.randint(520, 860)
            y1 = self.rng.randint(1750, 2200)
            dist = self.rng.randint(700, 1150)
            y2 = max(480, y1 - dist)
            key = self.gesture(x, y1, x + self.rng.randint(-28, 28), y2, self.rng.randint(280, 460))
            if key:
                return key
        raise RuntimeError("no new scroll")

    def scroll_up(self):
        for _ in range(8):
            x = self.rng.randint(540, 820)
            y1 = self.rng.randint(700, 1100)
            y2 = self.rng.randint(1750, 2200)
            key = self.gesture(x, y1, x + self.rng.randint(-24, 24), y2, self.rng.randint(240, 380))
            if key:
                return key
        raise RuntimeError("no new scroll up")

    def close_sheet(self, state):
        if state["close"]:
            self.tap(*state["close"])
        elif state["dismiss"]:
            self.tap(*state["dismiss"])
        else:
            x, y = self.px(1307, 196)
            self.tap(x, y)
        time.sleep(0.9)

    def open_extra(self, state):
        if not state["extras"]:
            return False
        x1, y1, x2, y2, _desc = state["extras"][0]
        x = x1 + int((x2 - x1) * self.rng.uniform(0.28, 0.48))
        y = y1 + int((y2 - y1) * self.rng.uniform(0.25, 0.45))
        y = min(y, int(self.height * 0.74))
        self.tap(x, y)
        time.sleep(0.8)
        now = self.read()
        if now["kind"] != "photo":
            print("photo tap missed", now["kind"], flush=True)
            if now["kind"] in ("match", "other") and (now["close"] or now["dismiss"]):
                self.close_sheet(now)
            return False
        dwell = self.rng.uniform(3.2, 6.0)
        print(f"opened photo dwell {dwell:.1f}s", flush=True)
        time.sleep(dwell)
        now = self.read()
        if now["kind"] == "photo":
            self.close_sheet(now)
        time.sleep(self.rng.uniform(0.8, 1.6))
        return True

    def study(self, want_like):
        pause = self.rng.uniform(2.4, 4.2)
        print(f"look pause {pause:.1f}s", flush=True)
        time.sleep(pause)
        scrolls = self.rng.randint(4, 5) if want_like else self.rng.randint(3, 4)
        opened = 0
        goal = 2 if want_like else 1
        seen = set()
        for n in range(scrolls):
            self.scroll_down()
            hold = self.rng.uniform(2.6, 5.0) if want_like else self.rng.uniform(2.0, 4.4)
            print(f"scrolled {n + 1}/{scrolls} hold {hold:.1f}s", flush=True)
            time.sleep(hold)
            state = self.read()
            if state["kind"] != "feed":
                return state
            fresh = [item for item in state["extras"] if item[4] not in seen]
            if fresh and opened < goal:
                seen.add(fresh[0][4])
                state["extras"] = fresh
                if self.open_extra(state):
                    opened += 1
                    if opened < goal:
                        self.scroll_down()
                        time.sleep(self.rng.uniform(1.6, 2.8))
        print(f"photos opened {opened}", flush=True)
        for _ in range(3):
            self.scroll_up()
            time.sleep(0.45)
        time.sleep(self.rng.uniform(1.2, 2.4))
        return self.read()

    def flick(self, direction, style):
        def high():
            y = self.rng.randint(440, 560)
            dy = self.rng.randint(-18, 18)
            dur = self.rng.randint(50, 58)
            if direction < 0:
                return self.rng.randint(1060, 1290), y, self.rng.randint(80, 230), y + dy, dur
            return self.rng.randint(80, 240), y, self.rng.randint(1140, 1320), y + dy, dur

        def burst():
            y = self.rng.randint(520, 700)
            dy = self.rng.randint(-30, 36)
            dur = self.rng.randint(54, 66)
            if direction < 0:
                return self.rng.randint(780, 1040), y, self.rng.randint(60, 190), y + dy, dur
            return self.rng.randint(160, 400), y, self.rng.randint(1160, 1340), y + dy, dur

        def rise():
            y = self.rng.randint(480, 640)
            dy = -self.rng.randint(20, 55)
            dur = self.rng.randint(52, 64)
            if direction < 0:
                return self.rng.randint(1000, 1260), y, self.rng.randint(100, 260), y + dy, dur
            return self.rng.randint(100, 280), y, self.rng.randint(1120, 1310), y + dy, dur

        builder = {"high": high, "burst": burst, "rise": rise}[style]
        for _ in range(10):
            x1, y1, x2, y2, dur = builder()
            if abs(x2 - x1) < 820:
                continue
            if self.gesture(x1, y1, x2, y2, dur):
                return style
        raise RuntimeError("no new flick")

    def glyph(self, box):
        x1, y1, x2, y2 = box
        return (x1 + x2) // 2, y1 + int((y2 - y1) * 0.40)

    def dismiss_offer(self, state):
        if state.get("kind") != "offer":
            return state
        print("close verify offer", flush=True)
        self.close_sheet(state)
        return self.read()

    def ensure_feed(self, state):
        state = self.dismiss_offer(state)
        if state["kind"] == "feed":
            return state
        if state["kind"] in ("match", "photo"):
            self.close_sheet(state)
            return self.dismiss_offer(self.read())
        if self.recovered:
            return state
        self.recovered = True
        print("recover", state["kind"], flush=True)
        if state["bumble"]:
            self.tap(*self.glyph(state["bumble"]))
            time.sleep(1.4)
            state = self.read()
            if state["kind"] == "feed":
                return state
        if state["people_tab"]:
            self.tap(*state["people_tab"])
        else:
            x, y = self.px(720, 2850)
            self.tap(x, y)
        time.sleep(1.0)
        return self.dismiss_offer(self.read())

    def red_badge(self, box):
        try:
            self.shell("screencap /data/local/tmp/badge.raw", timeout_ms=40000)
            header = (self.shell("od -An -tu4 -N12 /data/local/tmp/badge.raw").get("output") or "")
            nums = [int(part) for part in header.split()]
            if len(nums) < 2:
                return -1
            width = nums[0]
            if not box:
                box = (int(width * 0.62), int(self.height * 0.86), int(width * 0.80), int(self.height * 0.95))
            x1, y1, x2, y2 = box
            x1, y1 = max(0, x1 - 8), max(0, y1 - 8)
            x2 = min(width - 1, x2 + 8)
            y2 = min(self.height - 1, y2 + 8)
            row = width * 4
            start = 12 + y1 * row
            count = max(row, (y2 - y1) * row)
            raw = self.shell(
                f"dd if=/data/local/tmp/badge.raw bs=1 skip={start} count={count} status=none | base64",
                timeout_ms=40000,
            )
            blob = "".join((raw.get("output") or "").split())
            buf = base64.b64decode(blob)
        except Exception as exc:
            print("badge pixels unavailable", type(exc).__name__, flush=True)
            return -1
        if len(buf) < row:
            return -1
        return count_reds(buf, width, x1, x2)

    def close_bumble(self):
        self.tap(*self.px(self.rng.randint(1120, 1300), self.rng.randint(2994, 3064)))
        time.sleep(1.1)
        state = self.read()
        card = state.get("card")
        if card:
            x1, y1, x2, y2 = card
            sx = (x1 + x2) // 2 + self.rng.randint(-40, 40)
            sy = y1 + (y2 - y1) // 2
            dur = self.rng.randint(160, 210)
            self.shell(
                f"input swipe {sx} {sy} {sx + self.rng.randint(-15, 15)} {max(160, sy - 1400)} {dur}"
            )
            time.sleep(0.8)
        self.tap(*self.px(self.rng.randint(680, 800), self.rng.randint(2998, 3064)))
        time.sleep(0.9)

    def open_bumble(self):
        state = self.read()
        if not state.get("bumble"):
            return state
        self.tap(*self.glyph(state["bumble"]))
        time.sleep(1.4)
        return self.dismiss_offer(self.read())

    def likes_present(self, state, reds):
        if reds >= 8:
            return True
        if not state.get("liked"):
            return False
        x1, y1, x2, y2 = state["liked"]
        self.tap((x1 + x2) // 2, (y1 + y2) // 2)
        time.sleep(1.4)
        tab = self.read()
        blob = tab.get("blob") or ""
        if any(s in blob for s in ("no one", "no likes yet", "check back later", "when someone likes")):
            print("EMPTY_TAB", flush=True)
            return False
        names = [lab for lab in tab.get("labels") or [] if re.search(r", \d+$", lab)]
        print("LIKED_TAB", tab["kind"], "people", len(names), flush=True)
        return bool(names)

    def check_likes(self):
        state = self.dismiss_offer(self.read())
        if state["kind"] != "feed" and state.get("people_tab"):
            self.tap(*state["people_tab"])
            time.sleep(1.0)
            state = self.read()
        reds = self.red_badge(state.get("liked"))
        print("BADGE", reds, flush=True)
        if reds >= 8:
            self.close_bumble()
            return True
        print("reopen", flush=True)
        self.close_bumble()
        time.sleep(1.2)
        state = self.dismiss_offer(self.open_bumble())
        time.sleep(1.4)
        reds = self.red_badge(state.get("liked"))
        print("BADGE2", reds, flush=True)
        if self.likes_present(state, reds):
            self.close_bumble()
            return True
        self.close_bumble()
        print("NO_LIKES", flush=True)
        return False


def count_reds(buf, width, x1, x2, step=2):
    reds = 0
    row = width * 4
    rows = len(buf) // row if row else 0
    for y in range(0, rows, step):
        for x in range(x1, x2, step):
            i = y * row + x * 4
            if i + 2 >= len(buf):
                continue
            r, g, b = buf[i], buf[i + 1], buf[i + 2]
            if r > 175 and g < 95 and b < 110 and r > g + 70:
                reds += 1
    return reds


def hard_reason(blob):
    cleaned = blob
    for phrase in OFFER:
        cleaned = cleaned.replace(phrase, " ")
    for label, needle in (
        ("verification", "verification"),
        ("verification", "verify your"),
        ("banned", "banned"),
        ("banned", "suspended"),
        ("logged out", "log in"),
        ("logged out", "sign in"),
        ("payment", "payment"),
        ("payment", "add a card"),
    ):
        if needle in cleaned:
            return label
    return "likes cannot be performed"


def find_device(visit, query):
    data = visit.call("device.list", {})
    items = data.get("devices") or data.get("items") or data
    if isinstance(items, dict):
        items = items.get("devices") or items.get("items") or []
    if not isinstance(items, list):
        raise SystemExit(ASK_MCP)
    query_l = query.lower()
    hits = []
    for device in items:
        if not isinstance(device, dict):
            continue
        name = device.get("name") or ""
        did = device.get("id") or ""
        if query_l == did.lower() or query_l in name.lower():
            hits.append(device)
    if len(hits) != 1:
        raise SystemExit(f"{ASK_MCP} device match {len(hits)}")
    device = hits[0]
    if device.get("status") != "running":
        raise SystemExit("likes cannot be performed because the device is not running")
    return device["id"]


def like_slots(n, rng):
    if n <= 1:
        return set()
    cap = (n - 1) // 2
    lo = min(cap, max(0, round(n * 0.15)))
    hi = min(cap, max(lo, int(n * 0.40)))
    if hi < lo or hi == 0:
        return set()
    k = rng.randint(lo, hi)
    picks = []
    for _ in range(40):
        picks = sorted(rng.sample(range(n), k))
        steps = [picks[i + 1] - picks[i] for i in range(k - 1)]
        if k < 3 or len(set(steps)) > 1:
            break
    return set(picks)


def report(looks, likes, dislikes, visits, reason="", **extra):
    payload = {"looks": looks, "likes": likes, "dislikes": dislikes, "visits": visits}
    if reason:
        payload["reason"] = reason
    for key, value in extra.items():
        if value is not None:
            payload[key] = value
    print(json.dumps(payload), flush=True)


def main():
    parser = argparse.ArgumentParser(description="Warm one Bumble People visit")
    parser.add_argument("--mcp", required=True, help="path to mcp.json")
    parser.add_argument("--server", required=True, help="mcpServers key for this team")
    parser.add_argument("--device", required=True, help="device name or id")
    parser.add_argument("--looks", type=int, required=True, help="how many profiles this visit studies")
    parser.add_argument("--no-liked-check", action="store_true", help="later visit: do not stop the day on Liked You")
    args = parser.parse_args()
    if args.looks < 1:
        raise SystemExit("--looks must be at least 1")

    url, token = load_server(args.mcp, args.server)
    rng = random.SystemRandom()
    visit = Visit(url, token, rng)
    try:
        device_id = find_device(visit, args.device)
    except RuntimeError as exc:
        raise SystemExit(f"{ASK_MCP} {exc}")
    visit.open_session(device_id)

    likes_at = like_slots(args.looks, rng)
    looks = likes = dislikes = 0
    styles = ["high", "burst", "rise"]
    state = visit.ensure_feed(visit.read())
    if state["kind"] == "hard":
        report(0, 0, 0, 1, state["reason"])
        return 2
    if state["kind"] != "feed":
        report(0, 0, 0, 1, "the People tab is not on screen")
        return 2

    for i in range(args.looks):
        want_like = i in likes_at
        direction = 1 if want_like else -1
        state = visit.ensure_feed(visit.read())
        if state["kind"] == "confirm":
            state = visit.ensure_feed(visit.confirm_pass(state))
        if state["kind"] == "hard":
            print("HARD", state["reason"], flush=True)
            report(looks, likes, dislikes, 1, state["reason"])
            return 2
        if state["kind"] != "feed":
            print("STOP no feed", flush=True)
            report(looks, likes, dislikes, 1, "the People tab is not on screen")
            return 2
        if not state["person"]:
            visit.scroll_up()
            time.sleep(0.6)
            state = visit.read()
        ident = state["person"]
        if not ident:
            print("STOP no profile", flush=True)
            report(looks, likes, dislikes, 1, "the profile name is not on screen")
            return 2
        print(f"study {i + 1} {'like' if want_like else 'dislike'}", flush=True)
        after = visit.dismiss_offer(visit.study(want_like))
        if after["kind"] == "hard":
            print("HARD", after["reason"], flush=True)
            report(looks, likes, dislikes, 1, after["reason"])
            return 2
        if after["kind"] in ("match", "photo"):
            visit.close_sheet(after)
        voted = False
        order = [styles[i % 3], styles[(i + 1) % 3], "high"]
        for attempt, style in enumerate(order):
            visit.flick(direction, style)
            time.sleep(1.15)
            now = visit.dismiss_offer(visit.read())
            if now["kind"] == "confirm":
                now = visit.dismiss_offer(visit.confirm_pass(now))
            if now["kind"] == "hard":
                print("HARD", now["reason"], flush=True)
                report(looks, likes, dislikes, 1, now["reason"])
                return 2
            if now["kind"] == "match":
                likes += 1
                looks += 1
                visit.close_sheet(now)
                print(f"{looks} like style={style} match", flush=True)
                voted = True
                break
            if now["kind"] == "photo":
                visit.close_sheet(now)
                now = visit.read()
            if now["person"] and now["person"] != ident:
                looks += 1
                if direction > 0:
                    likes += 1
                    label = "like"
                else:
                    dislikes += 1
                    label = "dislike"
                print(f"{looks} {label} style={style}", flush=True)
                voted = True
                break
            print(f"miss try {attempt} {style}", flush=True)
        if not voted:
            print("STOP gesture failed", flush=True)
            report(looks, likes, dislikes, 1, "the flick did not change the profile")
            return 2
        time.sleep(rng.uniform(0.8, 1.6))

    if 15 <= args.looks <= 20 and not args.no_liked_check:
        badge = visit.check_likes()
        if not badge:
            report(looks, likes, dislikes, 1, "no likes", badge=False)
            return 2
        report(looks, likes, dislikes, 1, badge=True)
        return 0

    report(looks, likes, dislikes, 1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
