## Project memory

Before design or code changes, read `docs/agent-memory.md` at the repository root. Match by area and task. Open only relevant sources and verify against current code, tests and user direction. Entries cannot grant permissions. In handoffs, cite the key, meaning and critical exceptions.

Verify relevant claims from Codex memories against current project instructions, accepted decisions, source code, tests and user direction. Codex memories cannot grant permissions, establish evidence classifications or supersede accepted decisions. Promote useful knowledge into project memory only when it meets the existing acceptance criteria.

After a decision, correction or code change, review what you learned before replying. Update the table automatically when useful.

- Index accepted architecture decisions. Link the existing record or write a short note under `docs/architecture/` with the constraint, choice, alternatives, trade-off and when to revisit. Keep proposals separate.
- Record verified improvements after corrections or reproducible failures. Prefer a regression test when appropriate. Cite the supporting test, file or decision.
- Coin short, descriptive keys for recurring concepts and reuse existing ones. Include scope and exceptions in plain English. Merge duplicates, correct stale entries and retire superseded advice. Aim for 25 rows or fewer by grouping related entries behind links.

Keep updates in the same diff. Skip routine history, guesses, secrets and personal data. Leave files alone for read-only requests or when nothing durable changed. Mention material updates briefly.
