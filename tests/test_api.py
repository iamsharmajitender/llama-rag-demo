import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from api.app import create_app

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


class StubEngine:
    def __init__(self, response=None, error: Exception | None = None):
        self.response = response
        self.error = error
        self.questions: list[str] = []

    def query(self, question: str):
        self.questions.append(question)
        if self.error is not None:
            raise self.error
        return self.response


def cited_response() -> FakeResponse:
    text = (DATA / "remote-work-policy.txt").read_text()
    answer = "Hybrid employees must attend the office at least two days per week."
    return FakeResponse(
        f"Answer: {answer}\nSource: remote-work-policy.txt",
        [FakeNode("remote-work-policy.txt", text)],
    )


class AskApiTests(unittest.TestCase):
    def test_ask_returns_answer_and_source(self) -> None:
        engine = StubEngine(cited_response())
        with TestClient(create_app(engine)) as client:
            response = client.post(
                "/ask",
                json={"question": "  How many office days?  "},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "answer": "Hybrid employees must attend the office at least two days per week.",
                "source": "remote-work-policy.txt",
                "confidence": None,
            },
        )
        self.assertEqual(engine.questions, ["How many office days?"])

    def test_abstain_returns_a_null_source(self) -> None:
        engine = StubEngine(
            FakeResponse(
                "Answer: I could not find that in the available documents.\nSource: none",
                [],
            )
        )
        with TestClient(create_app(engine)) as client:
            response = client.post("/ask", json={"question": "What is the referral bonus?"})

        body = response.json()
        self.assertEqual(response.status_code, 200)
        self.assertIn("could not find that in the available documents", body["answer"])
        self.assertIsNone(body["source"])
        self.assertIsNone(body["confidence"])

    def test_ask_returns_confidence_for_the_cited_file(self) -> None:
        text = (DATA / "remote-work-policy.txt").read_text()
        engine = StubEngine(
            FakeResponse(
                "Answer: At least two days.\nSource: remote-work-policy.txt",
                [
                    FakeNode("expense-reimbursement-policy.txt", "other", score=5.0),
                    FakeNode("remote-work-policy.txt", text, score=2.0),
                ],
            )
        )
        with TestClient(create_app(engine)) as client:
            response = client.post("/ask", json={"question": "How many office days?"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["confidence"], 88)

    def test_blank_question_is_rejected(self) -> None:
        with TestClient(create_app(StubEngine(cited_response()))) as client:
            response = client.post("/ask", json={"question": "   "})

        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["error"]["code"], "VALIDATION_ERROR")

    def test_missing_question_is_rejected(self) -> None:
        with TestClient(create_app(StubEngine(cited_response()))) as client:
            response = client.post("/ask", json={})

        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["error"]["code"], "VALIDATION_ERROR")

    def test_query_failure_hides_the_internal_error(self) -> None:
        engine = StubEngine(error=RuntimeError("gemini token leaked"))
        with TestClient(create_app(engine)) as client:
            response = client.post("/ask", json={"question": "Who approves expenses?"})

        self.assertEqual(response.status_code, 500)
        body = response.json()
        self.assertEqual(body["error"]["code"], "QUERY_FAILED")
        self.assertNotIn("gemini token leaked", response.text)
