# Policy assistant

Ask a question about company policy and get a short answer drawn only from the documents in this repo. The source line names the file the passage came from, so you can check the claim against the original text.

The same pipeline serves a terminal loop and a local HTTP API. The chat window calls that API. Embeddings run on your machine through [Ollama](https://ollama.com). The written answer comes from Gemini.

## What you can ask

The corpus is five plain-text policies for a fictional company, Acme:

- Code of conduct
- Expense reimbursement
- Leave and time off
- Information security
- Remote work

The chat window suggests a few questions, such as how many days a hybrid employee must be in the office, how soon an expense claim must be lodged, how quickly a suspected security incident must be reported, and what the employee referral bonus is. That last question is not in any policy. If the documents do not state the answer, the assistant does not guess. It says so and asks you to reach out to customer care at jitu.com.

## Quick start

You need Python 3.11+, a Google API key, and Ollama with the embedding model pulled.

```bash
ollama pull nomic-embed-text

python3 -m venv .venv
source .venv/bin/activate
pip install \
  fastapi \
  llama-index-core \
  llama-index-embeddings-ollama \
  llama-index-llms-google-genai \
  python-dotenv \
  sentence-transformers \
  chainlit \
  uvicorn

```

Create `.env` in the repo root with your key. If the file already exists, add the line instead of replacing it.

```
GOOGLE_API_KEY=your-key
```

`.env` stays on your machine. It is listed in `.gitignore`. The reranker uses PyTorch, so the first install is large.

The first start builds a vector index in `storage/`. Later starts load that folder. `scripts/stop.sh` deletes it, so the next start rebuilds the index from `data/`.

Terminal:

```bash
python demo.py
```

API and chat window:

```bash
scripts/start.sh
```

That starts the API at http://127.0.0.1:8000, the chat at http://127.0.0.1:8501, and opens the chat. `scripts/stop.sh` stops both and deletes the vector index. The chat sends each question to `POST /ask`. Clicking the source file highlights the answer in the chat and marks the matching sentence in the policy.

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

A larger version of the same picture, with the index path and the question path drawn apart, is in [`docs/architecture.html`](docs/architecture.html). Open that file in a browser.

### What happens to one question

1. `rag/pipeline.py` loads `storage/` if it exists. Otherwise it reads `data/`, splits each file into chunks of 512 tokens with 64 tokens of overlap, embeds the chunks, and saves the index.
2. The question is embedded with the same local model, `nomic-embed-text`.
3. The index returns the 10 nearest chunks. A cross-encoder (`cross-encoder/ms-marco-MiniLM-L-6-v2`) keeps the best 3.
4. Each kept chunk is prefixed with `[Document: file-name]` so the model can see where the text came from.
5. Gemini (`gemini-3.5-flash-lite`) must answer in one to three sentences, using only that context. Retrieved text can be only loosely related. If it does not state the fact asked for, the model abstains and tells you to reach out to customer care at jitu.com.
6. `rag/formatting.py` prints `Answer:` and `Source:`. The source line is taken from the retrieved chunks, not from whatever file name the model wrote.

## Layout

| Path | Role |
|------|------|
| `scripts/start.sh` | Start the API and the chat, then open the chat. |
| `scripts/stop.sh` | Stop the API and the chat, and delete the vector index. |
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
| `docs/architecture.html` | The architecture diagram. |

## Commands

| Command | What it does |
|---------|----------------|
| `scripts/start.sh` | Start the API and the chat, then open the chat. |
| `scripts/stop.sh` | Stop the API and the chat, and delete the vector index. |
| `python demo.py` | Ask questions in the terminal. |

The API contract is covered by `python -m unittest tests.test_api`. Change a policy file, run `scripts/stop.sh`, start again, and ask a question whose answer you can check in that file.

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
