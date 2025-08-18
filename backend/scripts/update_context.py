#!/usr/bin/env python3
"""
Context Update Tool - Updates centralized context files

PURPOSE: Programmatically update context files from command line or scripts
USAGE: python update_context.py <section> <text> [--target active|split|both]
EXAMPLES: 
  python update_context.py discuss "Fixed bug in chat interface"
  python update_context.py todo "Add parameter validation" --target split
"""
import sys
import argparse
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parents[2]

# Centralized context file locations
ACTIVE = ROOT / "docs" / "context" / "ACTIVE.md"
CONTEXT_INDEX = ROOT / "docs" / "context" / "CONTEXT_INDEX.md"

SECTION_MARKERS = {
    "discuss": ("<!-- DISCUSS_START -->", "<!-- DISCUSS_END -->"),
    "plan": ("<!-- PLAN_START -->", "<!-- PLAN_END -->"),
    "todo": ("<!-- TODO_START -->", "<!-- TODO_END -->"),
    "feedback": ("<!-- FEEDBACK_START -->", "<!-- FEEDBACK_END -->"),
    "summary": ("<!-- SUMMARY_START -->", "<!-- SUMMARY_END -->"),
}

# Updated to use centralized context structure
SPLIT_FILES = {
    "discuss": ROOT / "docs" / "llm-context" / "discussion.md",  # Archive location
    "plan": ROOT / "docs" / "llm-context" / "plan.md",          # Archive location
    "todo": ROOT / "todo.md",                                   # Root level for easy access
    "feedback": ROOT / "docs" / "llm-context" / "feedback.md",  # Archive location
    "issues": ROOT / "issues.md",                               # Root level for easy access
    "summary": ROOT / "summary.md",                             # Root level for easy access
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
        # Create with appropriate header based on file location
        if "llm-context" in str(path):
            header = f"# {section.capitalize()}\n\n**PURPOSE**: [ARCHIVED] Content moved from active development\n**STATUS**: Archive - Read only\n\n"
        else:
            header = f"# {section.capitalize()}\n\n"
        path.write_text(header, encoding="utf-8")
    with path.open("a", encoding="utf-8") as f:
        f.write(BULLET.format(text))

def update_active_timestamp() -> None:
    """Update the Last Updated timestamp in ACTIVE.md"""
    if not ACTIVE.exists():
        return
    content = ACTIVE.read_text(encoding="utf-8")
    # Look for the timestamp line and update it
    lines = content.split('\n')
    for i, line in enumerate(lines):
        if line.startswith('*Last Updated:'):
            lines[i] = f"*Last Updated: {datetime.now().strftime('%B %Y')}*"
            break
    ACTIVE.write_text('\n'.join(lines), encoding="utf-8")

def show_usage_help():
    """Show helpful usage information"""
    print("""
Context Update Tool - Centralized Context Management

USAGE:
  python backend/scripts/update_context.py <section> <text> [--target active|split|both]

SECTIONS:
  discuss   - Add to discussions (ACTIVE.md or archive)
  plan      - Add to planning (ACTIVE.md or archive) 
  todo      - Add to TODO items (ACTIVE.md or todo.md)
  feedback  - Add to feedback (ACTIVE.md or archive)
  summary   - Add to summary (ACTIVE.md or summary.md)
  issues    - Add to issues (issues.md only)

TARGETS:
  active    - Update only ACTIVE.md (for current development)
  split     - Update only individual files (for archiving)
  both      - Update both (default)

EXAMPLES:
  # Add to active discussion
  python backend/scripts/update_context.py discuss "Fixed SSE parsing bug in ChatInterface.js"
  
  # Add TODO item to both active and todo.md
  python backend/scripts/update_context.py todo "Implement parameter validation in LogExpert"
  
  # Archive completed item to split files only
  python backend/scripts/update_context.py feedback "Code review completed successfully" --target split

CENTRALIZED STRUCTURE:
  Active Development:   docs/context/ACTIVE.md
  Task Management:      todo.md, issues.md, summary.md  
  Archive:              docs/llm-context/*.md
  Index:                docs/context/CONTEXT_INDEX.md
""")

def validate_files():
    """Validate that required context files exist"""
    if not ACTIVE.exists():
        raise RuntimeError(f"ACTIVE.md not found at: {ACTIVE}")
    if not CONTEXT_INDEX.exists():
        raise RuntimeError(f"CONTEXT_INDEX.md not found at: {CONTEXT_INDEX}")
    return True


def main():
    parser = argparse.ArgumentParser(description="Update centralized project context files")
    parser.add_argument("section", nargs='?', help="discuss|plan|todo|feedback|summary|issues")
    parser.add_argument("text", nargs=argparse.REMAINDER, help="text to append")
    parser.add_argument("--target", choices=["active", "split", "both"], default="both")
    parser.add_argument("--help-usage", action="store_true", help="Show detailed usage help")
    args = parser.parse_args()

    # Show usage help if requested or no section provided
    if args.help_usage or not args.section:
        show_usage_help()
        sys.exit(0)

    section = args.section.strip().lower()
    text = " ".join(args.text).strip()
    if not text:
        print("No text provided")
        show_usage_help()
        sys.exit(1)

    try:
        # Validate that context files exist
        validate_files()
        
        # Update files
        if args.target in ("active", "both"):
            update_active(section, text)
            update_active_timestamp()  # Update timestamp when ACTIVE.md is modified
        if args.target in ("split", "both"):
            update_split(section, text)
            
        print(f"✅ Successfully updated {args.target} -> {section}")
        print(f"📝 Added: {text}")
        
        # Show what files were updated
        files_updated = []
        if args.target in ("active", "both"):
            files_updated.append("docs/context/ACTIVE.md")
        if args.target in ("split", "both") and section in SPLIT_FILES:
            files_updated.append(str(SPLIT_FILES[section].relative_to(ROOT)))
        
        if files_updated:
            print(f"📁 Files updated: {', '.join(files_updated)}")
            
    except Exception as e:
        print(f"❌ Error: {e}")
        print(f"💡 Use --help-usage for detailed usage information")
        sys.exit(1)


if __name__ == "__main__":
    main() 