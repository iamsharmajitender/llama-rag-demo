"""Calls the policy API and resolves a cited file inside data/."""

import html
import os
from pathlib import Path

import httpx

from rag.config import DATA_DIR

SUGGESTIONS = [
    "How many days per week must a hybrid employee come into the office?",
    "Within how many days must an expense claim be lodged?",
    "How quickly must a suspected security incident be reported?",
    "What is the employee referral bonus?",
]


def policy_names() -> list[str]:
    folder = Path(DATA_DIR)
    if not folder.is_dir():
        return []
    return sorted(path.stem.replace("-", " ") for path in folder.glob("*.txt"))


def api_url() -> str:
    return os.getenv("POLICY_API_URL", "http://127.0.0.1:8000").rstrip("/")


def answer_question(question: str) -> dict:
    try:
        response = httpx.post(
            f"{api_url()}/ask",
            json={"question": question.strip()},
            timeout=120,
        )
    except httpx.HTTPError:
        return {
            "role": "assistant",
            "content": "The policy API is not running. Start it, then ask again.",
            "error": True,
        }
    if response.status_code != 200:
        message = "I could not answer that just now."
        try:
            message = response.json()["error"]["message"]
        except (ValueError, KeyError, TypeError):
            pass
        return {"role": "assistant", "content": message, "error": True}
    payload = response.json()
    return {
        "role": "assistant",
        "content": payload["answer"],
        "source": payload.get("source"),
        "confidence": payload.get("confidence"),
    }


def policy_file(name: str | None) -> Path | None:
    if not name or name == "none":
        return None
    root = Path(DATA_DIR).resolve()
    candidate = (root / Path(name).name).resolve()
    if candidate.is_file() and candidate.parent == root:
        return candidate
    return None


def source_file(result: dict) -> Path | None:
    if result.get("error"):
        return None
    return policy_file(result.get("source"))


def assistant_text(result: dict, *, highlight: bool = False) -> str:
    content = html.escape(str(result["content"]))
    if highlight:
        content = f"<mark>{content}</mark>"
    confidence = result.get("confidence")
    if isinstance(confidence, bool) or not isinstance(confidence, int):
        return content
    return f"{content}\n\nConfidence: {confidence}%"
