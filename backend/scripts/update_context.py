#!/usr/bin/env python3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ACTIVE = ROOT / "docs" / "context" / "ACTIVE.md"

SECTIONS = {
    "discuss": ("<!-- DISCUSS_START -->", "<!-- DISCUSS_END -->"),
    "plan": ("<!-- PLAN_START -->", "<!-- PLAN_END -->"),
    "todo": ("<!-- TODO_START -->", "<!-- TODO_END -->"),
    "feedback": ("<!-- FEEDBACK_START -->", "<!-- FEEDBACK_END -->"),
    "summary": ("<!-- SUMMARY_START -->", "<!-- SUMMARY_END -->"),
}

TEMPLATE = "\n- {}\n"


def insert_into_section(text: str, section: str) -> None:
    start, end = SECTIONS[section]
    content = ACTIVE.read_text(encoding="utf-8")
    start_idx = content.find(start)
    end_idx = content.find(end)
    if start_idx == -1 or end_idx == -1 or end_idx < start_idx:
        raise RuntimeError(f"Section markers for '{section}' not found")
    insert_pos = end_idx  # before END marker
    new_content = content[:insert_pos] + TEMPLATE.format(text) + content[insert_pos:]
    ACTIVE.write_text(new_content, encoding="utf-8")


def main():
    if len(sys.argv) < 3:
        print("Usage: update_context.py <section: discuss|plan|todo|feedback|summary> <text>")
        sys.exit(1)
    section = sys.argv[1].strip().lower()
    if section not in SECTIONS:
        print(f"Invalid section: {section}")
        sys.exit(1)
    text = " ".join(sys.argv[2:]).strip()
    if not ACTIVE.exists():
        print(f"Active context file not found: {ACTIVE}")
        sys.exit(1)
    insert_into_section(text, section)
    print(f"Updated {section}")


if __name__ == "__main__":
    main() 