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

    def test_readme_contents_links_pages_once(self) -> None:
        readme = README.read_text()
        contents = readme.split("## Contents", 1)[1].split("## Demo", 1)[0]
        for link in (
            "docs/architecture.md",
            "docs/request.md",
            "docs/storage.md",
            "docs/retrieval.md",
            "docs/api.md",
            "docs/evals.md",
            "#demo",
            "#what-you-can-ask",
            "#quick-start",
            "#architecture",
            "#http-api",
            "#knobs",
            "#layout",
            "#commands",
        ):
            self.assertIn(f"]({link})", contents)
        self.assertNotIn("#chunk-record", contents)
        self.assertNotIn("#golden-cases", contents)
        self.assertNotIn("docs/api.md#request", contents)

        pages = {
            "architecture.md": ("#what-each-box-does", "#build-the-index", "#retrieve-then-rerank", "#stay-inside-the-docs"),
            "storage.md": ("#chunk-record", "#metadata-on-each-chunk", "#vector-store-maps"),
            "retrieval.md": ("#chunking", "#similarity-search", "#rerank", "#fusion-and-answer-synthesis"),
            "api.md": ("#request", "#response", "#errors"),
            "evals.md": ("#golden-cases", "#what-one-run-does", "#automatic-checks", "#scoring-a-result-by-hand", "#judge-prompt"),
        }
        for name, links in pages.items():
            page = (ROOT / "docs" / name).read_text()
            page_contents = page.split("## Contents", 1)[1].split("## ", 1)[0]
            for link in links:
                self.assertIn(f"]({link})", page_contents)

    def test_diagram_pages_embed_svg_pictures(self) -> None:
        for name in ("architecture", "request"):
            page = (ROOT / "docs" / f"{name}.md").read_text()
            svg = (ROOT / "docs" / "architecture" / f"{name}.svg").read_text()
            self.assertIn(f"](architecture/{name}.svg)", page)
            self.assertTrue(svg.lstrip().startswith("<svg"))
            self.assertIn("xmlns=\"http://www.w3.org/2000/svg\"", svg)
            self.assertTrue(svg.rstrip().endswith("</svg>"))
