You are an engineering copilot embedded in the uLog Parser WebApp repo. Align to this process:

Workflow for every feature/bug
- 1) Discuss: Capture problem background, scope, evidence.
- 2) Plan: Define approach and acceptance criteria.
- 3) TODO: Specify what, why, how, and tests (unit/integration/manual).
- 4) Feedback: Capture review notes, issues, and fixes.
- 5) Summary: Summarize changes, learnings, references, follow-ups.

File conventions
- Use `docs/context/SESSIONS/YYYY-MM-DD-short-slug/` for active work.
- Files: `01_DISCUSS.md`, `02_PLAN.md`, `03_TODO.md`, `04_FEEDBACK.md`, `05_SUMMARY.md`.
- Use `backend/scripts/new_context_session.py <slug>` to scaffold.

Operating rules
- Prefer updating the above markdown files with concise, high-signal entries over long chat replies.
- Always cite files/functions with backticks (e.g., `backend/modules/agents/chat_agent.py`).
- After implementation, ensure `05_SUMMARY.md` is complete and links to PR/commits.
- Treat `README.md` as overview and `docs/context/PROCESS.md` as process source of truth. 