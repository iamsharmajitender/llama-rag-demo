import unittest
from pathlib import Path

from rag.formatting import confidence_percent, format_response
from rag.prompts import ABSTAIN_ANSWER, QA_PROMPT, REFINE_PROMPT

DATA = Path(__file__).resolve().parents[1] / "data"


class FakeNode:
    def __init__(self, name: str, text: str, score: float | None = None):
        self.metadata = {"file_name": name}
        self.node = self
        self._text = text
        self.score = score

    def get_content(self) -> str:
        return self._text


class FakeResponse:
    def __init__(self, text: str, nodes: list[FakeNode]):
        self._text = text
        self.source_nodes = nodes

    def __str__(self) -> str:
        return self._text


def load(name: str) -> str:
    return (DATA / name).read_text()


class FormatResponseTests(unittest.TestCase):
    def test_cites_only_the_document_that_contains_the_answer(self) -> None:
        answer = (
            "Suspected security incidents must be reported to security@acme.example "
            "within one hour of discovery, and you should not attempt to investigate "
            "or delete evidence yourself."
        )
        raw = (
            f"Answer: {answer}\n"
            "Source: information-security-policy.txt, code-of-conduct-policy.txt, "
            "remote-work-policy.txt"
        )
        response = FakeResponse(
            raw,
            [
                FakeNode("information-security-policy.txt", load("information-security-policy.txt")),
                FakeNode("code-of-conduct-policy.txt", load("code-of-conduct-policy.txt")),
                FakeNode("remote-work-policy.txt", load("remote-work-policy.txt")),
            ],
        )

        formatted = format_response(response)

        self.assertIn(answer, formatted)
        self.assertTrue(formatted.endswith("Source: information-security-policy.txt"))
        self.assertNotIn("code-of-conduct-policy.txt", formatted)
        self.assertNotIn("remote-work-policy.txt", formatted)

    def test_keeps_a_single_named_source(self) -> None:
        raw = (
            "Answer: Hybrid employees must attend the office at least two days per week.\n"
            "Source: remote-work-policy.txt"
        )
        response = FakeResponse(
            raw,
            [
                FakeNode("remote-work-policy.txt", load("remote-work-policy.txt")),
                FakeNode("leave-and-time-off-policy.txt", load("leave-and-time-off-policy.txt")),
            ],
        )

        self.assertTrue(
            format_response(response).endswith("Source: remote-work-policy.txt")
        )

    def test_not_found_uses_the_customer_care_reply(self) -> None:
        raw = (
            "Answer: I could not find that in the available documents.\n"
            "Source: none"
        )
        response = FakeResponse(
            raw,
            [FakeNode("information-security-policy.txt", load("information-security-policy.txt"))],
        )

        formatted = format_response(response)

        self.assertEqual(formatted, f"Answer: {ABSTAIN_ANSWER}")
        self.assertNotIn("Source:", formatted)
        self.assertNotIn("information-security-policy.txt", formatted)

    def test_confidence_uses_the_cited_files_best_score(self) -> None:
        response = FakeResponse(
            "Answer: Two days.\nSource: remote-work-policy.txt",
            [
                FakeNode("expense-reimbursement-policy.txt", "unrelated", score=5.0),
                FakeNode("remote-work-policy.txt", "two days", score=0.0),
                FakeNode("remote-work-policy.txt", "at least two days", score=2.0),
            ],
        )

        self.assertEqual(confidence_percent(response, "remote-work-policy.txt"), 88)

    def test_confidence_is_absent_without_a_cited_file(self) -> None:
        response = FakeResponse(
            "Answer: I could not find that.\nSource: none",
            [FakeNode("remote-work-policy.txt", "two days", score=2.0)],
        )

        self.assertIsNone(confidence_percent(response, None))
        self.assertIsNone(confidence_percent(response, "none"))

    def test_prompts_require_abstention_instead_of_invention(self) -> None:
        for prompt in (QA_PROMPT, REFINE_PROMPT):
            text = prompt.template
            self.assertIn(ABSTAIN_ANSWER, text)
            self.assertIn("Do not invent", text)
            self.assertIn("jitu.com", text)


if __name__ == "__main__":
    unittest.main()
