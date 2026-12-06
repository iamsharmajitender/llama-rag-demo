# Policy Assistant

Ask a question about company policy and get a short answer drawn only from the documents in this repo. The source line names the file the passage came from, so you can check the claim against the original text.

The same pipeline serves a terminal loop and a local HTTP API. The chat window calls that API. Embeddings run on your machine through [Ollama](https://ollama.com). The written answer comes from Gemini.

## Contents

| Concept | Where |
|---------|--------|
| [Demo](#demo) | This page |
| [What you can ask](#what-you-can-ask) | This page |
| [Quick start](#quick-start) | This page |
| [Architecture](#architecture) | This page |
| [What happens to one question](#what-happens-to-one-question) | This page |
| [Build the index](docs/architecture.md#build-the-index) | [Architecture diagram](docs/architecture.md) |
| [Retrieve, then rerank](docs/architecture.md#retrieve-then-rerank) | [Architecture diagram](docs/architecture.md) |
| [Stay inside the docs](docs/architecture.md#stay-inside-the-docs) | [Architecture diagram](docs/architecture.md) |
| [One chat question](docs/request.md) | [Request swimlane](docs/request.md) |
| [Stored index](docs/storage.md) | [Stored index](docs/storage.md) |
| [Chunk record](docs/storage.md#chunk-record) | [Stored index](docs/storage.md) |
| [Metadata on each chunk](docs/storage.md#metadata-on-each-chunk) | [Stored index](docs/storage.md) |
| [Vector store maps](docs/storage.md#vector-store-maps) | [Stored index](docs/storage.md) |
| [Retrieval choices](docs/retrieval.md) | [Retrieval choices](docs/retrieval.md) |
| [Chunking](docs/retrieval.md#chunking) | [Retrieval choices](docs/retrieval.md) |
| [Similarity search](docs/retrieval.md#similarity-search) | [Retrieval choices](docs/retrieval.md) |
| [Rerank](docs/retrieval.md#rerank) | [Retrieval choices](docs/retrieval.md) |
| [Fusion and answer synthesis](docs/retrieval.md#fusion-and-answer-synthesis) | [Retrieval choices](docs/retrieval.md) |
| [HTTP API](#http-api) | This page |
| [Request](docs/api.md#request) | [API contract](docs/api.md) |
| [Response](docs/api.md#response) | [API contract](docs/api.md) |
| [Errors](docs/api.md#errors) | [API contract](docs/api.md) |
| [Knobs](#knobs) | This page |
| [Layout](#layout) | This page |
| [Commands](#commands) | This page |
| [Evals](docs/evals.md) | [Evals](docs/evals.md) |
| [Golden cases](docs/evals.md#golden-cases) | [Evals](docs/evals.md) |
| [What one run does](docs/evals.md#what-one-run-does) | [Evals](docs/evals.md) |
| [Automatic checks](docs/evals.md#automatic-checks) | [Evals](docs/evals.md) |
| [Scoring a result by hand](docs/evals.md#scoring-a-result-by-hand) | [Evals](docs/evals.md) |
| [Judge prompt](docs/evals.md#judge-prompt) | [Evals](docs/evals.md) |

## Demo

https://github.com/user-attachments/assets/3f3ed504-02a0-45f6-83e8-a148aee34264

## What you can ask

The corpus is five plain-text policies for a fictional company, Acme:

- Code of conduct
- Expense reimbursement
- Leave and time off
- Information security
- Remote work

The chat window suggests a few questions, such as how many days a hybrid employee must be in the office, how soon an expense claim must be lodged, how quickly a suspected security incident must be reported, and what the employee referral bonus is. That last question is not in any policy. If the documents do not state the answer, the assistant does not guess. It says so and asks you to reach out to customercare@jitu.com.

## Quick start

You need Python 3.11+, [Ollama](https://ollama.com) running on this machine, and a Google API key.

```bash
ollama pull nomic-embed-text

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create `.env` in the repo root with your key. If the file already exists, add the line instead of replacing it.

```
GOOGLE_API_KEY=your-key
```

`.env` stays on your machine. It is listed in `.gitignore`. `sentence-transformers` pulls in PyTorch, so the first install is large. The first start also downloads the reranker `cross-encoder/ms-marco-MiniLM-L-6-v2`.

Ollama has to be running before the first question. Embeddings fail if it is not. The first start builds a vector index in `storage/`. Later starts load that folder. `scripts/stop.sh` deletes it, so the next start rebuilds the index from `data/`.

Terminal:

```bash
python demo.py
```

API and chat window:

```bash
scripts/start.sh
```

That starts the API at http://127.0.0.1:8000, the chat at http://127.0.0.1:8501, and opens the chat. The chat sends each question to `POST /ask`. Clicking the source file highlights the answer in the chat and marks the matching sentence in the policy.

## Architecture

Indexing happens once. Each question embeds locally, retrieves the nearest passages, and asks Gemini to answer from those passages only.

```mermaid
flowchart LR
  docs["Policy documents<br/>data/*.txt"]:::docs
  embed["Ollama embeddings<br/>nomic-embed-text"]:::model
  index["Vector index<br/>storage/"]:::store
  cli["Terminal"]:::you
  chat["Chat window"]:::you
  api["API<br/>POST /ask"]:::focal
  engine["Query engine<br/>top 10, then best 3"]:::focal
  gemini["Gemini<br/>gemini-3.5-flash-lite"]:::model
  answer["Cited answer<br/>Answer + Source"]:::out

  docs -->|chunks| embed
  embed -->|vectors| index
  cli -->|question| engine
  chat -->|question| api
  api -->|question| engine
  engine -.->|embed question| embed
  index -->|top 10| engine
  engine -->|3 passages| gemini
  gemini -->|answer| answer

  classDef docs fill:#ffffff,stroke:#1e293b,color:#1e293b,stroke-width:1.5px
  classDef model fill:#f8fafc,stroke:#64748b,color:#1e293b,stroke-width:1.5px
  classDef store fill:#e8eef6,stroke:#64748b,color:#1e293b,stroke-width:1.5px
  classDef you fill:#eef2f6,stroke:#94a3b8,color:#1e293b,stroke-width:1.5px
  classDef focal fill:#dbeafe,stroke:#3b82f6,color:#1e293b,stroke-width:2px
  classDef out fill:#ffffff,stroke:#1e293b,color:#1e293b,stroke-width:1.5px
```

A larger version of the same picture, with the index path and the question path drawn apart, is in [`docs/architecture.md`](docs/architecture.md). The same request as a swimlane, one chat question from the typed line to the cited answer, is in [`docs/request.md`](docs/request.md). How the index is written to disk is in [`docs/storage.md`](docs/storage.md). Chunking, cosine search, rerank, and the library options this demo leaves unused are in [`docs/retrieval.md`](docs/retrieval.md).

### What happens to one question

1. `rag/pipeline.py` loads `storage/` if it exists. Otherwise it reads `data/`, splits each file into chunks of 512 tokens with 64 tokens of overlap, embeds the chunks, and saves the index.
2. The question is embedded with the same local model, `nomic-embed-text`.
3. The index returns the 10 nearest chunks. A cross-encoder (`cross-encoder/ms-marco-MiniLM-L-6-v2`) keeps the best 3.
4. Each kept chunk is prefixed with `[Document: file-name]` so the model can see where the text came from.
5. Gemini (`gemini-3.5-flash-lite`) must answer in one to three sentences, using only that context. Retrieved text can be only loosely related. If it does not state the fact asked for, the model abstains and tells you to reach out to customercare@jitu.com.
6. `rag/formatting.py` prints `Answer:` and `Source:`. The source line is taken from the retrieved chunks, not from whatever file name the model wrote.

## HTTP API

The service exposes one application route, `POST /ask`. The chat calls it. The terminal does not. It calls the query engine in process. Field rules and the full error list are in [`docs/api.md`](docs/api.md).

```json
{ "question": "How many days per week must a hybrid employee come into the office?" }
```

```json
{
  "answer": "Hybrid employees must attend the office at least two days per week.",
  "source": "remote-work-policy.txt",
  "confidence": 88
}
```

An abstention uses the fixed text from `rag/prompts.py`. `source` and `confidence` are null.

```json
{
  "answer": "I could not find that in the available documents. Please reach out to customercare@jitu.com.",
  "source": null,
  "confidence": null
}
```

A blank question is `422` with `error.code` `VALIDATION_ERROR`:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Question is required",
    "details": [{ "loc": ["body", "question"], "msg": "Question is required" }]
  }
}
```

## Knobs

All of these live in `rag/config.py`.

| Setting | Value | Effect |
|---------|-------|--------|
| `SIMILARITY_TOP_K` | 10 | Chunks fetched from the index before reranking. |
| `RERANK_TOP_N` | 3 | Chunks sent to Gemini. |
| `RERANK_MODEL` | `cross-encoder/ms-marco-MiniLM-L-6-v2` | Local reranker. Downloaded on first use. |
| Chunk size / overlap | 512 / 64 | How the policy files are split. |
| `SHOW_CHUNKS` | `False` | Set to `True` and the terminal also prints the retrieved passages and scores. |

The API and the terminal share this configuration. The chat calls the API and does not print chunks.

## Layout

| Path | Role |
|------|------|
| `demo.py` | Terminal loop. Type `exit` to quit. Calls the query engine directly. |
| `api/app.py` | FastAPI service. `POST /ask` returns `answer`, `source`, and `confidence`. |
| `bot/app.py` | Chainlit chat. Suggests questions and asks `POST /ask`. |
| `rag/config.py` | Paths, models, chunk size, and how many chunks to retrieve. |
| `rag/pipeline.py` | Build or load the index and wire retrieval, reranking, and prompts. |
| `rag/prompts.py` | Instructions that keep the answer inside the retrieved text. |
| `rag/postprocessors.py` | Adds the file name to each chunk before it reaches the model. |
| `rag/formatting.py` | Turns the model output into `Answer` / `Source`. |
| `data/` | The five policy files. This is the only knowledge the assistant has. |
| `storage/` | Persisted index. Created on start. Deleted by `scripts/stop.sh`. |
| `requirements.txt` | Pinned Python packages. |
| `docs/architecture.md` | The architecture diagram. |
| `docs/request.md` | One chat question, from the typed line to the cited answer. |
| `docs/storage.md` | The JSON files written under `storage/`. |
| `docs/retrieval.md` | Splitter, search, rerank, and the unused library options. |
| `docs/api.md` | Request, response, and error contract for `POST /ask`. |
| `docs/evals.md` | The golden set, automatic checks, and how to score a run. |
| `evals/` | Golden questions and `evals/run.py`. |

## Commands

| Command | What it does |
|---------|----------------|
| `scripts/start.sh` | Start the API and the chat, then open the chat. |
| `scripts/stop.sh` | Stop the API and the chat, and delete the vector index. |
| `python demo.py` | Ask questions in the terminal. |
| `python -m unittest discover -s tests` | Run the tests. `tests.test_api` covers the API contract. |
| `.venv/bin/python evals/run.py` | Run the golden questions. How a case is scored is in [`docs/evals.md`](docs/evals.md). |

Change a policy file, run `scripts/stop.sh`, start again, and ask a question whose answer you can check in that file.
