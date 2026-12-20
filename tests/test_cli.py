"""Interactive REPL command and output tests."""

import io
import unittest

from course_waitlist.cli import run_cli


class CliTests(unittest.TestCase):
    def run_choices(self, choices: str, prerequisites: str = "PY-101") -> str:
        output = io.StringIO()
        setup = f"ADV-PY\nAdvanced Python\n10\n{prerequisites}\n"
        exit_code = run_cli(io.StringIO(setup + choices), output)
        self.assertEqual(exit_code, 0)
        return output.getvalue()

    def test_numbered_menu_enrolls_and_displays_status_and_waitlist(self) -> None:
        output = self.run_choices("1\nL001\nPY-101\n3\n4\n5\n")
        self.assertIn("1. Enroll learner", output)
        self.assertIn("5. Exit", output)
        self.assertIn("Enter choice:", output)
        self.assertIn("Enter learner ID:", output)
        self.assertIn("L001 successfully enrolled in Advanced Python.", output)
        self.assertIn("Enrolled (1/10): L001", output)
        self.assertIn("Prerequisites: PY-101", output)
        self.assertIn("Waitlist: (empty)", output)
        self.assertIn("Goodbye.", output)

    def test_full_menu_flow_drops_and_promotes_fifo_waiter(self) -> None:
        enrolled_ids = tuple(f"student-{number:02d}" for number in range(1, 11))
        choices = "".join(
            f"1\n{learner_id}\nPY-101\n" for learner_id in enrolled_ids
        )
        choices += "1\nstudent-11\nPY-101\n4\n2\nstudent-01\n3\n4\n5\n"
        output = self.run_choices(choices)
        self.assertIn("student-11 joined the waitlist at position 1.", output)
        self.assertIn("1. student-11 — eligible", output)
        self.assertIn(
            "student-01 was dropped; student-11 was promoted from the waitlist.", output
        )
        self.assertIn("Enrolled (10/10):", output)
        self.assertIn("student-02, student-03", output)
        self.assertIn("student-11", output)
        self.assertIn("Waitlist: (empty)", output)

    def test_user_supplied_prerequisites_and_invalid_menu_choice_are_clear(self) -> None:
        output = self.run_choices(
            "7\n1\nlearner-x\nCS-101\n1\nlearner-x\nCS-101, MATH-100\n5\n",
            prerequisites="CS-101, MATH-100",
        )
        self.assertIn("Choose a number from 1 to 5.", output)
        self.assertIn("learner-x is not eligible", output)
        self.assertIn("learner-x successfully enrolled in Advanced Python.", output)

    def test_no_prerequisites_can_be_configured_without_external_data(self) -> None:
        output = self.run_choices("1\nlearner-free\n3\n5\n", prerequisites="")
        self.assertIn("Prerequisites: (none)", output)
        self.assertIn("learner-free successfully enrolled in Advanced Python.", output)

    def test_eof_exits_cleanly(self) -> None:
        output = self.run_choices("")
        self.assertIn("COURSE WAITLIST SYSTEM", output)


if __name__ == "__main__":
    unittest.main()
