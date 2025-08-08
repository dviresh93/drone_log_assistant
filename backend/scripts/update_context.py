#!/usr/bin/env python3
import sys
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ACTIVE = ROOT / "docs" / "context" / "ACTIVE.md"

SECTION_MARKERS = {
    "discuss": ("<!-- DISCUSS_START -->", "<!-- DISCUSS_END -->"),
    "plan": ("<!-- PLAN_START -->", "<!-- PLAN_END -->"),
    "todo": ("<!-- TODO_START -->", "<!-- TODO_END -->"),
    "feedback": ("<!-- FEEDBACK_START -->", "<!-- FEEDBACK_END -->"),
    "summary": ("<!-- SUMMARY_START -->", "<!-- SUMMARY_END -->"),
}

SPLIT_FILES = {
    "discuss": ROOT / "discussion.md",
    "plan": ROOT / "plan.md",
    "todo": ROOT / "todo.md",
    "feedback": ROOT / "feedback.md",
    "issues": ROOT / "issues.md",
    "summary": ROOT / "summary.md",
}

BULLET = "\n- {}\n"


def update_active(section: str, text: str) -> None:
    if section not in SECTION_MARKERS:
        # Silently ignore if section unsupported by ACTIVE.md (e.g., issues)
        return
    if not ACTIVE.exists():
        raise RuntimeError(f"Active context file not found: {ACTIVE}")
    start, end = SECTION_MARKERS[section]
    content = ACTIVE.read_text(encoding="utf-8")
    start_idx = content.find(start)
    end_idx = content.find(end)
    if start_idx == -1 or end_idx == -1 or end_idx < start_idx:
        raise RuntimeError(f"Section markers for '{section}' not found in ACTIVE.md")
    insert_pos = end_idx
    new_content = content[:insert_pos] + BULLET.format(text) + content[insert_pos:]
    ACTIVE.write_text(new_content, encoding="utf-8")


def update_split(section: str, text: str) -> None:
    if section not in SPLIT_FILES:
        # Map common alias: 'issue' -> 'issues'
        if section == "issue":
            section = "issues"
        else:
            raise RuntimeError(f"Unsupported section for split files: {section}")
    path = SPLIT_FILES[section]
    if not path.exists():
        # Create with a simple header
        header = f"# {section.capitalize()}\n"
        path.write_text(header, encoding="utf-8")
    with path.open("a", encoding="utf-8") as f:
        f.write(BULLET.format(text))


def main():
    parser = argparse.ArgumentParser(description="Update project context")
    parser.add_argument("section", help="discuss|plan|todo|feedback|summary|issues")
    parser.add_argument("text", nargs=argparse.REMAINDER, help="text to append")
    parser.add_argument("--target", choices=["active", "split", "both"], default="both")
    args = parser.parse_args()

    section = args.section.strip().lower()
    text = " ".join(args.text).strip()
    if not text:
        print("No text provided")
        sys.exit(1)

    try:
        if args.target in ("active", "both"):
            update_active(section, text)
        if args.target in ("split", "both"):
            update_split(section, text)
        print(f"Updated {args.target} -> {section}")
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main() 