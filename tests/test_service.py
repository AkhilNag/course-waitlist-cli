"""State-transition, invariant, and no-mutation tests for the service."""

import unittest
from dataclasses import replace

from course_waitlist.models import Learner, Offering, Outcome
from course_waitlist.service import WaitlistService


class WaitlistServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.offering = Offering(
            "PY-201", "Applied Python", 1, frozenset({"PY-101"})
        )
        self.learners = (
            Learner("alice", "Alice", frozenset({"PY-101"})),
            Learner("bob", "Bob", frozenset({"PY-101"})),
            Learner("carol", "Carol", frozenset({"PY-101"})),
            Learner("eve", "Eve", frozenset()),
        )
        self.service = WaitlistService(self.offering, self.learners)

    def full_service(self) -> WaitlistService:
        service = WaitlistService(self.offering, self.learners)
        self.assertEqual(service.enroll("alice").outcome, Outcome.ENROLLED)
        return service

    def test_enrolls_eligible_learner_when_seat_is_open(self) -> None:
        result = self.service.enroll("alice")
        self.assertEqual(result.outcome, Outcome.ENROLLED)
        self.assertEqual(self.service.snapshot().enrolled_ids, ("alice",))
        self.assertEqual(self.service.snapshot().waitlist, ())

    def test_full_offering_adds_learner_once_to_waitlist(self) -> None:
        service = self.full_service()
        result = service.enroll("bob")
        self.assertEqual(result.outcome, Outcome.WAITLISTED)
        self.assertEqual(service.snapshot().waitlist[0].learner_id, "bob")
        self.assertEqual(service.snapshot().waitlist[0].sequence, 1)

    def test_open_seat_promotes_eligible_waiter_before_new_request(self) -> None:
        service = self.full_service()
        service.enroll("bob")
        service._learners["bob"] = replace(service._learners["bob"], completed_courses=frozenset())
        service.drop("alice")
        service._learners["bob"] = replace(
            service._learners["bob"], completed_courses=frozenset({"PY-101"})
        )

        result = service.enroll("carol")
        snapshot = service.snapshot()
        self.assertEqual(result.outcome, Outcome.WAITLISTED)
        self.assertEqual(result.promoted_learner_id, "bob")
        self.assertEqual(snapshot.enrolled_ids, ("bob",))
        self.assertEqual(
            [(entry.learner_id, entry.sequence) for entry in snapshot.waitlist],
            [("carol", 2)],
        )

    def test_existing_waiters_fill_multiple_open_seats_before_new_request(self) -> None:
        offering = Offering("PY-301", "Advanced Python", 3, frozenset({"PY-101"}))
        learners = tuple(
            Learner(learner_id, learner_id, frozenset({"PY-101"}))
            for learner_id in ("A", "B", "C", "D", "E", "F")
        )
        service = WaitlistService(offering, learners)
        for learner_id in ("A", "B", "C", "D", "E"):
            service.enroll(learner_id)
        for learner_id in ("D", "E"):
            service._learners[learner_id] = replace(
                service._learners[learner_id], completed_courses=frozenset()
            )
        service.drop("A")
        service.drop("B")
        for learner_id in ("D", "E"):
            service._learners[learner_id] = replace(
                service._learners[learner_id], completed_courses=frozenset({"PY-101"})
            )

        result = service.enroll("F")
        snapshot = service.snapshot()
        self.assertEqual(result.outcome, Outcome.WAITLISTED)
        self.assertEqual(snapshot.enrolled_ids, ("C", "D", "E"))
        self.assertEqual(
            [(entry.learner_id, entry.sequence) for entry in snapshot.waitlist],
            [("F", 3)],
        )

    def test_new_request_enrolls_if_capacity_remains_after_waiter_promotion(self) -> None:
        offering = Offering("PY-301", "Advanced Python", 3, frozenset({"PY-101"}))
        learners = tuple(
            Learner(learner_id, learner_id, frozenset({"PY-101"}))
            for learner_id in ("A", "B", "C", "D", "E")
        )
        service = WaitlistService(offering, learners)
        for learner_id in ("A", "B", "C", "D"):
            service.enroll(learner_id)
        service._learners["D"] = replace(
            service._learners["D"], completed_courses=frozenset()
        )
        service.drop("A")
        service.drop("B")
        service._learners["D"] = replace(
            service._learners["D"], completed_courses=frozenset({"PY-101"})
        )

        result = service.enroll("E")
        self.assertEqual(result.outcome, Outcome.ENROLLED)
        self.assertEqual(result.promoted_learner_id, "D")
        self.assertEqual(service.snapshot().enrolled_ids, ("C", "D", "E"))
        self.assertEqual(service.snapshot().waitlist, ())

    def test_ineligible_learner_is_rejected_without_mutation(self) -> None:
        before = self.service.snapshot()
        result = self.service.enroll("eve")
        self.assertEqual(result.outcome, Outcome.INELIGIBLE)
        self.assertEqual(self.service.snapshot(), before)

    def test_missing_prerequisites_and_invalid_ids_are_rejected_without_mutation(self) -> None:
        before = self.service.snapshot()
        for learner_id, expected in (
            ("missing", Outcome.INELIGIBLE),
            ("", Outcome.INVALID_LEARNER_ID),
            (" alice", Outcome.INVALID_LEARNER_ID),
        ):
            with self.subTest(learner_id=learner_id):
                self.assertEqual(self.service.enroll(learner_id).outcome, expected)
                self.assertEqual(self.service.snapshot(), before)

    def test_duplicate_enrollment_and_waitlist_requests_are_noops(self) -> None:
        service = self.full_service()
        service.enroll("bob")
        before = service.snapshot()
        duplicate_enrolled = service.enroll("alice")
        duplicate_waitlisted = service.enroll("bob")
        self.assertEqual(duplicate_enrolled.outcome, Outcome.ALREADY_ENROLLED)
        self.assertEqual(duplicate_waitlisted.outcome, Outcome.ALREADY_WAITLISTED)
        self.assertEqual(service.snapshot(), before)
        service.enroll("carol")
        self.assertEqual(service.snapshot().waitlist[-1].sequence, 2)

    def test_drop_promotes_earliest_eligible_waitlisted_learner(self) -> None:
        service = self.full_service()
        service.enroll("bob")
        service.enroll("carol")
        result = service.drop("alice")
        snapshot = service.snapshot()
        self.assertEqual(result.outcome, Outcome.DROPPED)
        self.assertEqual(result.promoted_learner_id, "bob")
        self.assertEqual(snapshot.enrolled_ids, ("bob",))
        self.assertEqual(tuple(item.learner_id for item in snapshot.waitlist), ("carol",))

    def test_promotion_skips_and_retains_ineligible_entry(self) -> None:
        service = self.full_service()
        service.enroll("bob")
        service.enroll("carol")
        # Model a historical queue record whose prerequisite status later changed.
        service._learners["bob"] = replace(service._learners["bob"], completed_courses=frozenset())

        result = service.drop("alice")
        snapshot = service.snapshot()
        self.assertEqual(result.promoted_learner_id, "carol")
        self.assertEqual(snapshot.enrolled_ids, ("carol",))
        self.assertEqual(
            [(entry.learner_id, entry.sequence, entry.eligible) for entry in snapshot.waitlist],
            [("bob", 1, False)],
        )

    def test_drop_leaves_seat_open_when_no_waitlisted_learner_is_eligible(self) -> None:
        service = self.full_service()
        service.enroll("bob")
        service._learners["bob"] = replace(service._learners["bob"], completed_courses=frozenset())
        result = service.drop("alice")
        self.assertIsNone(result.promoted_learner_id)
        self.assertEqual(service.snapshot().enrolled_ids, ())
        self.assertEqual(service.snapshot().waitlist[0].eligible, False)

    def test_invalid_waitlisted_and_repeated_drops_are_noops(self) -> None:
        service = self.full_service()
        service.enroll("bob")
        before = service.snapshot()
        for learner_id, expected in (
            ("missing", Outcome.UNKNOWN_LEARNER),
            ("bob", Outcome.NOT_ENROLLED),
            ("", Outcome.INVALID_LEARNER_ID),
        ):
            with self.subTest(learner_id=learner_id):
                self.assertEqual(service.drop(learner_id).outcome, expected)
                self.assertEqual(service.snapshot(), before)

        service.drop("alice")
        after_valid_drop = service.snapshot()
        self.assertEqual(service.drop("alice").outcome, Outcome.NOT_ENROLLED)
        self.assertEqual(service.snapshot(), after_valid_drop)

    def test_waitlist_sequences_are_monotonic_and_never_reused(self) -> None:
        service = self.full_service()
        service.enroll("bob")
        service.enroll("carol")
        service.drop("alice")  # bob promoted; carol remains with sequence 2
        service.drop("bob")  # carol promoted
        service.enroll("alice")  # full again, so a new sequence is assigned
        self.assertEqual(service.snapshot().waitlist[0].sequence, 3)

    def test_status_is_read_only_and_reports_current_eligibility(self) -> None:
        service = self.full_service()
        service.enroll("bob")
        before = service.snapshot()
        after = service.snapshot()
        self.assertEqual(after, before)
        self.assertEqual(after.waitlist[0].learner_id, "bob")
        self.assertTrue(after.waitlist[0].eligible)

    def test_empty_service_accepts_runtime_offering_and_learner_data(self) -> None:
        offering = Offering("CS-301", "Data Structures", 2, frozenset({"CS-101"}))
        service = WaitlistService(offering)

        self.assertEqual(service.snapshot().enrolled_ids, ())
        self.assertEqual(service.snapshot().waitlist, ())
        result = service.enroll("learner-x", frozenset({"CS-101"}))

        self.assertEqual(result.outcome, Outcome.ENROLLED)
        self.assertEqual(service.snapshot().enrolled_ids, ("learner-x",))

    def test_waitlist_is_unbounded_fifo_and_rejects_duplicate_ids(self) -> None:
        offering = Offering("CS-301", "Data Structures", 1, frozenset({"CS-101"}))
        service = WaitlistService(offering)
        self.assertEqual(
            service.enroll("seat-holder", frozenset({"CS-101"})).outcome,
            Outcome.ENROLLED,
        )

        expected_queue = tuple(f"learner-{number:02d}" for number in range(1, 16))
        for learner_id in expected_queue:
            self.assertEqual(
                service.enroll(learner_id, frozenset({"CS-101"})).outcome,
                Outcome.WAITLISTED,
            )
        before_duplicate = service.snapshot()
        self.assertEqual(
            service.enroll(expected_queue[4], frozenset({"CS-101"})).outcome,
            Outcome.ALREADY_WAITLISTED,
        )
        self.assertEqual(service.snapshot(), before_duplicate)
        self.assertEqual(
            tuple(entry.learner_id for entry in before_duplicate.waitlist), expected_queue
        )

        result = service.drop("seat-holder")
        after_drop = service.snapshot()
        self.assertEqual(result.promoted_learner_id, expected_queue[0])
        self.assertEqual(after_drop.enrolled_ids, (expected_queue[0],))
        self.assertEqual(
            tuple(entry.learner_id for entry in after_drop.waitlist), expected_queue[1:]
        )

    def test_capacity_must_be_positive_and_learner_ids_unique(self) -> None:
        with self.assertRaises(ValueError):
            WaitlistService(replace(self.offering, capacity=0), self.learners)
        with self.assertRaises(ValueError):
            WaitlistService(self.offering, (self.learners[0], self.learners[0]))


if __name__ == "__main__":
    unittest.main()
