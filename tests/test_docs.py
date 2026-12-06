import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"


class DiagramDocsTests(unittest.TestCase):
    def test_readme_links_renderable_diagram_pages(self) -> None:
        readme = README.read_text()
        self.assertIn("docs/architecture.md", readme)
        self.assertIn("docs/request.md", readme)
        self.assertNotIn("docs/architecture.html", readme)
        self.assertNotIn("docs/request.html", readme)
        self.assertFalse((ROOT / "docs/architecture.html").exists())
        self.assertFalse((ROOT / "docs/request.html").exists())

    def test_readme_points_at_split_docs(self) -> None:
        readme = README.read_text()
        for name in ("storage", "retrieval", "api", "evals"):
            self.assertIn(f"docs/{name}.md", readme)
            self.assertTrue((ROOT / "docs" / f"{name}.md").is_file())
        self.assertIn("customercare@jitu.com", readme)
        self.assertNotIn("customer care at jitu.com", readme)
        self.assertIn("requirements.txt", readme)
        self.assertTrue((ROOT / "requirements.txt").is_file())
        scoring = (ROOT / "evals" / "SCORING.md").read_text()
        self.assertIn("docs/evals.md", scoring)

    def test_readme_contents_links_every_concept(self) -> None:
        readme = README.read_text()
        self.assertIn("## Contents", readme)
        for link in (
            "#demo",
            "#what-you-can-ask",
            "#quick-start",
            "#architecture",
            "#what-happens-to-one-question",
            "#http-api",
            "#knobs",
            "#layout",
            "#commands",
            "docs/architecture.md#build-the-index",
            "docs/architecture.md#retrieve-then-rerank",
            "docs/architecture.md#stay-inside-the-docs",
            "docs/request.md",
            "docs/storage.md#chunk-record",
            "docs/storage.md#metadata-on-each-chunk",
            "docs/storage.md#vector-store-maps",
            "docs/retrieval.md#chunking",
            "docs/retrieval.md#similarity-search",
            "docs/retrieval.md#rerank",
            "docs/retrieval.md#fusion-and-answer-synthesis",
            "docs/api.md#request",
            "docs/api.md#response",
            "docs/api.md#errors",
            "docs/evals.md#golden-cases",
            "docs/evals.md#what-one-run-does",
            "docs/evals.md#automatic-checks",
            "docs/evals.md#scoring-a-result-by-hand",
            "docs/evals.md#judge-prompt",
        ):
            self.assertIn(f"]({link})", readme)
        architecture = (ROOT / "docs" / "architecture.md").read_text()
        self.assertIn('id="build-the-index"', architecture)
        self.assertIn('id="retrieve-then-rerank"', architecture)
        self.assertIn('id="stay-inside-the-docs"', architecture)
        self.assertIn('id="response"', (ROOT / "docs" / "api.md").read_text())

    def test_diagram_pages_embed_svg_pictures(self) -> None:
        for name in ("architecture", "request"):
            page = (ROOT / "docs" / f"{name}.md").read_text()
            svg = (ROOT / "docs" / f"{name}.svg").read_text()
            self.assertIn(f"]({name}.svg)", page)
            self.assertTrue(svg.lstrip().startswith("<svg"))
            self.assertIn("xmlns=\"http://www.w3.org/2000/svg\"", svg)
            self.assertTrue(svg.rstrip().endswith("</svg>"))
