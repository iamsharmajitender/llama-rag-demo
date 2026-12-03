"""Find the policy sentence an answer came from and mark it for the chat."""

import html
import re

_TOKEN = re.compile(r"[a-z0-9@.+]+")


def _tokens(text: str) -> set[str]:
    tokens = set()
    for token in _TOKEN.findall(text.lower()):
        token = token.strip(".")
        if len(token) > 2:
            tokens.add(token)
    return tokens


def _sentence_spans(text: str) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []
    start = 0
    length = len(text)
    while start < length:
        while start < length and text[start].isspace():
            start += 1
        if start >= length:
            break
        end = start
        while end < length:
            if text[end] in ".!?":
                end += 1
                break
            if text[end] == "\n" and end + 1 < length and text[end + 1] == "\n":
                break
            end += 1
        if end == start:
            break
        spans.append((start, end))
        start = end
    return spans


def passage_parts(document: str, answer: str) -> tuple[str, str, str]:
    """Split a policy into the text before, inside, and after the cited sentence.

    The cited sentence is the shortest span that shares the most words with the
    answer. A weak overlap leaves the match empty.
    """
    answer_tokens = _tokens(answer)
    if not answer_tokens:
        return document, "", ""

    spans = _sentence_spans(document)
    windows: list[tuple[int, int]] = []
    for index, (start, end) in enumerate(spans):
        windows.append((start, end))
        if index + 1 < len(spans):
            next_start, next_end = spans[index + 1]
            if document[end:next_start].strip() == "":
                windows.append((start, next_end))

    best: tuple[int, int, int] | None = None
    best_key: tuple[int, int, int] | None = None
    for start, end in windows:
        score = len(answer_tokens & _tokens(document[start:end]))
        if score == 0:
            continue
        key = (score, -(end - start), -start)
        if best_key is None or key > best_key:
            best_key = key
            best = (start, end, score)

    if best is None:
        return document, "", ""
    start, end, score = best
    if score < min(3, len(answer_tokens)):
        return document, "", ""
    return document[:start], document[start:end], document[end:]


def highlighted_source(document: str, answer: str) -> str:
    """Return the policy as HTML with the cited sentence wrapped in mark."""
    before, match, after = passage_parts(document, answer)
    if not match:
        return html.escape(document)
    return (
        f"{html.escape(before)}"
        f'<mark id="cited-passage">{html.escape(match)}</mark>'
        f"{html.escape(after)}"
    )
