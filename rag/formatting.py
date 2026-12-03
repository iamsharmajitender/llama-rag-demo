import math
import re

from rag.prompts import ABSTAIN_ANSWER


def cited_documents(response) -> list[str]:
    names: list[str] = []
    for node in response.source_nodes:
        name = node.metadata.get("file_name") or "unknown"
        if name not in names:
            names.append(name)
    return names


def _node_text(node) -> str:
    inner = getattr(node, "node", node)
    get_content = getattr(inner, "get_content", None)
    if callable(get_content):
        return get_content()
    return str(getattr(inner, "text", "") or "")


def _tokens(text: str) -> set[str]:
    return {token for token in re.findall(r"[a-z0-9@.+]+", text.lower()) if len(token) > 2}


def _claimed_sources(raw: str) -> list[str]:
    match = re.search(r"(?im)^Source:\s*(.+)$", raw)
    if not match:
        return []
    claimed = []
    for part in match.group(1).split(","):
        name = part.strip()
        if name and name not in claimed:
            claimed.append(name)
    return claimed


def _is_abstention(raw: str, answer: str) -> bool:
    if _claimed_sources(raw) == ["none"]:
        return True
    lowered = answer.lower()
    return "could not find" in lowered or "jitu.com" in lowered


def supporting_document(response, answer: str) -> str:
    """Return the one retrieved file the answer actually comes from."""
    if _is_abstention(str(response), answer):
        return "none"

    texts: dict[str, list[str]] = {}
    order: list[str] = []
    for node in response.source_nodes:
        name = (node.metadata.get("file_name") or "unknown").strip()
        if name not in texts:
            texts[name] = []
            order.append(name)
        texts[name].append(_node_text(node))
    if not order:
        return "none"

    claimed = _claimed_sources(str(response))
    if claimed == ["none"]:
        return "none"

    valid_claimed = [name for name in claimed if name in texts]
    pool = valid_claimed or order
    if len(pool) == 1:
        return pool[0]

    answer_tokens = _tokens(answer)

    def overlap(name: str) -> int:
        return len(answer_tokens & _tokens(" ".join(texts[name])))

    best = max(pool, key=lambda name: (overlap(name), -pool.index(name)))
    if overlap(best) == 0:
        return pool[0]
    return best


def _node_score(node) -> float | None:
    score = getattr(node, "score", None)
    if score is None:
        return None
    try:
        value = float(score)
    except (TypeError, ValueError):
        return None
    if value != value:
        return None
    return value


def confidence_percent(response, source: str | None) -> int | None:
    """Map the cited passage's rerank score to a percentage.

    The cross-encoder returns a logit, not a probability. The logistic
    function turns that logit into a number from 0 to 100.
    """
    if not source or source == "none":
        return None
    best: float | None = None
    for node in response.source_nodes:
        name = (node.metadata.get("file_name") or "").strip()
        if name != source:
            continue
        score = _node_score(node)
        if score is None:
            continue
        best = score if best is None else max(best, score)
    if best is None:
        return None
    probability = 1.0 / (1.0 + math.exp(-best))
    return round(probability * 100)


def format_response(response) -> str:
    """Normalize LLM output into a fixed Answer / Source block."""
    raw = str(response).strip()
    answer_match = re.search(r"(?is)Answer:\s*(.*?)(?:\n\s*Source:|$)", raw)
    answer = answer_match.group(1).strip() if answer_match else raw
    answer = re.sub(r"\s+", " ", answer).strip()
    if _is_abstention(raw, answer):
        return f"Answer: {ABSTAIN_ANSWER}"
    source = supporting_document(response, answer)
    return f"Answer: {answer}\nSource: {source}"
