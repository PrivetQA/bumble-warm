#!/usr/bin/env python3
"""Print one Bumble preparation plan. It does not touch a device or a network."""

from __future__ import annotations

import json
import random
import sys

KIDS_PLAN = ("Don't want kids", "Open to kids", "Want kids", "Not sure")
RELIGION = (
    ("Agnostic", 30),
    ("Atheist", 35),
    ("Catholic", 10),
    ("Christian", 25),
)
POLITICS = ("Apolitical", "Moderate", "Liberal", "Left", "Right")


def religion(rng: random.Random) -> str:
    names, weights = zip(*RELIGION)
    return rng.choices(list(names), weights=list(weights), k=1)[0]


def plan(rng: random.Random | None = None) -> dict:
    rng = rng or random.SystemRandom()
    looks = rng.randint(15, 20)
    cap = (looks - 1) // 2
    lo = min(cap, max(0, round(looks * 0.15)))
    hi = min(cap, max(lo, int(looks * 0.40)))
    like_count = rng.randint(lo, hi) if hi else 0
    return {
        "gender": "Woman",
        "show": "Men",
        "location": "While using the app",
        "notifications": "Allow" if rng.random() < 0.8 else "Don't allow",
        "hoping": 2,
        "height_cm": rng.randint(156, 186),
        "interests": 5,
        "lifestyle": 2,
        "kids": ["Don't have kids", rng.choice(KIDS_PLAN)],
        "religion": religion(rng),
        "politics": rng.choice(POLITICS),
        "prompts": rng.randint(1, 3),
        "photos": {"skip_folder_under": 4, "upload_at_most": 6},
        "first_visit_looks": looks,
        "first_visit_likes": like_count,
    }


def main() -> None:
    sys.stdout.write(json.dumps(plan(), indent=2) + "\n")


if __name__ == "__main__":
    main()
