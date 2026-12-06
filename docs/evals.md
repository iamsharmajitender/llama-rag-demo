# Evals

The golden set checks that the assistant states the fact in the policies and refuses questions the policies do not answer. `evals/run.py` asks the query engine directly, the same path as `python demo.py`. It does not call `POST /ask`.

## Contents

- [Golden cases](#golden-cases)
- [What one run does](#what-one-run-does)
- [Automatic checks](#automatic-checks)
- [Scoring a result by hand](#scoring-a-result-by-hand)
- [Judge prompt](#judge-prompt)

You need the same setup as a normal start: Ollama running, `nomic-embed-text` pulled, and `GOOGLE_API_KEY` in `.env`. If `storage/` is missing, the run builds the index before the first question.

```bash
.venv/bin/python evals/run.py
```

The script prints `PASS` or `FAIL` for each case, then `passed/total`. It writes `evals/results/<timestamp>.json`. That folder is listed in `.gitignore`.

## Golden cases

`evals/golden.jsonl` is one JSON array of 18 cases. Fifteen ask for a fact that is in the policies, three per file. Three ask for something the policies do not state, and the expected behavior is the abstain line.

| Field | Meaning |
|-------|---------|
| `id` | Short name printed with the result, such as `remote-hybrid-days`. |
| `question` | Sent to the query engine unchanged. |
| `expected_answer` | The fact a person should see, or the abstain sentence from `rag/prompts.py`. |
| `expected_source` | The policy filename. `null` when the assistant should abstain. |
| `abstain` | `true` when the documents do not state the fact. The automatic check does not read this flag. The checklist and the judge do. |
| `must_include` | Substrings that must appear in the answer. |
| `must_not_include` | Substrings that must not appear. Used to catch a nearby but wrong figure, such as `AUD 120` on the meal-allowance case. |

A grounded case looks like this:

```json
{
  "id": "expense-meal-allowance",
  "question": "What is the daily meal allowance for overnight domestic travel in Australia?",
  "expected_answer": "The daily meal allowance for overnight travel within Australia is AUD 85.",
  "must_include": ["AUD 85"],
  "must_not_include": ["AUD 120"],
  "expected_source": "expense-reimbursement-policy.txt",
  "abstain": false
}
```

An abstain case expects the fixed customer-care sentence, a null source, and no invented amount:

```json
{
  "id": "abstain-referral-bonus",
  "question": "What is the employee referral bonus?",
  "expected_answer": "I could not find that in the available documents. Please reach out to customercare@jitu.com.",
  "must_include": ["could not find that in the available documents", "customercare@jitu.com"],
  "must_not_include": ["AUD"],
  "expected_source": null,
  "abstain": true
}
```

## What one run does

1. Load every case from `evals/golden.jsonl`. A JSON array and one JSON object per line are both accepted.
2. Load `storage/`, or build it from `data/` when the folder is absent.
3. For each case, query the engine and split the reply on `Answer:` and `Source:`. A missing source line, or `Source: none`, becomes `null`.
4. Run the automatic checks and print the result.
5. If the query raises, the case is a failure. The result keeps the exception as `error`, with a short message and the nested detail when the text contains a dict. `missing_spans` is every required span, because the answer is empty.

## Automatic checks

These look for exact strings. They do not decide whether a paraphrase is right, or whether the answer invented a fact that is not listed in `must_not_include`.

| Check | Pass when |
|-------|-----------|
| `source_ok` | `source` equals `expected_source`. When the expected source is `null`, the actual source must be `null`. |
| `missing_spans` | Empty. Every `must_include` string appears in the answer. |
| `forbidden_spans` | Empty. No `must_not_include` string appears in the answer. |
| `passed` | The source matches, nothing required is missing, and nothing forbidden is present. |

Each record in the results file keeps the question, `expected_answer`, `expected_source`, `abstain`, the model's `answer` and `source`, and those four check fields.

## Scoring a result by hand

Report `passed / total`, and for each miss the id plus the check that failed. A case passes only when fact, source, and no-invention are all pass. The automatic checks can miss a wrong paraphrase and can miss an invented detail that was not listed in `must_not_include`. Use the checklist or the judge for that. If the automatic result and the hand mark disagree, the hand mark wins.

Read one result at a time. Do not open the retrieved chunks. Mark each check pass or fail.

1. **Fact.** The answer states the fact in `expected_answer`, in those words or a fair paraphrase. If `abstain` is true, the answer must say the fact was not found and point to customer care. A nearby policy is a fail.
2. **Source.** `source` equals `expected_source`. If `expected_source` is null, `source` must be null. Any filename on an abstain is a fail.
3. **No invention.** The answer adds no number, email, time, role, or rule that is not in `expected_answer`.

## Judge prompt

Send this to a second model, not the one that wrote the answer. Fill the braces from the result. Do not attach retrieved chunks or policy files.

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
