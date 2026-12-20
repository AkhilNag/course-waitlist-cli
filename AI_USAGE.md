# AI Use and Verification Record

## Scope and method

AI assistance was used during engineering-time requirements analysis, specification/design drafting, Python implementation, test planning, documentation, and verification. The delivered CLI does not use AI, call a model, or make network requests. VS Code agent profiles are instructions for future development workflow use; they are not Python runtime components.

This is a task-relevant visible conversation record, not an automatic or complete export of the chat session. It excludes hidden reasoning, system/developer instructions, unrelated context, and secrets. Future AI-assisted changes must be added manually with their actual prompts, response summary, disposition, affected files, and verification.

## Relevant visible user prompts

1. “Assess the AI Assessment pdf file in the repo and build an end to end service slice following all the constraints using spec driven development method.”
2. The user supplied the assessment text for a focused Course Waitlist: one offering, enrollment/drop/FIFO promotion, prerequisite eligibility, invalid and duplicate handling, focused tests, design/setup/use documentation, and explicit scope exclusions.
3. “we need the components to be coded in python and not an agent. agents should be for discovery, technical development, testing , review and orchestrator for the flow to be run again if any test fails. create another folder with project or app name and build the files flow and their purpose to explain the structure”
4. Clarification decisions recorded in the conversation: use VS Code custom-agent profiles under `.github/agents`; allow at most two repair cycles; fold release checks into the orchestrator; skip but retain ineligible waitlist entries; drops apply only to enrolled learners; use the raw relevant conversation record rather than a runtime logger.
5. Current implementation instruction: “Start implementation”.
6. Current request: “implement both options on FIFO rule and 5 number thing”.
7. Capacity/eligibility update: “THE total capacity needs to be 10 and waitlist can also have 10 as its not letting more than 1 member to be on waitlist. check if the requirement needs to add people into wait list in correct order and enroll the first person who were entered into waitlist if a learner is dropped. and what are the reasons or factors used here to check pre requisites. is there a static data stored somewhere?”
8. Runtime-data update: the assessment does not define a waitlist cap; raise/remove that limit, retain uniqueness, explain prerequisite source, and make the CLI work without preloaded data.

## AI response/contribution summary

- Translated the supplied assessment and user clarifications into scope, assumptions, acceptance IDs, and a concise design before implementation.
- Kept product behavior in ordinary Python modules and separated the requested engineering roles into VS Code custom-agent profiles.
- Implemented prerequisite checking, enrollment and FIFO waitlist transitions, no-op results for invalid/duplicate operations, promotion scanning, an interactive CLI, focused standard-library tests, and setup/workflow documentation.
- Tests were written after the initial Python implementation in this session, despite the future workflow profile requiring test design before implementation. The spec was written first; the test-first deviation is recorded here rather than obscured.
- The first test run exposed an incorrect `TextIO` import in the CLI; it was corrected. The documented suite and scripted user flow were rerun successfully (evidence below).
- An independent read-only review found three low-severity traceability/coverage/permission issues: missing CLI tests for `help`, `exit`, and malformed quoting; one stale DROP-02 test name; and excess command-execution permission on the reviewer profile. All three were corrected, followed by a full regression run.
- The second bounded repair cycle corrected the stale WAIT-01 reference and made malformed-quote errors include usage text; tests and the CLI smoke flow were rerun, then the reviewer confirmed no blocking correctness or scope findings.
- The latest request was implemented by prioritizing an eligible queued learner before a new applicant when a seat is available, adding the five numbered CLI choices, adding separate status/waitlist views, and changing demo data to Advanced Python with L001/Rahul.
- Follow-up review identified the multiple-vacancy edge case and stale README demo description. Enrollment now promotes eligible queued learners in FIFO order until seats fill before processing the new applicant; the README and test plan are aligned.
- Final review identified a missing test where a promoted waiter still leaves capacity for the new requester. Added that test; the requester is enrolled when a seat remains and queued only when all seats have been consumed.
- Updated the demo to capacity 10 and waitlist limit 10 after identifying that the original four-person roster (three eligible) could only produce one waiter with two seats. Seeded enough eligible learners to exercise full capacity and queue limits, added a `WAITLIST_FULL` no-mutation outcome, documented prerequisite data, and verified FIFO promotion and waitlist-position reuse.
- The user clarified that no waitlist cap or static data is wanted. Removed the queue cap and seeded demo module; added startup prompts for course ID/name/capacity/prerequisites and enrollment-time learner/completed-course input. Prerequisite completion is self-reported, held only in process memory, and not externally verified. Expanded tests for no-preloaded-data operation, custom prerequisites, empty prerequisites, duplicate waitlist requests, and FIFO order beyond 10.

