# Course Waitlist CLI — Specification

## Goal and scope

Provide a small interactive Python CLI for enrollment in one course offering. It supports enrolling, dropping, and viewing current offering state. State exists only in process memory and resets when the process exits.

### In scope

- One offering configured by the user at startup, with a positive seat capacity and a user-entered prerequisite set.
- Learner IDs and completed-course IDs provided by the user at enrollment; there is no seeded roster.
- Enrollment, FIFO waitlisting, dropping, promotion, and read-only status.
- Clear outcomes for invalid, duplicate, and ineligible requests.
- Standard-library automated tests and VS Code engineering workflow profiles.

### Out of scope

No frontend, HTTP/API server, database, file persistence, identity system, course catalog, payments, multi-term support, deployment, network calls, or runtime AI/agent integration.

## Terms and policy decisions

- A learner is eligible when their completed-course set contains every prerequisite required by the offering.
- Eligibility is checked before enrollment and waitlisting, then rechecked at promotion.
- An ineligible learner cannot join the queue.
- FIFO promotion scans from the head and promotes the earliest currently eligible entry. Ineligible historical entries are skipped but retained in their original positions and rechecked later.
- The waitlist has no configured maximum; every unique eligible learner may join while the offering is full.
- There is no built-in source of prerequisite truth. The user defines required courses at startup and supplies each learner's completed-course IDs during enrollment. This is self-reported input and is not externally verified.
- When seats are available during a new enrollment request, promote eligible existing waitlisted learners in FIFO order until seats are full or no eligible waiter remains. Then enroll the current requester if a seat remains; otherwise append them at the waitlist tail.
- `drop` affects enrolled learners only. Dropping a waitlisted or unknown learner is a no-op with a clear result.
- At most one active enrollment or waitlist entry per learner. After a successful drop, the learner may request enrollment again; historical enrollment is not recorded.
- Invalid and repeated operations do not mutate any state or consume queue sequence numbers.
- This is a single-threaded, single-process demonstration; there is no persistence or concurrency guarantee.

## Acceptance criteria

| ID        | Requirement                                                                                                                                | Evidence                                                                                                                                                                                                 |
| --------- | ------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ENR-01    | Eligible learner enrolls immediately when capacity is available.                                                                           | `test_enrolls_eligible_learner_when_seat_is_open`                                                                                                                                                        |
| ENR-02    | Eligible learner is queued exactly once when full.                                                                                         | `test_full_offering_adds_learner_once_to_waitlist`                                                                                                                                                       |
| ENR-03    | Ineligible learner is rejected without state change.                                                                                       | `test_ineligible_learner_is_rejected_without_mutation`                                                                                                                                                   |
| ENR-04    | Empty or whitespace-padded learner IDs and missing prerequisites are rejected without state change.                                        | `test_missing_prerequisites_and_invalid_ids_are_rejected_without_mutation`                                                                                                                               |
| ENR-05    | Duplicate enrolled/waitlisted requests do not mutate state or sequence.                                                                    | `test_duplicate_enrollment_and_waitlist_requests_are_noops`                                                                                                                                              |
| DROP-01   | Valid drop opens a seat and promotes at most one earliest eligible learner.                                                                | `test_drop_promotes_earliest_eligible_waitlisted_learner`                                                                                                                                                |
| DROP-02   | Unknown, non-enrolled, waitlisted, and repeated drops do not mutate or promote.                                                            | `test_invalid_waitlisted_and_repeated_drops_are_noops`                                                                                                                                                   |
| WAIT-01   | Queue order is FIFO and sequence values increase monotonically without reuse.                                                              | `test_waitlist_sequences_are_monotonic_and_never_reused`                                                                                                                                                 |
| WAIT-02   | Promotion skips but retains ineligible entries, promoting the next eligible learner.                                                       | `test_promotion_skips_and_retains_ineligible_entry`                                                                                                                                                      |
| WAIT-03   | If no queue entry is eligible, the opened seat remains vacant.                                                                             | `test_drop_leaves_seat_open_when_no_waitlisted_learner_is_eligible`                                                                                                                                      |
| WAIT-04   | Eligible existing waiters fill open seats in FIFO order before a new requester; the requester enrolls if a seat remains or joins the tail. | `test_open_seat_promotes_eligible_waiter_before_new_request`; `test_existing_waiters_fill_multiple_open_seats_before_new_request`; `test_new_request_enrolls_if_capacity_remains_after_waiter_promotion` |
| WAIT-05   | Waitlist has no configured size cap, preserves FIFO sequence beyond 10 entries, and does not add a learner twice.                          | `test_waitlist_is_unbounded_fifo_and_rejects_duplicate_ids`                                                                                                                                              |
| CONFIG-01 | Course ID, course name, seat capacity, and prerequisite IDs are entered at startup; blank prerequisites mean none.                         | `test_numbered_menu_enrolls_and_displays_status_and_waitlist`; `test_no_prerequisites_can_be_configured_without_external_data`                                                                           |
| DATA-01   | Empty service accepts new learner IDs and user-supplied completed-course IDs without a preloaded roster.                                   | `test_empty_service_accepts_runtime_offering_and_learner_data`; `test_user_supplied_prerequisites_and_invalid_menu_choice_are_clear`                                                                     |
| STATE-01  | Capacity, uniqueness, exclusivity, and queue-order invariants hold after operations.                                                       | Service invariant tests and all transition tests                                                                                                                                                         |
| CLI-01    | CLI displays the five numbered options for enroll, drop, status, waitlist, and exit; invalid choices are handled clearly.                  | `test_numbered_menu_enrolls_and_displays_status_and_waitlist`; `test_user_supplied_prerequisites_and_invalid_menu_choice_are_clear`                                                                      |
| CLI-02    | Status and waitlist views are read-only and display the requested course/enrollment/queue details.                                         | `test_full_menu_flow_drops_and_promotes_fifo_waiter`                                                                                                                                                     |
| SCOPE-01  | App has no network, model, database, or file-persistence dependency; a fresh service starts empty and accepts runtime configuration.       | Import/dependency inspection; `test_empty_service_accepts_runtime_offering_and_learner_data`                                                                                                             |

## Interface contract

At startup, the REPL prompts for course ID, course name, seat capacity (default 10 if blank), and required prerequisite IDs (comma-separated; blank means none). It then displays a numbered menu on each iteration:

1. Enroll learner (then prompt for learner ID and, when prerequisites exist, completed prerequisite IDs).
2. Drop learner (then prompt for learner ID).
3. View course status.
4. View waitlist.
5. Exit.

Any non-empty learner ID may be supplied. The first successful enrollment/waitlist request creates that learner's in-memory record from the entered completed-course IDs. Results include a stable outcome code and a human-readable explanation. Status output is deterministic and does not change state.

## Traceability note

Acceptance IDs are stable references for the developer, test engineer, reviewer, and orchestrator profiles. Evidence names point to the corresponding test method or documented scope check; actual execution results are recorded in `AI_USAGE.md` and the final handoff after verification.
