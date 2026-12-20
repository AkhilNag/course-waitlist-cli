# Course Waitlist CLI — User and Test Guide

This guide explains how to set up, run, exercise, and verify the Course Waitlist CLI, and what each project file is responsible for. The application prompts you to define one offering and provide learner prerequisite information at runtime; it has no preloaded course or learner data. Its state resets when the process exits.

## 1. What the application does

- Enrolls a learner if their entered completed-course IDs contain every prerequisite and a seat is available.
- Adds an eligible learner to the end of the FIFO waitlist when the offering is full.
- Rejects blank or whitespace-padded IDs and learners who lack prerequisites without changing state.
- Prevents duplicate active enrollment or waitlist entries.
- Drops enrolled learners and promotes the earliest currently eligible waiter. Ineligible historical waitlist entries are skipped for promotion but retained in their original queue positions.
- Displays course status and the waitlist without mutating state.

The app has no frontend, server/API, database, persistence, authentication, network calls, or runtime AI. It is not intended for concurrent or production enrollment.

## 2. Requirements

- Python 3.10 or newer.
- No third-party application or test dependencies; tests use Python's built-in `unittest`.
- Run all commands from the `course-waitlist-cli` project directory (the directory containing `pyproject.toml`).

Check the interpreter version with `python3 --version`. No install step is needed for the documented run and test commands.

## 3. Start and use the CLI

From the project directory, start the interactive application with:

```sh
PYTHONPATH=src python3 -m course_waitlist
```

The menu repeats until option 5 is selected or input ends:

1. Enroll learner — enter a learner ID.
2. Drop learner — enter a learner ID.
3. View course status.
4. View waitlist.
5. Exit.

At startup, provide a course ID, course name, seat capacity (press Enter for the default of 10), and required prerequisite IDs separated by commas. Leave the prerequisite prompt blank if no prerequisite is required. No records are loaded from files, a database, or a network source.

When enrolling, enter any non-empty learner ID. If the offering has prerequisites, also enter that learner's completed prerequisite IDs, separated by commas. These completion records are self-reported and held only in memory; they are not retrieved or verified externally. A new process starts with an empty offering state.

### Basic manual walkthrough: enroll, queue, drop, promote, exit

Start the app, then enter these inputs in order, pressing Enter after each one:

```text
CS-201
Data Structures
2
CS-101
1
student-01
CS-101
1
student-02
CS-101
1
student-03
CS-101
4
2
student-01
3
4
5
```

Expected checkpoints:

1. The setup inputs define the offering and its `CS-101` prerequisite.
2. `student-01` and `student-02` enroll; `student-03` joins the waitlist.
3. Option 4 shows `student-03` at position 1.
4. Dropping `student-01` promotes `student-03`, the first person who joined the queue.
5. Option 3 shows `student-02` and `student-03` enrolled; option 4 shows an empty waitlist.
6. Option 5 exits with `Goodbye.`

### Manual input/error checks

Use a new CLI process for each independent walkthrough, since state lasts only for that process.

- **Ineligible request:** configure required prerequisite `CS-101`; choose enroll, enter `student-x`, then leave completed prerequisites blank. Expect rejection and no enrollment or queue entry.
- **Waitlist beyond 10:** configure capacity 1, enroll `seat-holder` with the required prerequisite, then enroll 12 unique eligible learner IDs. All 12 should join in the order entered; there is no configured waitlist maximum.
- **FIFO promotion:** after the preceding setup, drop `seat-holder`. The first queued eligible learner should be promoted; the queue's next learner retains the head position.
- **No prerequisites:** during setup, leave required prerequisite IDs blank. Enrolling any learner ID requires no completion-data prompt and is permitted when a seat is available.
- **User-supplied prerequisites:** configure multiple required IDs, e.g. `CS-101,MATH-100`; enter only one completed ID and expect rejection. Retrying with both IDs should pass.
- **Invalid menu choice:** enter `7`. Expect `Choose a number from 1 to 5.` and the menu to be shown again.
- **Duplicate enrollment:** enroll `student-01`, request enrollment for `student-01` again, then view status. Expect “already enrolled” and only one active entry.
- **Duplicate waitlist request:** fill the offering, queue `student-03`, request enrollment for `student-03` again, then view the queue. Expect “already waitlisted” and only one queue entry.
- **Drop a waitlisted learner:** fill the offering, queue `student-03`, then choose drop for `student-03` and view the waitlist/status. The result says the learner is waitlisted, not enrolled; the queue remains unchanged and nobody is promoted.
- **Repeated drop:** drop an enrolled learner once, then drop the same ID again. The first drop succeeds; the second reports not enrolled and does not change the resulting state.
- **Blank/whitespace-padded ID:** at the learner prompt, submit a blank line or enter an ID with surrounding spaces. Expect a clear invalid-ID result and no state change.
- **Read-only views:** view status and waitlist repeatedly. Their displayed values should remain identical unless an enroll/drop command is issued.
- **Reset on restart:** enroll a learner and exit. Start the CLI again and view status; the new process starts empty.

