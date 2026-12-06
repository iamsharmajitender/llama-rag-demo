# HTTP API

The service exposes one application route, `POST /ask`. FastAPI also serves its own schema at `GET /docs`, `GET /redoc`, and `GET /openapi.json`. The chat calls `POST /ask`. The terminal does not. It calls the query engine in process.

## Contents

- [Request](#request)
- [Response](#response)
- [Errors](#errors)

## Request

`POST /ask` with `Content-Type: application/json`.

| Field | Type | Rule |
|-------|------|------|
| `question` | string | Required. Leading and trailing spaces are removed. A blank string is rejected. |

```json
{ "question": "How many days per week must a hybrid employee come into the office?" }
```

<a id="response"></a>

## Response `200`

| Field | Type | Meaning |
|-------|------|---------|
| `answer` | string | One to three sentences, or the abstain line. |
| `source` | string or `null` | The policy file the answer was drawn from. `null` when the assistant abstains. |
| `confidence` | integer or `null` | The cross-encoder logit for that file, passed through a logistic function and rounded to 0–100. `null` when there is no source, or when the cited chunk has no score. |

```json
{
  "answer": "Hybrid employees must attend the office at least two days per week.",
  "source": "remote-work-policy.txt",
  "confidence": 88
}
```

An abstention looks like this. The answer text is fixed in `rag/prompts.py`.

```json
{
  "answer": "I could not find that in the available documents. Please reach out to customercare@jitu.com.",
  "source": null,
  "confidence": null
}
```

## Errors

| Status | `error.code` | When |
|--------|----------------|------|
| `422` | `VALIDATION_ERROR` | `question` is missing or blank. |
| `500` | `QUERY_FAILED` | Retrieval or the model call failed. The message is generic. The internal exception is not returned. |

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Question is required",
    "details": [{ "loc": ["body", "question"], "msg": "Question is required" }]
  }
}
```

`details` is present on validation errors only.
