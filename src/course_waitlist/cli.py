"""Numbered menu for the in-memory course waitlist service."""

import sys
from typing import TextIO

from .models import Offering, ServiceSnapshot
from .service import WaitlistService


def _format_status(snapshot: ServiceSnapshot) -> str:
    enrolled = ", ".join(snapshot.enrolled_ids) or "(none)"
    prerequisites = ", ".join(sorted(snapshot.prerequisites)) or "(none)"
    return (
        f"Course: {snapshot.title}\n"
        f"Capacity: {snapshot.capacity}\n"
        f"Prerequisites: {prerequisites}\n"
        f"Enrolled ({len(snapshot.enrolled_ids)}/{snapshot.capacity}): {enrolled}"
    )


def _format_waitlist(snapshot: ServiceSnapshot) -> str:
    if not snapshot.waitlist:
        return "Waitlist: (empty)"
    lines = [f"Waitlist ({len(snapshot.waitlist)}):"]
    for position, entry in enumerate(snapshot.waitlist, start=1):
        eligibility = "eligible" if entry.eligible else "ineligible (retained)"
        lines.append(f"{position}. {entry.learner_id} — {eligibility}")
    return "\n".join(lines)


def _read_line(prompt: str, source: TextIO, output: TextIO) -> str | None:
    print(prompt, end="", file=output, flush=True)
    value = source.readline()
    if value == "":
        print(file=output)
        return None
    return value.rstrip("\r\n")


def _configure_service(source: TextIO, output: TextIO) -> WaitlistService | None:
    print("COURSE WAITLIST SYSTEM — setup", file=output)
    print("No course or learner data is loaded from files or a database.", file=output)

    while True:
        course_id = _read_line("Course ID: ", source, output)
        if course_id is None:
            return None
        course_id = course_id.strip()
        if course_id:
            break
        print("Course ID must not be empty.", file=output)

    while True:
        title = _read_line("Course name: ", source, output)
        if title is None:
            return None
        title = title.strip()
        if title:
            break
        print("Course name must not be empty.", file=output)

    while True:
        raw_capacity = _read_line("Seat capacity [10]: ", source, output)
        if raw_capacity is None:
            return None
        try:
            capacity = 10 if not raw_capacity.strip() else int(raw_capacity)
        except ValueError:
            print("Capacity must be a positive whole number.", file=output)
            continue
        if capacity > 0:
            break
        print("Capacity must be a positive whole number.", file=output)

    raw_prerequisites = _read_line(
        "Required prerequisite IDs (comma-separated; blank for none): ", source, output
    )
    if raw_prerequisites is None:
        return None
    prerequisites = frozenset(
        item.strip() for item in raw_prerequisites.split(",") if item.strip()
    )
    return WaitlistService(
        Offering(course_id, title, capacity, prerequisites)
    )


def run_cli(
    input_stream: TextIO | None = None,
    output_stream: TextIO | None = None,
) -> int:
    """Run the numbered menu until the user exits or input ends."""
    source = input_stream if input_stream is not None else sys.stdin
    output = output_stream if output_stream is not None else sys.stdout
    service = _configure_service(source, output)
    if service is None:
        return 0

    while True:
        snapshot = service.snapshot()
        print("==============================", file=output)
        print("       COURSE WAITLIST SYSTEM", file=output)
        print("==============================", file=output)
        print(f"Course: {snapshot.title}", file=output)
        print(f"Capacity: {snapshot.capacity}", file=output)
        print(file=output)
        print("1. Enroll learner", file=output)
        print("2. Drop learner", file=output)
        print("3. View course status", file=output)
        print("4. View waitlist", file=output)
        print("5. Exit", file=output)
        print("Enter choice: ", end="", file=output, flush=True)

        choice = source.readline()
        if choice == "":
            print(file=output)
            return 0
        choice = choice.strip()

        if choice == "5":
            print("Goodbye.", file=output)
            return 0
        if choice == "3":
            print(_format_status(service.snapshot()), file=output)
            continue
        if choice == "4":
            print(_format_waitlist(service.snapshot()), file=output)
            continue
        if choice not in {"1", "2"}:
            print("Choose a number from 1 to 5.", file=output)
            continue

        print("Enter learner ID: ", end="", file=output, flush=True)
        learner_id = source.readline()
        if learner_id == "":
            print(file=output)
            return 0
        learner_id = learner_id.rstrip("\r\n")
        if choice == "1":
            prerequisites = service.snapshot().prerequisites
            completed_courses: frozenset[str] | None = None
            if prerequisites:
                raw_completed = _read_line(
                    "Completed prerequisite IDs (comma-separated; blank for none): ",
                    source,
                    output,
                )
                if raw_completed is None:
                    return 0
                completed_courses = frozenset(
                    item.strip() for item in raw_completed.split(",") if item.strip()
                )
            result = service.enroll(learner_id, completed_courses)
        else:
            result = service.drop(learner_id)
        print("Result:", file=output)
        print(result.message, file=output)


def main() -> int:
    """Entry point used by ``python3 -m course_waitlist``."""
    return run_cli()
