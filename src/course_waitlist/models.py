"""Immutable records shared by the CLI and enrollment service."""

from dataclasses import dataclass
from enum import Enum


@dataclass(frozen=True)
class Offering:
    course_id: str
    title: str
    capacity: int
    prerequisites: frozenset[str]


@dataclass(frozen=True)
class Learner:
    learner_id: str
    name: str
    completed_courses: frozenset[str]


@dataclass(frozen=True)
class WaitlistEntry:
    learner_id: str
    sequence: int


class Outcome(str, Enum):
    ENROLLED = "ENROLLED"
    WAITLISTED = "WAITLISTED"
    ALREADY_ENROLLED = "ALREADY_ENROLLED"
    ALREADY_WAITLISTED = "ALREADY_WAITLISTED"
    INELIGIBLE = "INELIGIBLE"
    UNKNOWN_LEARNER = "UNKNOWN_LEARNER"
    INVALID_LEARNER_ID = "INVALID_LEARNER_ID"
    DROPPED = "DROPPED"
    NOT_ENROLLED = "NOT_ENROLLED"


@dataclass(frozen=True)
class ActionResult:
    outcome: Outcome
    message: str
    learner_id: str | None = None
    promoted_learner_id: str | None = None


@dataclass(frozen=True)
class WaitlistStatus:
    learner_id: str
    sequence: int
    eligible: bool


@dataclass(frozen=True)
class ServiceSnapshot:
    course_id: str
    title: str
    capacity: int
    prerequisites: frozenset[str]
    enrolled_ids: tuple[str, ...]
    waitlist: tuple[WaitlistStatus, ...]
