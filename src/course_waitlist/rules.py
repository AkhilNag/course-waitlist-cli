"""Pure business rules for prerequisites and FIFO waitlist selection."""

from collections.abc import Mapping, Sequence

from .models import Learner, WaitlistEntry


def is_eligible(learner: Learner, required_prerequisites: frozenset[str]) -> bool:
    """Return whether the learner has completed every required prerequisite."""
    return required_prerequisites.issubset(learner.completed_courses)


def first_eligible_waitlist_index(
    waitlist: Sequence[WaitlistEntry],
    learners: Mapping[str, Learner],
    required_prerequisites: frozenset[str],
) -> int | None:
    """Find the earliest eligible queue index without changing queue order."""
    for index, entry in enumerate(waitlist):
        learner = learners[entry.learner_id]
        if is_eligible(learner, required_prerequisites):
            return index
    return None
