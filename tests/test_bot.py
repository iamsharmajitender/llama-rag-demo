import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import httpx

from bot.client import answer_question, assistant_text, policy_names, source_file

DATA = Path(__file__).resolve().parents[1] / "data"


class PolicyFileTests(unittest.TestCase):
    def test_names_come_from_the_policy_folder(self) -> None:
        names = policy_names()
        self.assertIn("remote work policy", names)
        self.assertEqual(names, sorted(names))

    def test_source_file_stays_inside_the_policy_folder(self) -> None:
        path = source_file({"source": "remote-work-policy.txt"})
        self.assertEqual(path, (DATA / "remote-work-policy.txt").resolve())

    def test_source_file_rejects_a_path_outside_the_folder(self) -> None:
        self.assertIsNone(source_file({"source": "../.env"}))
        self.assertIsNone(source_file({"source": "/etc/passwd"}))

    def test_source_file_ignores_missing_and_abstained_sources(self) -> None:
        self.assertIsNone(source_file({}))
        self.assertIsNone(source_file({"source": None}))
        self.assertIsNone(source_file({"source": "none"}))
        self.assertIsNone(source_file({"source": "missing-policy.txt"}))

    def test_source_file_ignores_an_error_payload(self) -> None:
        self.assertIsNone(
            source_file({"source": "remote-work-policy.txt", "error": True})
        )

    def test_assistant_text_shows_the_confidence_percentage(self) -> None:
        text = assistant_text(
            {
                "content": "At least two days.",
                "source": "remote-work-policy.txt",
                "confidence": 88,
            }
        )
        self.assertEqual(text, "At least two days.\n\nConfidence: 88%")

    def test_assistant_text_leaves_an_abstention_unchanged(self) -> None:
        text = assistant_text({"content": "I could not find that.", "source": None})
        self.assertEqual(text, "I could not find that.")

    def test_assistant_text_escapes_html(self) -> None:
        text = assistant_text({"content": "<script>alert(1)</script>"})
        self.assertEqual(text, "&lt;script&gt;alert(1)&lt;/script&gt;")
        self.assertNotIn("<script>", text)

    def test_assistant_text_highlights_the_answer_and_not_the_confidence(self) -> None:
        text = assistant_text(
            {"content": "At least two days.", "confidence": 88},
            highlight=True,
        )
        self.assertEqual(text, "<mark>At least two days.</mark>\n\nConfidence: 88%")


class AnswerQuestionTests(unittest.TestCase):
    def test_posts_the_question_and_returns_the_answer(self) -> None:
        response = Mock(status_code=200)
        response.json.return_value = {
            "answer": "At least two days.",
            "source": "remote-work-policy.txt",
            "confidence": 88,
        }
        with patch("bot.client.httpx.post", return_value=response) as post:
            result = answer_question("  How many office days?  ")

        self.assertEqual(result["content"], "At least two days.")
        self.assertEqual(result["source"], "remote-work-policy.txt")
        self.assertEqual(result["confidence"], 88)
        self.assertNotIn("error", result)
        post.assert_called_once_with(
            "http://127.0.0.1:8000/ask",
            json={"question": "How many office days?"},
            timeout=120,
        )

    def test_null_source_stays_null(self) -> None:
        response = Mock(status_code=200)
        response.json.return_value = {"answer": "I could not find that.", "source": None}
        with patch("bot.client.httpx.post", return_value=response):
            result = answer_question("What is the referral bonus?")

        self.assertIsNone(result["source"])
        self.assertNotIn("error", result)

    def test_connection_error_asks_to_start_the_api(self) -> None:
        with patch("bot.client.httpx.post", side_effect=httpx.ConnectError("refused")):
            result = answer_question("Who approves expenses?")

        self.assertTrue(result["error"])
        self.assertIn("not running", result["content"])
        self.assertNotIn("source", result)

    def test_api_error_uses_the_response_message(self) -> None:
        response = Mock(status_code=500)
        response.json.return_value = {"error": {"message": "I could not answer that just now."}}
        with patch("bot.client.httpx.post", return_value=response):
            result = answer_question("Who approves expenses?")

        self.assertEqual(result["content"], "I could not answer that just now.")
        self.assertTrue(result["error"])

    def test_api_error_without_json_uses_a_fallback(self) -> None:
        response = Mock(status_code=502)
        response.json.side_effect = ValueError("not json")
        with patch("bot.client.httpx.post", return_value=response):
            result = answer_question("Who approves expenses?")

        self.assertEqual(result["content"], "I could not answer that just now.")
        self.assertTrue(result["error"])

    def test_custom_api_url_is_used(self) -> None:
        response = Mock(status_code=200)
        response.json.return_value = {"answer": "Two days.", "source": None}
        with patch.dict("os.environ", {"POLICY_API_URL": "http://localhost:9000/"}):
            with patch("bot.client.httpx.post", return_value=response) as post:
                answer_question("office days")

        self.assertEqual(post.call_args.args[0], "http://localhost:9000/ask")


if __name__ == "__main__":
    unittest.main()
