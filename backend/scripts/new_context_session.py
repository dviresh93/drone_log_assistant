#!/usr/bin/env python3
import os
import sys
import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SESSIONS_DIR = ROOT / "docs" / "context" / "SESSIONS"

TEMPLATE_FILES = [
    ("01_DISCUSS.md", "# Discuss\n\n- **Background**:\n- **Problem Statement**:\n- **Impact/Scope**:\n- **Evidence**:\n- **Constraints/Assumptions**:\n"),
    ("02_PLAN.md", "# Plan\n\n- **Goal**:\n- **Approach**:\n- **Risks/Alternatives**:\n- **Acceptance Criteria**:\n  - [ ]\n  - [ ]\n- **Affected Areas**: \n"),
    ("03_TODO.md", "# TODO\n\n- **What**:\n- **Why**:\n- **How**:\n- **Tests**:\n  - Unit:\n  - Integration:\n  - Manual:\n- **Rollback Plan**:\n"),
    ("04_FEEDBACK.md", "# Feedback\n\n- **Reviewer Notes**:\n- **Test Evidence**:\n- **Issues Found**:\n- **Fixes Applied**:\n- **Open Questions**:\n"),
    ("05_SUMMARY.md", "# Summary\n\n- **Change Summary**:\n- **Learning/Insights**:\n- **References**:\n- **Follow-ups**:\n"),
]

def main():
    if len(sys.argv) < 2:
        print("Usage: new_context_session.py <short-slug>")
        sys.exit(1)

    slug = sys.argv[1].strip().lower().replace(" ", "-")
    today = datetime.date.today().isoformat()
    session_dir = SESSIONS_DIR / f"{today}-{slug}"
    session_dir.mkdir(parents=True, exist_ok=True)

    for filename, content in TEMPLATE_FILES:
        path = session_dir / filename
        if not path.exists():
            path.write_text(content, encoding="utf-8")

    print(str(session_dir))

if __name__ == "__main__":
    main() 