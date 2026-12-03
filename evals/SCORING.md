# Scoring the golden set

Run the questions first:

```bash
.venv/bin/python evals/run.py
```

That writes `evals/results/<timestamp>.jsonl`. Each line has the question, `expected_answer`, `expected_source`, `abstain`, the model's `answer` and `source`, and the automatic checks (`source_ok`, `missing_spans`, `forbidden_spans`, `passed`).

Automatic checks only look for exact strings: the source filename, every `must_include` span, and no `must_not_include` span. They do not decide whether a paraphrase is right or whether the answer invented an extra fact. Use the checklist or the judge for that. If the two disagree, the manual mark wins.

A case passes only when fact, source, and no-invention are all pass. Report `passed / total` and the id plus the failed check for each miss.

## Manual checklist

Read one results line at a time. Do not open the retrieved chunks. Mark each check pass or fail.

1. **Fact.** The answer states the fact in `expected_answer`, in those words or a fair paraphrase. If `abstain` is true, the answer must say the fact was not found and point to customer care. A nearby policy is a fail.
2. **Source.** `source` equals `expected_source`. If `expected_source` is null, `source` must be null. Any filename on an abstain is a fail.
3. **No invention.** The answer adds no number, email, time, role, or rule that is not in `expected_answer`.

## Judge prompt

Send this to a second model, not the one that wrote the answer. Fill the braces from the results line. Do not attach retrieved chunks or policy files.

```text
You score one policy-assistant answer against a gold case. Return only JSON:
{"fact": 0 or 1, "source": 0 or 1, "no_invention": 0 or 1, "reason": "one sentence"}

fact: 1 if the answer states the gold fact, or abstains when abstain is true. A paraphrase is fine. A nearby but different fact is 0.
source: 1 if source equals expected_source. When expected_source is null, source must be null.
no_invention: 1 if the answer adds no number, email, time, role, or rule beyond the gold answer.

Question: {question}
Gold answer: {expected_answer}
Expected source: {expected_source}
Abstain: {abstain}
Candidate answer: {answer}
Candidate source: {source}
```

The case passes only when all three scores are 1. Keep `reason` so you can override the judge.
