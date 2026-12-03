"""Run the golden questions and print the automatic source and span checks.

    .venv/bin/python evals/run.py
"""

import ast
import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rag import build_query_engine, format_response  # noqa: E402

GOLDEN = Path(__file__).resolve().parent / "golden.jsonl"
RESULTS = Path(__file__).resolve().parent / "results"


def load_cases(path: Path) -> list[dict]:
    """Read golden cases from a JSON array or from one JSON object per line."""
    text = path.read_text().strip()
    if text.startswith("["):
        cases = json.loads(text)
    else:
        cases = [json.loads(line) for line in text.splitlines() if line.strip()]
    if not isinstance(cases, list) or not cases:
        raise SystemExit(f"No cases in {path}")
    return cases


def split_response(text: str) -> tuple[str, str | None]:
    """Pull the answer text and source filename out of an Answer / Source block."""
    match = re.search(r"(?is)^Answer:\s*(.*?)(?:\nSource:\s*(.*))?$", text.strip())
    if not match:
        return text.strip(), None
    source = (match.group(2) or "").strip()
    if not source or source.lower() == "none":
        return match.group(1).strip(), None
    return match.group(1).strip(), source


def automatic_checks(case: dict, answer: str, source: str | None) -> dict:
    """Source must match, required spans must appear, and forbidden spans must not."""
    expected_source = case.get("expected_source")
    source_ok = source is None if expected_source is None else source == expected_source
    missing = [span for span in case.get("must_include", []) if span not in answer]
    forbidden = [span for span in case.get("must_not_include", []) if span in answer]
    return {
        "source_ok": source_ok,
        "missing_spans": missing,
        "forbidden_spans": forbidden,
        "passed": source_ok and not missing and not forbidden,
    }


def ask(engine, case: dict) -> dict:
    """Query the index for one case and attach the automatic check results."""
    formatted = format_response(engine.query(case["question"]))
    answer, source = split_response(formatted)
    checks = automatic_checks(case, answer, source)
    return {
        "id": case["id"],
        "question": case["question"],
        "expected_answer": case["expected_answer"],
        "expected_source": case.get("expected_source"),
        "abstain": case.get("abstain", False),
        "answer": answer,
        "source": source,
        **checks,
    }


def readable_error(text: str) -> dict:
    """Split an API error into a short message and a nested detail object."""
    start = text.find("{")
    if start == -1:
        return {"message": text.strip()}
    summary = text[:start].strip(" .")
    try:
        detail = ast.literal_eval(text[start:])
    except (SyntaxError, ValueError):
        return {"message": text.strip()}
    if not isinstance(detail, dict):
        return {"message": text.strip()}
    error = {"message": summary or text.strip()}
    error["detail"] = detail
    return error


def print_result(result: dict) -> None:
    """Print PASS or FAIL, and the failed source or span details."""
    mark = "PASS" if result["passed"] else "FAIL"
    print(f"{mark}  {result['id']}")
    if result["passed"]:
        return
    expected = result["expected_source"] or "no source"
    actual = result["source"] or "no source"
    if not result["source_ok"]:
        print(f"      source: expected {expected}, got {actual}")
    if result["missing_spans"]:
        print(f"      missing: {', '.join(result['missing_spans'])}")
    if result["forbidden_spans"]:
        print(f"      forbidden: {', '.join(result['forbidden_spans'])}")


def main() -> None:
    """Run every golden case, print the score, and write a timestamped results file."""
    cases = load_cases(GOLDEN)
    engine, status = build_query_engine()
    print(status)

    results = []
    for index, case in enumerate(cases, start=1):
        print(f"[{index}/{len(cases)}] {case['id']}", flush=True)
        try:
            result = ask(engine, case)
        except Exception as exc:
            result = {
                "id": case["id"],
                "question": case["question"],
                "expected_answer": case["expected_answer"],
                "expected_source": case.get("expected_source"),
                "abstain": case.get("abstain", False),
                "answer": "",
                "source": None,
                "source_ok": False,
                "missing_spans": list(case.get("must_include", [])),
                "forbidden_spans": [],
                "passed": False,
                "error": readable_error(str(exc)),
            }
            print(f"      error: {exc}")
        results.append(result)
        print_result(result)

    RESULTS.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%dT%H%M%S")
    path = RESULTS / f"{stamp}.json"
    path.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n")

    passed = sum(1 for result in results if result["passed"])
    print(f"\n{passed}/{len(results)} passed automatic checks")
    print(f"Wrote {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
