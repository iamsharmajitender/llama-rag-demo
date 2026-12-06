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

    def test_diagram_pages_embed_svg_pictures(self) -> None:
        for name in ("architecture", "request"):
            page = (ROOT / "docs" / f"{name}.md").read_text()
            svg = (ROOT / "docs" / f"{name}.svg").read_text()
            self.assertIn(f"]({name}.svg)", page)
            self.assertTrue(svg.lstrip().startswith("<svg"))
            self.assertIn("xmlns=\"http://www.w3.org/2000/svg\"", svg)
            self.assertTrue(svg.rstrip().endswith("</svg>"))
