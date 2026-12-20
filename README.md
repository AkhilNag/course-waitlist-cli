# Course Waitlist CLI

A small Python REPL for one course offering with prerequisite checks, enrollment, FIFO waitlisting, dropping, and automatic promotion. The application is ordinary Python; VS Code custom agents are separate engineering-time workflow profiles and are not imported by the application.

For detailed setup, manual walkthroughs, acceptance-test coverage, and a file-by-file explanation, see [USER_GUIDE.md](USER_GUIDE.md).

## Requirements

- Python 3.10 or newer.
- No application runtime dependencies beyond the Python standard library.
- No network, model API, database, or file persistence. All state resets when the process exits.

## Run

From this project directory:

```sh
PYTHONPATH=src python3 -m course_waitlist
```

At startup, enter the course ID, course name, seat capacity (press Enter for 10), and required prerequisite IDs separated by commas. Leave prerequisites blank if the course has none. Nothing is preloaded from a file, database, or network.

Try:

```text
CS-201
Data Structures
2
CS-101
1
student-001
CS-101
3
5
```

When enrolling, enter a learner ID and, if the offering has prerequisites, that learner's completed prerequisite IDs. This completion data is self-reported; it is not retrieved or verified externally. Any valid learner ID can be used—there is no seeded roster. The numbered menu provides **1. Enroll learner**, **2. Drop learner**, **3. View course status**, **4. View waitlist**, and **5. Exit**. The waitlist has no configured limit; duplicate IDs are still rejected, FIFO order is maintained, and dropping an enrolled learner promotes the earliest currently eligible waiter.

## Test

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

The tests use only `unittest` and cover rule helpers, FIFO priority across available seats, state transitions, no-op behavior, menu choices and output, and fresh in-memory state.

## Project map

| Path                             | Purpose                                                                       |
| -------------------------------- | ----------------------------------------------------------------------------- |
| `src/course_waitlist/models.py`  | Immutable offering, learner, result, and snapshot records.                    |
| `src/course_waitlist/rules.py`   | Pure prerequisite and FIFO candidate-selection rules.                         |
| `src/course_waitlist/service.py` | Enrollment/drop transitions, sequence assignment, promotion, and invariants.  |
| `src/course_waitlist/cli.py`     | REPL parsing, messages, and status display.                                   |
| `tests/`                         | Standard-library unit and CLI tests.                                          |
| `.github/agents/`                | VS Code engineering workflow roles (not product/runtime agents).              |
| `.vscode/settings.json`          | Pylance source path and unittest discovery when the project folder is opened. |
| `pyproject.toml`                 | Python project metadata, minimum version, and src-layout analysis path.       |
| `.gitignore`                     | Excludes Python caches and build artifacts.                                   |
| `SPEC.md`                        | Acceptance criteria and traceability.                                         |
| `DESIGN.md`                      | Service boundary, state model, transitions, invariants, tradeoffs.            |
| `WORKFLOW.md`                    | Agent handoffs, retry cap, and gates.                                         |
| `AI_USAGE.md`                    | Scoped, task-relevant AI-use record and verification evidence.                |

## Engineering workflow profiles

Open `course-waitlist-cli/` itself as the VS Code workspace root for the local profiles in `.github/agents/` to be discovered. The parent workspace also has Python analysis/test settings pointing at this child project when you keep the parent folder open. Start with **Workflow Orchestrator**. Its stages are discovery → test design → Python implementation → test execution → independent review → final release checks. It permits an initial pass plus at most two repair cycles; unresolved failures then require human review. See `WORKFLOW.md`.

## Assumptions and limitations

- Offering information and learner prerequisite records are entered during each process run; they are not saved or retrieved from an external data source.
- A learner may have at most one active enrollment or waitlist entry. A learner may request enrollment again after a valid drop; no history is retained.
- `drop` does not cancel a waitlist entry.
- Prerequisite completion is self-reported and not independently verified. Ineligible historical entries are retained and rechecked during later promotion.
- This is a single-threaded, single-process demonstration. Concurrent calls, durable state, audit history, authentication, and production deployment are out of scope.
- The assessment PDF is retained at the parent workspace root; this project uses the requirements supplied in the conversation as its source of truth.
