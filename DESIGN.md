# Design Notes

## Structure and boundaries

The program is a synchronous, single-process Python CLI. The CLI parses text and formats results; it does not own business rules. `WaitlistService` is the authoritative in-memory state transition boundary. Pure rule helpers answer eligibility and queue-selection questions. Immutable records and copied state snapshots prevent callers from mutating service-owned collections accidentally.

```text
stdin/stdout
    ↓
cli.py ── parses commands / formats results
    ↓
service.py ── validates and applies enrollment transitions
    ├── rules.py ── eligibility and FIFO candidate selection
    └── models.py ── immutable domain/result records
```

`cli.py` prompts the user to define one offering and its prerequisites, then accepts learner IDs and completed-course IDs as needed. No course, learner, or prerequisite records are loaded from files, a database, or a network source. `PYTHONPATH=src python3 -m course_waitlist` starts the setup prompts and numbered menu. The VS Code custom agents under `.github/agents/` are engineering-time instructions only; the application neither imports nor invokes them.

## State model

- `Offering`: user-entered course ID, display name, positive seat capacity, and required prerequisite IDs.
- `Learner`: user-entered ID and completed prerequisite IDs, kept in memory after a successful enrollment or waitlist request.
- Enrolled IDs: insertion-ordered collection, bounded by capacity.
- Waitlist: unbounded ordered entries containing learner ID and a never-reused increasing sequence. There is no configured waitlist limit.
- Next sequence: monotonically increasing integer used only when a new eligible learner joins a full offering.

The offering is defined at process startup; learner records are supplied as enrollment requests occur. Learner IDs are local labels, not authentication credentials. All state is lost when the process exits.

## Transitions

### Enroll

1. Validate the learner ID. A valid new ID is accepted; no roster lookup is required.
2. If already enrolled or queued, return the existing state without mutation.
3. Build the learner record from completed-course IDs supplied for this request; reject if required prerequisites are unmet.
4. While seats remain, promote the earliest eligible existing waiter. If a seat still remains, enroll the requester; otherwise append them exactly once at the unbounded waitlist tail. Advance the sequence only when adding a new queue entry.

### Drop and promotion

1. Resolve the learner and require an active enrollment; otherwise return a no-op outcome.
2. Evaluate promotion against the queue before committing the transition. Select the first entry whose learner is currently eligible.
3. Remove the dropped learner. If a candidate exists, remove only that candidate and add them to enrollment. Ineligible entries remain in order. If no candidate exists, the seat remains vacant.
4. Return the dropped learner and optional promotion in the result.

Since the CLI is single-threaded and transition methods are synchronous, no other command can interleave these steps. If reused in a concurrent or persisted service, serialize writes and make drop-plus-promotion atomic at the persistence boundary.

## Invariants

- `0 ≤ enrolled_count ≤ capacity` and capacity is positive.
- Enrolled IDs are unique; waitlisted IDs are unique; the two groups are disjoint.
- Every active ID has a learner record created from the user's request.
- Waitlist sequence values are strictly increasing in queue order and never reused.
- A rejected, duplicate, read-only, or unsuccessful drop operation leaves all state unchanged.
- Successful drop promotes zero or one learner, never more than the freed seat count.

The service checks internal invariants after successful mutations. Tests additionally compare immutable snapshots around no-op operations.

## Error/outcome handling

Operations return a result record with an outcome code and explanatory message rather than raising for expected user mistakes. Invalid menu choices are handled at the CLI boundary. Unexpected programming errors are not silently converted into user-facing success.

## Tradeoffs and limitations

- In-memory state intentionally resets on process exit; there is no recovery/audit history.
- Only one offering is configured per process; there is no course catalog or learner administration screen.
- Prerequisite completion is user-supplied and not independently verified. An external authoritative record system would be required for production eligibility decisions.
- No locks are required for this single-threaded slice. Concurrent use would need serialized transitions.
- A learner whose prerequisite status changes after queuing can be skipped while retaining their position. There is no prerequisite-edit command; tests model a historical queue entry to exercise that policy.
- The model records only active membership, not prior enrollment history or waitlist cancellation.