## 4. Run automated tests

Run the complete acceptance and regression suite from the project directory:

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

The expected current result is **26 tests passing**. The test runner prints each test name and a final summary. A nonzero exit code or any `FAIL`/`ERROR` means the suite did not pass.

To focus on one test area while investigating, run one module at a time:

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p 'test_rules.py' -v
PYTHONPATH=src python3 -m unittest discover -s tests -p 'test_service.py' -v
PYTHONPATH=src python3 -m unittest discover -s tests -p 'test_cli.py' -v
```

Run the full suite again after any change; focused runs are not a replacement for regression testing.

### Acceptance requirement → automated evidence

The requirements and their stable IDs are defined in `SPEC.md`. These test names are in the current repository and can be found with the test command above.

| Requirement | What to verify                                                                                                            | Automated evidence                                                                                                                                                                                            |
| ----------- | ------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ENR-01      | Eligible learner enrolls into an open seat.                                                                               | `test_enrolls_eligible_learner_when_seat_is_open`                                                                                                                                                             |
| ENR-02      | Full offering queues an eligible learner exactly once.                                                                    | `test_full_offering_adds_learner_once_to_waitlist`; duplicate behavior is additionally checked by `test_duplicate_enrollment_and_waitlist_requests_are_noops`.                                                |
| ENR-03      | Ineligible enrollment is rejected with no mutation.                                                                       | `test_ineligible_learner_is_rejected_without_mutation`                                                                                                                                                        |
| ENR-04      | Empty/padded learner IDs and missing prerequisites are rejected with no mutation.                                         | `test_missing_prerequisites_and_invalid_ids_are_rejected_without_mutation`                                                                                                                                    |
| DROP-01     | Dropping an enrolled learner promotes at most one earliest eligible waiter.                                               | `test_drop_promotes_earliest_eligible_waitlisted_learner`                                                                                                                                                     |
| DROP-02     | Unknown, waitlisted, unenrolled, and repeated drops are no-ops.                                                           | `test_invalid_waitlisted_and_repeated_drops_are_noops`                                                                                                                                                        |
| WAIT-01     | Queue sequence values increase and are not reused.                                                                        | `test_waitlist_sequences_are_monotonic_and_never_reused`                                                                                                                                                      |
| WAIT-02     | Promotion skips but retains an ineligible waiter.                                                                         | `test_promotion_skips_and_retains_ineligible_entry`; pure selection is checked by `test_selects_first_eligible_without_changing_queue`.                                                                       |
| WAIT-03     | If all queued learners are ineligible, the seat remains vacant.                                                           | `test_drop_leaves_seat_open_when_no_waitlisted_learner_is_eligible`; rule helper also has `test_returns_none_when_no_candidate_is_eligible`.                                                                  |
| WAIT-04     | Existing eligible waiters are promoted before a new applicant when seats are open; remaining seats are handled correctly. | `test_open_seat_promotes_eligible_waiter_before_new_request`, `test_existing_waiters_fill_multiple_open_seats_before_new_request`, and `test_new_request_enrolls_if_capacity_remains_after_waiter_promotion`. |
| WAIT-05     | Queue has no configured limit, preserves FIFO order past 10 entries, and rejects duplicate active queue entries.          | `test_waitlist_is_unbounded_fifo_and_rejects_duplicate_ids`.                                                                                                                                                  |
| CONFIG-01   | Offering details are entered at startup; blank prerequisite input means no prerequisites.                                 | `test_numbered_menu_enrolls_and_displays_status_and_waitlist`; `test_no_prerequisites_can_be_configured_without_external_data`.                                                                               |
| DATA-01     | Service starts without a roster and accepts learner/course-completion data at runtime.                                    | `test_empty_service_accepts_runtime_offering_and_learner_data`; `test_user_supplied_prerequisites_and_invalid_menu_choice_are_clear`.                                                                         |
| STATE-01    | Capacity, uniqueness, exclusivity, and queue-order invariants hold.                                                       | `test_capacity_must_be_positive_and_learner_ids_unique`, plus all `WaitlistServiceTests` state-transition and no-mutation tests.                                                                              |
| CLI-01      | Numbered options are shown; invalid choices and ineligible requests are explained.                                        | `test_numbered_menu_enrolls_and_displays_status_and_waitlist`; `test_user_supplied_prerequisites_and_invalid_menu_choice_are_clear`.                                                                          |
| CLI-02      | Status/waitlist display expected information and status reads do not mutate state.                                        | `test_full_menu_flow_drops_and_promotes_fifo_waiter`; `test_status_is_read_only_and_reports_current_eligibility`.                                                                                             |
| SCOPE-01    | A fresh service has empty in-memory state; runtime has no persistence/network/model dependency.                           | `test_empty_service_accepts_runtime_offering_and_learner_data`; inspect `pyproject.toml` (empty runtime dependencies) and the standard-library/local imports in `src/course_waitlist/`.                       |

Some acceptance behavior is tested at service level, not through an interactive CLI command. Historical prerequisite changes and ineligible queue retention are constructed by a focused test fixture. There is intentionally no user-facing waitlist-cancel command.

## 5. What each project file does

### Application code

| File                              | Responsibility                                                                                                                                                                                        |
| --------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `src/course_waitlist/__main__.py` | Makes `python3 -m course_waitlist` start the CLI and returns its exit code to the operating system.                                                                                                   |
| `src/course_waitlist/__init__.py` | Exposes the package's main public records and service class for imports.                                                                                                                              |
| `src/course_waitlist/cli.py`      | Prompts for the offering and prerequisites, reads enrollment/learner inputs, prints the numbered menu, calls the service, and formats results.                                                        |
| `src/course_waitlist/models.py`   | Defines immutable records for user-configured offerings, learner completion data, queue entries, service outcomes, results, and read-only snapshots.                                                  |
| `src/course_waitlist/rules.py`    | Contains pure prerequisite eligibility and FIFO candidate-selection functions. It finds the earliest eligible learner without changing the queue.                                                     |
| `src/course_waitlist/service.py`  | Owns active enrollment and waitlist state. Validates requests, assigns sequence numbers, applies enroll/drop/promotion transitions, returns clear outcomes, creates snapshots, and checks invariants. |

### Automated tests

| File                    | Coverage                                                                                                                                                                                        |
| ----------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `tests/test_rules.py`   | Prerequisite rules and earliest-eligible FIFO selection, including empty/no-candidate cases.                                                                                                    |
| `tests/test_service.py` | Enrollment/drop transitions, duplicates and invalid requests, no-mutation guarantees, queue sequence, ineligible retention, capacity, invariants, read-only snapshots, and fresh service state. |
| `tests/test_cli.py`     | Numbered menu, end-to-end enrollment/waitlist/drop/promotion flow, clear error output, and clean EOF handling.                                                                                  |

### Documentation and workflow configuration

| File                    | Responsibility                                                                                                    |
| ----------------------- | ----------------------------------------------------------------------------------------------------------------- |
| `README.md`             | Project overview, quick start, tests, project map, workflow discovery, assumptions, and limitations.              |
| `USER_GUIDE.md`         | This step-by-step user, acceptance-test, and file-reference manual.                                               |
| `SPEC.md`               | Scope, policy decisions, acceptance IDs, and traceability requirements.                                           |
| `DESIGN.md`             | Service boundary, state model, transitions, invariants, error behavior, and design tradeoffs.                     |
| `WORKFLOW.md`           | Engineering-agent sequence, handoffs, feedback loop, retry limit, gates, and evidence expectations.               |
| `AI_USAGE.md`           | Task-relevant AI-use summary, decisions, changed artifacts, and verification record.                              |
| `AI_PROMPTS.md`         | Visible prompt/history record and scope explanation for the engineering work.                                     |
| `pyproject.toml`        | Python package metadata, Python minimum version, dependency declaration, and Pyright source-layout configuration. |
| `.gitignore`            | Excludes Python caches, virtual environments, build output, and generated package metadata from version control.  |
| `.vscode/settings.json` | Configures VS Code Python analysis to find `src` and discover the standard-library tests.                         |

### VS Code engineering profiles

These Markdown profiles guide engineering-time assistance. They are **not runtime application agents** and are not imported by the Python program.

| File                                            | Role                                                                                         |
| ----------------------------------------------- | -------------------------------------------------------------------------------------------- |
| `.github/agents/requirements-analyst.agent.md`  | Clarifies scope and assumptions and maps requirements to stable acceptance IDs.              |
| `.github/agents/test-engineer.agent.md`         | Derives/runs acceptance-focused `unittest` coverage and reports exact evidence.              |
| `.github/agents/python-developer.agent.md`      | Implements or repairs the ordinary Python code against the specification and tests.          |
| `.github/agents/code-reviewer.agent.md`         | Performs an independent, read-only check of correctness, test coverage, scope, and evidence. |
| `.github/agents/workflow-orchestrator.agent.md` | Coordinates the sequence and bounded repair cycles, then performs release checks.            |

To use these profiles, open the `course-waitlist-cli` directory itself as the VS Code workspace root. Start the **Workflow Orchestrator** profile to follow the documented spec → tests → implementation → regression → independent review sequence. Its retry policy allows an initial pass plus no more than two repair cycles.

## 6. Expected behavior and policy details

- At startup, the user supplies the offering's prerequisite IDs. During enrollment, the user supplies the learner's completed-course IDs. Eligibility is true only when the entered completed set contains every required ID. This is self-reported input; it is not retrieved or verified externally. The service rechecks stored completion data during promotion.
- A learner can have at most one active enrollment or waitlist entry. A successful drop removes active enrollment; no enrollment history is kept, so that learner may request again.
- A drop only applies to an enrolled learner. It does not cancel a waitlist entry.
- Waitlist sequence numbers increase when a new eligible learner is actually appended. Invalid, duplicate, read-only, and unsuccessful drop requests do not consume a sequence.
- During a new enrollment request with available seats, eligible existing waiters are promoted in FIFO order first. The new requester then enrolls if capacity remains, otherwise they join the queue tail.
- On a drop, the service promotes at most one eligible learner into the one newly freed seat. Ineligible entries are skipped and retained.
- The waitlist has no configured maximum. Every unique eligible learner can join it while the offering is full; each accepted entry gets a monotonically increasing sequence. Duplicate IDs do not create another active entry.
- State is in memory only. Exiting and restarting resets enrollments, queue, and sequence state.

## 7. Troubleshooting

- **`No module named course_waitlist`:** run from the project directory and include `PYTHONPATH=src` exactly as shown in the commands.
- **Tests cannot import the package:** ensure the test command is run from the project directory with `PYTHONPATH=src`.
- **A learner is rejected:** compare the completed-course IDs entered for that learner with every prerequisite configured at startup. IDs with leading or trailing whitespace are invalid. If no prerequisites were configured, an empty completion set is eligible.
- **The menu returns to its top:** this is expected after an action; the REPL continues until option 5 or end-of-file.
- **Your state disappeared:** this is expected after exiting; the application has no file or database persistence.
- **VS Code does not show the project profiles:** open the child `course-waitlist-cli` folder itself, not only its parent, as the workspace root.
