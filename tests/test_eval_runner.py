import unittest

from evals.run import automatic_checks, split_response


class AutomaticCheckTests(unittest.TestCase):
    def test_source_and_spans_pass(self) -> None:
        case = {
            "expected_source": "information-security-policy.txt",
            "must_include": ["security@acme.example", "one hour"],
            "must_not_include": [],
        }
        answer = (
            "Suspected security incidents must be reported to security@acme.example "
            "within one hour of discovery."
        )
        checks = automatic_checks(case, answer, "information-security-policy.txt")
        self.assertTrue(checks["passed"])

    def test_wrong_source_fails(self) -> None:
        case = {
            "expected_source": "information-security-policy.txt",
            "must_include": ["one hour"],
            "must_not_include": [],
        }
        checks = automatic_checks(case, "Report it within one hour.", "remote-work-policy.txt")
        self.assertFalse(checks["source_ok"])
        self.assertFalse(checks["passed"])

    def test_abstain_fails_when_a_source_is_present(self) -> None:
        case = {
            "expected_source": None,
            "must_include": ["could not find that in the available documents"],
            "must_not_include": ["AUD"],
        }
        answer = "I could not find that in the available documents."
        checks = automatic_checks(case, answer, "information-security-policy.txt")
        self.assertFalse(checks["source_ok"])

    def test_abstain_passes_without_a_source_line(self) -> None:
        case = {
            "expected_source": None,
            "must_include": ["customercare@jitu.com"],
            "must_not_include": ["AUD"],
        }
        answer = (
            "I could not find that in the available documents. "
            "Please reach out to customercare@jitu.com."
        )
        checks = automatic_checks(case, answer, None)
        self.assertTrue(checks["passed"])

    def test_missing_and_forbidden_spans(self) -> None:
        case = {
            "expected_source": "expense-reimbursement-policy.txt",
            "must_include": ["AUD 85"],
            "must_not_include": ["AUD 120"],
        }
        checks = automatic_checks(
            case,
            "The allowance is AUD 120.",
            "expense-reimbursement-policy.txt",
        )
        self.assertEqual(checks["missing_spans"], ["AUD 85"])
        self.assertEqual(checks["forbidden_spans"], ["AUD 120"])
        self.assertFalse(checks["passed"])

    def test_split_response_drops_a_none_source(self) -> None:
        answer, source = split_response(
            "Answer: I could not find that in the available documents.\nSource: none"
        )
        self.assertEqual(answer, "I could not find that in the available documents.")
        self.assertIsNone(source)


if __name__ == "__main__":
    unittest.main()
