# Context Management Process

This document standardizes how we capture and use context across the project. It encodes the 5-step workflow used during feature development and bug fixes, and how Claude should align.

## Workflow (for every feature/bug)
- **1. Discuss**: Capture the problem statement and context.
- **2. Plan**: Outline the approach, scope, and acceptance criteria.
- **3. TODO**: Create an implementation task that specifies what, why, how, and how to test.
- **4. Feedback**: Review implementation and tests, list issues and resolutions.
- **5. Summary**: Summarize what changed, what we learned, and future considerations.

## Directories and files
- **`docs/context/`**: Central home for living context.
  - `PROCESS.md`: This process.
  - `TEMPLATES.md`: Markdown templates used by humans and Claude.
  - `SESSIONS/`:
    - One subfolder per work item (e.g., `YYYY-MM-DD-short-slug/`).
    - Each folder contains: `01_DISCUSS.md`, `02_PLAN.md`, `03_TODO.md`, `04_FEEDBACK.md`, `05_SUMMARY.md`.

## File naming
- Folder: `YYYY-MM-DD-short-slug`
- Files: prefixed with step index (`01_..` to `05_..`).

## Claude alignment
Claude should:
- Use the templates in `docs/context/TEMPLATES.md` for each step.
- Keep answers concise, cite exact files changed, and update the relevant session files.
- Prefer appending to the current session markdowns over free-form chat.
- At the end of a task, ensure `05_SUMMARY.md` is complete and high-signal.

## Sources of truth
- **Project overview**: `README.md`
- **Setup**: `setup.md` (to be added if missing)
- **Claude operating guide**: `CLAUDE.md`
- **Process**: `docs/context/PROCESS.md`
- **Templates**: `docs/context/TEMPLATES.md`

## Session lifecycle
- Create a new session folder when starting a feature/bug.
- Move through steps 1 → 5, committing updates as you go.
- Link PRs/issues to the session folder path in descriptions.

## Testing discipline
- Each `03_TODO.md` must define explicit test steps and expected outcomes.
- `04_FEEDBACK.md` should capture test results and issues.
- Summaries should reference evidence (logs, screenshots, PRs). 