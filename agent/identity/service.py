"""Load Agent-0001's canonical identity documents."""
import json
from pathlib import Path
from typing import Any

IDENTITY_DIR = Path(__file__).resolve().parent


def load_profile() -> dict[str, Any]:
    path = IDENTITY_DIR / "profile.json"
    with path.open("r", encoding="utf-8-sig") as handle:
        profile = json.load(handle)
    required = {"agent_id", "display_name", "role", "organization"}
    missing = required.difference(profile)
    if missing:
        raise ValueError(f"Agent profile is missing required fields: {', '.join(sorted(missing))}")
    return profile


def load_identity_prompt() -> str:
    sections: list[str] = []
    for filename, heading in (("mission.md", "MISSION"), ("operating_rules.md", "OPERATING RULES")):
        path = IDENTITY_DIR / filename
        if path.exists():
            sections.append(f"## {heading}\n{path.read_text(encoding='utf-8').strip()}")
    return "\n\n".join(sections)