## Decisions and disposition

| AI suggestion/output                                                           | Disposition               | Reason / effect                                                                                  |
| ------------------------------------------------------------------------------ | ------------------------- | ------------------------------------------------------------------------------------------------ |
| One-offering in-memory Python CLI, no runtime AI/network/API/frontend/database | Accepted                  | Matches the stated assessment boundary; implemented in `src/course_waitlist/`.                   |
| Separate records, pure rule helpers, service transition boundary, CLI adapter  | Accepted                  | Keeps responsibilities testable; documented in `DESIGN.md`.                                      |
| Ineligible queued entries are skipped but retained                             | Accepted per user choice  | Implemented in promotion and covered by service/rule tests.                                      |
| Five specialized VS Code profiles with an orchestrator                         | Accepted per user choice  | Profiles under `.github/agents/`; not imported by the application.                               |
| Initial pass plus up to two repair cycles; release checks in orchestrator      | Accepted per user choice  | Written in `WORKFLOW.md` and orchestrator profile.                                               |
| Spec-first and acceptance traceability                                         | Accepted                  | `SPEC.md` and acceptance-oriented tests are included.                                            |
| Earlier demo queue limit of 10                                                 | Superseded                | Removed after the user clarified the assessment has no waitlist cap; the queue is now unbounded. |
| No static offering/roster data; runtime prompts for course and learner records | Accepted per user request | CLI starts with empty state and requires no data files or external services.                     |

No generated code or policy was knowingly copied from an external code source. The assessment PDF remains in the parent directory and its provided conversational text was treated as the requirements source of truth.

## Affected artifacts

`SPEC.md`, `DESIGN.md`, `README.md`, `WORKFLOW.md`, this file, `pyproject.toml`, `.gitignore`, `.vscode/settings.json`, the parent workspace `.vscode/settings.json`, `src/course_waitlist/`, `tests/`, and `.github/agents/`.

## Verification evidence

- Test command: `PYTHONPATH=src python3 -m unittest discover -s tests -v`.
- Result: **26 tests passed** after the runtime-data and unbounded-waitlist update; no failures.
- First-run issue: 17 tests passed and the CLI test module failed to import because `TextIO` was imported from `collections.abc`; corrected to import it from `typing`.
- Independent review: no blocking correctness or scope findings after the second repair cycle; earlier findings and fixes are recorded above. The reviewer inspected the reported results but did not independently rerun the tests.
- Final read-only review found no blocking correctness or scope issues; the reported remaining-capacity test gap was addressed and the full suite rerun.
- Earlier seeded-demo smoke flow: options `1`/`L001`, `1`/`L002`, `1`/`L003`, `4`, `2`/`L001`, `3`, `4`, `5` passed before the seeded demo was removed.
- Current regression coverage verifies 15 unique waitlist entries with FIFO order, duplicate suppression, promotion of the first queued learner after a drop, and runtime-supplied prerequisite decisions. All passed in the full 26-test run.
- Current interactive smoke flow configured `CS-201` / Data Structures, capacity 2, and prerequisite `CS-101`; entered three learner IDs and their completion data; verified the third queued, then verified dropping the first enrollee promoted the first waiter. Status showed the promoted learner enrolled; CLI exited successfully.
- Scope check: imports in application code are Python standard library and local package modules only; code search found no network, model API, database, or file-persistence imports. Runtime `dependencies` in `pyproject.toml` is empty.
