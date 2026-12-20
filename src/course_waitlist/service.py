"""Authoritative in-memory enrollment and waitlist state transitions."""

from collections.abc import Iterable

from .models import (
    ActionResult,
    Learner,
    Offering,
    Outcome,
    ServiceSnapshot,
    WaitlistEntry,
    WaitlistStatus,
)
from .rules import first_eligible_waitlist_index, is_eligible


class WaitlistService:
    """Manage one offering and its active enrollment/waitlist state."""

    def __init__(self, offering: Offering, learners: Iterable[Learner] = ()) -> None:
        if offering.capacity <= 0:
            raise ValueError("Offering capacity must be positive.")
        learner_list = tuple(learners)
        learner_map = {learner.learner_id: learner for learner in learner_list}
        if len(learner_map) != len(learner_list):
            raise ValueError("Learner IDs must be unique.")
        if any(not learner_id.strip() for learner_id in learner_map):
            raise ValueError("Learner IDs must not be blank.")

        self._offering = offering
        self._learners = learner_map
        self._enrolled: list[str] = []
        self._waitlist: list[WaitlistEntry] = []
        self._next_sequence = 1

    def enroll(
        self,
        learner_id: str,
        completed_courses: frozenset[str] | None = None,
    ) -> ActionResult:
        """Enroll an eligible learner or append them to the FIFO waitlist."""
        invalid = self._validate_learner_id(learner_id)
        if invalid is not None:
            return invalid
        if learner_id in self._enrolled:
            learner = self._learners[learner_id]
            return ActionResult(
                Outcome.ALREADY_ENROLLED,
                f"{learner.name} is already enrolled. No changes were made.",
                learner_id,
            )
        if any(entry.learner_id == learner_id for entry in self._waitlist):
            learner = self._learners[learner_id]
            return ActionResult(
                Outcome.ALREADY_WAITLISTED,
                f"{learner.name} is already waitlisted. No changes were made.",
                learner_id,
            )

        existing_learner = self._learners.get(learner_id)
        learner = Learner(
            learner_id=learner_id,
            name=existing_learner.name if existing_learner is not None else learner_id,
            completed_courses=(
                frozenset(completed_courses)
                if completed_courses is not None
                else existing_learner.completed_courses
                if existing_learner is not None
                else frozenset()
            ),
        )
        if not is_eligible(learner, self._offering.prerequisites):
            required = ", ".join(sorted(self._offering.prerequisites)) or "none"
            return ActionResult(
                Outcome.INELIGIBLE,
                f"{learner.name} is not eligible; required prerequisites: {required}. No changes were made.",
                learner_id,
            )

        self._learners[learner_id] = learner
        promoted_ids: list[str] = []
        while len(self._enrolled) < self._offering.capacity:
            candidate_index = first_eligible_waitlist_index(
                self._waitlist, self._learners, self._offering.prerequisites
            )
            if candidate_index is None:
                break
            promoted_id = self._waitlist.pop(candidate_index).learner_id
            self._enrolled.append(promoted_id)
            promoted_ids.append(promoted_id)

        if len(self._enrolled) < self._offering.capacity:
            self._enrolled.append(learner_id)
            self._assert_invariants()
            message = f"{learner.name} successfully enrolled in {self._offering.title}."
            if promoted_ids:
                names = ", ".join(self._learners[item].name for item in promoted_ids)
                message += f" Existing waitlisted learner(s) promoted first: {names}."
            return ActionResult(
                Outcome.ENROLLED,
                message,
                learner_id,
                promoted_ids[0] if promoted_ids else None,
            )

        self._waitlist.append(WaitlistEntry(learner_id, self._next_sequence))
        self._next_sequence += 1
        self._assert_invariants()
        message = f"{learner.name} joined the waitlist at position {len(self._waitlist)}."
        if promoted_ids:
            names = ", ".join(self._learners[item].name for item in promoted_ids)
            message = f"{names} were promoted; {message}"
        return ActionResult(
            Outcome.WAITLISTED,
            message,
            learner_id,
            promoted_ids[0] if promoted_ids else None,
        )

    def drop(self, learner_id: str) -> ActionResult:
        """Drop an enrolled learner and promote at most one eligible learner."""
        invalid = self._validate_learner_id(learner_id)
        if invalid is not None:
            return invalid
        if learner_id not in self._learners:
            return ActionResult(
                Outcome.UNKNOWN_LEARNER,
                f"Unknown learner '{learner_id}'. No changes were made.",
                learner_id,
            )
        learner = self._learners[learner_id]
        if learner_id not in self._enrolled:
            if any(entry.learner_id == learner_id for entry in self._waitlist):
                message = f"{learner.name} is waitlisted, not enrolled; no changes were made."
            else:
                message = f"{learner.name} is not enrolled; no changes were made."
            return ActionResult(Outcome.NOT_ENROLLED, message, learner_id)

        # Decide the promotion before applying either side of the transition.
        promoted_id: str | None = None
        candidate_index = first_eligible_waitlist_index(
            self._waitlist, self._learners, self._offering.prerequisites
        )
        if candidate_index is not None:
            promoted_id = self._waitlist[candidate_index].learner_id

        self._enrolled.remove(learner_id)
        if candidate_index is not None:
            self._waitlist.pop(candidate_index)
            assert promoted_id is not None
            self._enrolled.append(promoted_id)
        self._assert_invariants()

        if promoted_id is None:
            message = f"{learner.name} was dropped; the seat is now open."
        else:
            message = (
                f"{learner.name} was dropped; "
                f"{self._learners[promoted_id].name} was promoted from the waitlist."
            )
        return ActionResult(Outcome.DROPPED, message, learner_id, promoted_id)

    def snapshot(self) -> ServiceSnapshot:
        """Return an immutable view of offering, enrollment, and queue state."""
        waitlist_status = tuple(
            WaitlistStatus(
                learner_id=entry.learner_id,
                sequence=entry.sequence,
                eligible=is_eligible(
                    self._learners[entry.learner_id], self._offering.prerequisites
                ),
            )
            for entry in self._waitlist
        )
        return ServiceSnapshot(
            course_id=self._offering.course_id,
            title=self._offering.title,
            capacity=self._offering.capacity,
            prerequisites=self._offering.prerequisites,
            enrolled_ids=tuple(self._enrolled),
            waitlist=waitlist_status,
        )

    def _validate_learner_id(self, learner_id: str) -> ActionResult | None:
        if not isinstance(learner_id, str) or not learner_id.strip():
            return ActionResult(
                Outcome.INVALID_LEARNER_ID,
                "Learner ID must not be empty. No changes were made.",
                learner_id if isinstance(learner_id, str) else None,
            )
        if learner_id != learner_id.strip():
            return ActionResult(
                Outcome.INVALID_LEARNER_ID,
                "Learner ID must not have leading or trailing spaces. No changes were made.",
                learner_id,
            )
        return None

    def _assert_invariants(self) -> None:
        enrolled = set(self._enrolled)
        queued = [entry.learner_id for entry in self._waitlist]
        sequences = [entry.sequence for entry in self._waitlist]
        assert len(self._enrolled) <= self._offering.capacity
        assert len(enrolled) == len(self._enrolled)
        assert len(set(queued)) == len(queued)
        assert enrolled.isdisjoint(queued)
        assert enrolled.union(queued).issubset(self._learners)
        assert sequences == sorted(sequences)
        assert len(set(sequences)) == len(sequences)
        assert all(sequence < self._next_sequence for sequence in sequences)
