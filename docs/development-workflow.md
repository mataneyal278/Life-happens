# Development Workflow

## Branching
- Use `codex/<scope>` branch names.
- Keep each branch scoped to one GitHub issue when possible.

## PR checklist
1. Link issue and Notion task.
2. Include migration and rollback details when schema changes.
3. Include verification steps and expected outputs.
4. Add risk notes for external dependencies.

## Current baseline
- Issue #1 (MVP data model + migration scaffold) is on `main`.
- Use follow-up PRs for incremental backend implementation.
