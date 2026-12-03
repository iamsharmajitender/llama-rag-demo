import html
import unittest
from pathlib import Path

from bot.highlight import highlighted_source, passage_parts

DATA = Path(__file__).resolve().parents[1] / "data"


def _plain(rendered: str) -> str:
    text = rendered.replace('<mark id="cited-passage">', "").replace("</mark>", "")
    return html.unescape(text)


class PassageTests(unittest.TestCase):
    def test_marks_the_sentence_the_answer_came_from(self) -> None:
        document = (DATA / "remote-work-policy.txt").read_text()
        answer = "Hybrid employees must attend the office at least two days per week."
        before, match, after = passage_parts(document, answer)

        self.assertIn("at least two days per week", match)
        self.assertNotIn("stipend", match)
        self.assertNotIn("Purpose", match)
        self.assertEqual(before + match + after, document)

        rendered = highlighted_source(document, answer)
        self.assertEqual(rendered.count("<mark"), 1)
        self.assertEqual(_plain(rendered), document)

    def test_leaves_an_unrelated_answer_unmarked(self) -> None:
        document = (DATA / "remote-work-policy.txt").read_text()
        rendered = highlighted_source(document, "employee referral bonus")
        self.assertNotIn("<mark", rendered)
        self.assertEqual(_plain(rendered), document)

    def test_escapes_markup_around_the_cited_sentence(self) -> None:
        rendered = highlighted_source("Use <b>tags</b> in the policy.\n", "tags in the policy")
        self.assertNotIn("<b>", rendered)
        self.assertIn("&lt;b&gt;", rendered)
        self.assertIn("<mark", rendered)
        self.assertEqual(_plain(rendered), "Use <b>tags</b> in the policy.\n")

    def test_blank_answer_is_not_highlighted(self) -> None:
        before, match, after = passage_parts("A full sentence here.\n", "   ")
        self.assertEqual(match, "")
        self.assertEqual(before, "A full sentence here.\n")
        self.assertEqual(after, "")
