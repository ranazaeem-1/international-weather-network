"""Carver's episode design rotation. Run this file to find the next assignment."""
import re
from pathlib import Path


# Order is the editorial rotation in workflow.md. Each sequence uses the
# existing Desk Window effects and gives the episode its own movement rhythm.
DESIGNS = (
    ("Forecast clock", ("slide", "panel", "rise", "slide")),
    ("Field report", ("rise", "panel", "rise", "doors")),
    ("Route briefing", ("slide", "doors", "panel", "slide")),
    ("The deciding number", ("blinds", "panel", "blinds", "rise")),
    ("Two places", ("doors", "slide", "doors", "panel")),
    ("Forecast update", ("radar", "rise", "radar", "panel")),
)


def episode_design(number):
    if type(number) is not int or number < 1:
        raise ValueError("design_number must be a positive integer")
    return DESIGNS[(number - 1) % len(DESIGNS)]


def next_number(episodes):
    used = []
    for script in episodes.glob("*/script/script.md"):
        text = script.read_text(encoding="utf-8-sig")
        header = re.match(r"\A---[^\S\n]*\n(.*?)\n---(?:\n|$)", text, re.S)
        if header:
            match = re.search(r"^design_number:[ \t]*(\d+)[ \t]*(?:#.*)?$", header[1], re.M)
            if match:
                used.append(int(match[1]))
    return max(used, default=0) + 1


if __name__ == "__main__":
    number = next_number(Path(__file__).resolve().parents[1] / "episodes")
    print(f"design_number: {number}  # {episode_design(number)[0]}")
