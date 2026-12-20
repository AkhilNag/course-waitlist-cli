# Engineering Workflow

## Boundary

These VS Code custom-agent profiles assist engineering work only. The Python CLI implements enrollment behavior directly; no custom agent, model client, or network call is part of the application runtime. Open this child project as the VS Code workspace root to load `.github/agents/*.agent.md`.

## Roles and artifacts

| Role                  | Responsibility                                                                                         | Primary output                                                   |
| --------------------- | ------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------- |
| Requirements Analyst  | Discover the user/assessment requirements, scope, assumptions, and acceptance IDs.                     | Updated `SPEC.md` and traceability gaps.                         |
| Test Engineer         | Derive focused tests before implementation; run tests after changes and map results to acceptance IDs. | `tests/`, command output, pass/fail evidence.                    |
| Python Developer      | Implement only ordinary Python application modules against the approved spec and tests.                | `src/course_waitlist/` changes and concise change summary.       |
| Code Reviewer         | Independently inspect code, tests, invariants, and scope; do not make edits.                           | Findings ranked by severity and acceptance ID.                   |
| Workflow Orchestrator | Coordinate handoffs, enforce gates/retries, and run final release/documentation checks.                | Completion report with test/review evidence or unresolved items. |

No separate Release Engineer profile is used; final checks belong to the orchestrator.

## Sequence and feedback loop

```text
Orchestrator
  → Requirements Analyst
  → Test Engineer (derive acceptance cases)
  → Python Developer
  → Test Engineer (run/report)
  → Code Reviewer (independent review)
  → Orchestrator (release checks)
```

- On a failing test, the orchestrator sends the exact failure and affected acceptance ID(s) to the Python Developer, then routes the changes back to the Test Engineer for a full regression run.
- On an actionable review finding, the orchestrator routes the finding to the Python Developer, then Test Engineer, then Code Reviewer.
- Limit: one initial implementation/verification pass plus **at most two repair cycles**. If tests or blocking findings remain after that, stop. Report failing acceptance IDs, test output, unresolved findings, and request human review; do not claim completion.
- Re-run the complete test suite after each repair. No repair is considered complete based only on code inspection.
- The orchestrator does not implement business logic or own application enrollment state.

## Gates

1. `SPEC.md` scope, assumptions, and acceptance IDs are approved before coding.
2. Test cases trace to acceptance IDs; tests cover both expected results and no-mutation guarantees.
3. All tests pass before review is marked complete.
4. Independent review has no unresolved blocking finding.
5. Release check confirms: standard-library runtime only; no API/frontend/database/persistence/network/model runtime; documented setup/run/test commands; design assumptions and limitations; accurate AI-use record; and no unverified claims.

## Evidence record

Record the actual test command/result and reviewer findings in `AI_USAGE.md` or the handoff summary. Preserve relevant prompts and response summaries, accepted/edited/rejected decisions, affected artifacts, and verification. Do not copy system/developer instructions, hidden reasoning, secrets, or unrelated conversation context. This file is a workflow guide, not an automatic chat logger.
