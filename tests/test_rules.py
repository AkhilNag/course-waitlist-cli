"""Focused tests for pure prerequisite and FIFO selection rules."""

import unittest

from course_waitlist.models import Learner, WaitlistEntry
from course_waitlist.rules import first_eligible_waitlist_index, is_eligible


class EligibilityTests(unittest.TestCase):
    def test_requires_every_prerequisite(self) -> None:
        learner = Learner("sam", "Sam", frozenset({"PY-101"}))
        self.assertTrue(is_eligible(learner, frozenset({"PY-101"})))
        self.assertFalse(is_eligible(learner, frozenset({"PY-101", "MATH-100"})))

    def test_empty_prerequisite_set_is_satisfied(self) -> None:
        learner = Learner("sam", "Sam", frozenset())
        self.assertTrue(is_eligible(learner, frozenset()))

    def test_selects_first_eligible_without_changing_queue(self) -> None:
        learners = {
            "first": Learner("first", "First", frozenset()),
            "second": Learner("second", "Second", frozenset({"PY-101"})),
            "third": Learner("third", "Third", frozenset({"PY-101"})),
        }
        queue = (
            WaitlistEntry("first", 1),
            WaitlistEntry("second", 2),
            WaitlistEntry("third", 3),
        )
        self.assertEqual(
            first_eligible_waitlist_index(queue, learners, frozenset({"PY-101"})),
            1,
        )
        self.assertEqual(tuple(entry.learner_id for entry in queue), ("first", "second", "third"))

    def test_returns_none_when_no_candidate_is_eligible(self) -> None:
        learner = Learner("first", "First", frozenset())
        self.assertIsNone(
            first_eligible_waitlist_index(
                (WaitlistEntry("first", 1),),
                {"first": learner},
                frozenset({"PY-101"}),
            )
        )


if __name__ == "__main__":
    unittest.main()
