# Update Progress

Scan all context files and codebase to sync current state and update context files to reflect actual implementation progress.

## What this does:
- Analyzes recent git commits and file changes
- Scans context files for completion claims vs reality
- Updates context files with current implementation state
- Identifies what's actually completed vs claimed

## Usage:
Review all context files in the project and update them to reflect the current implementation state. Focus on:

1. **Scan recent commits** (last 2 weeks) to understand what was actually implemented
2. **Check context files** (`docs/context/ACTIVE.md`, `docs/llm-context/*.md`) for completion claims
3. **Verify implementation state** by checking if claimed completed features actually exist in code
4. **Update context files** to accurately reflect current reality
5. **Generate summary** of what was found and updated

For $ARGUMENTS component: Focus the analysis on specific component/area if provided.

**Important**: Be honest about completion status. Mark things as "partial" or "in-progress" if they're not fully production-ready. Prefer accuracy over optimistic claims.