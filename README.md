# Policy Assistant

Ask a question about company policy and get a short answer drawn only from the documents in this repo. The source line names the file the passage came from, so you can check the claim against the original text.

The same pipeline serves a terminal loop and a local HTTP API. The chat window calls that API. Embeddings run on your machine through [Ollama](https://ollama.com). The written answer comes from Gemini.

## Demo

https://github.com/user-attachments/assets/3f3ed504-02a0-45f6-83e8-a148aee34264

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

A larger version of the same picture, with the index path and the question path drawn apart, is in [`docs/architecture.md`](docs/architecture.md). The same request as a swimlane, one chat question from the typed line to the cited answer, is in [`docs/request.md`](docs/request.md).

### What happens to one question

1. `rag/pipeline.py` loads `storage/` if it exists. Otherwise it reads `data/`, splits each file into chunks of 512 tokens with 64 tokens of overlap, embeds the chunks, and saves the index.
2. The question is embedded with the same local model, `nomic-embed-text`.
3. The index returns the 10 nearest chunks. A cross-encoder (`cross-encoder/ms-marco-MiniLM-L-6-v2`) keeps the best 3.
4. Each kept chunk is prefixed with `[Document: file-name]` so the model can see where the text came from.
5. Gemini (`gemini-3.5-flash-lite`) must answer in one to three sentences, using only that context. Retrieved text can be only loosely related. If it does not state the fact asked for, the model abstains and tells you to reach out to customer care at jitu.com.
6. `rag/formatting.py` prints `Answer:` and `Source:`. The source line is taken from the retrieved chunks, not from whatever file name the model wrote.

## Stored index

There is no database. The first start writes JSON under `storage/`. Later starts load those files. `scripts/stop.sh` deletes the folder.

| File | What it holds |
|------|----------------|
| `docstore.json` | The chunk text, file metadata, and links between neighboring chunks. |
| `index_store.json` | The index id and that this index is a vector index. |
| `default__vector_store.json` | One embedding per chunk, plus a copy of the metadata used for filtering. |
| `graph_store.json` | Empty. Nothing in this demo writes a graph. |
| `property_graph_store.json` | Empty. No property graph is built. |
| `image_store.json` | Empty. The policies are plain text. |

### Chunk record

`docstore.json` keeps three maps. `docstore/data` is the chunk itself. `docstore/metadata` points each chunk back at its source document. `docstore/ref_doc_info` lists the chunk ids that came from each file.

Each chunk in `docstore/data` is a LlamaIndex text node:

| Field | Meaning |
|-------|---------|
| `id_` | Chunk id. The vector store uses the same id. |
| `text` | The passage. At query time a label `[Document: file-name]` is prepended in memory. That label is not stored. |
| `metadata` | File facts from the reader. See the next table. |
| `start_char_idx`, `end_char_idx` | Where this passage sits in the original file. |
| `relationships` | `SOURCE` (the file), `PREVIOUS`, and `NEXT` (the adjacent chunks). Stored, and unused at query time. |
| `excluded_embed_metadata_keys` | Metadata left out of the embedding text. |
| `excluded_llm_metadata_keys` | Metadata left out of the prompt. The file name is added later by `DocumentLabelPostprocessor`. |

### Metadata on each chunk

`SimpleDirectoryReader` fills these keys from the file. Only `file_path` is included when the chunk is embedded. The rest are stored so a filter or a postprocessor can read them. This demo does not filter on them.

| Key | Example | In the embedding |
|-----|---------|------------------|
| `file_path` | `.../data/remote-work-policy.txt` | Yes |
| `file_name` | `remote-work-policy.txt` | No. Copied onto the prompt as `[Document: …]` after retrieval. |
| `file_type` | `text/plain` | No |
| `file_size` | byte size | No |
| `creation_date` | filesystem time | No |
| `last_modified_date` | filesystem time | No |
| `last_accessed_date` | filesystem time | No |

### Vector store maps

`default__vector_store.json` is three dictionaries, keyed by chunk id:

| Map | Contents |
|-----|----------|
| `embedding_dict` | The `nomic-embed-text` vector for that chunk. |
| `text_id_to_ref_doc_id` | Chunk id → source document id. |
| `metadata_dict` | The same file metadata, plus `document_id`, `doc_id`, `ref_doc_id`, `_node_type`, and `_node_content` (the chunk serialized again, without the vector). |

## HTTP API

The service exposes one application route, `POST /ask`. FastAPI also serves its own schema at `GET /docs`, `GET /redoc`, and `GET /openapi.json`. The chat calls `POST /ask`. The terminal does not. It calls the query engine in process.

### Request

`POST /ask` with `Content-Type: application/json`.

| Field | Type | Rule |
|-------|------|------|
| `question` | string | Required. Leading and trailing spaces are removed. A blank string is rejected. |

```json
{ "question": "How many days per week must a hybrid employee come into the office?" }
```

### Response `200`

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

### Errors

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

## Retrieval choices

The pipeline uses one splitter, cosine search, a cross-encoder rerank, and compact answer synthesis. It does not fuse several retrievers, and it does not mix keyword search with vectors.

### Chunking

In use: `SentenceSplitter` with `chunk_size=512` tokens and `chunk_overlap=64` tokens (`rag/config.py`). It prefers paragraph and sentence boundaries, then falls back to a punctuation split so a chunk does not end mid-sentence when it can avoid it. Overlap keeps the tail of one chunk at the start of the next.

Installed with `llama-index-core` and not wired up:

| Parser | What it would do |
|--------|------------------|
| `TokenTextSplitter` | Cut on a token count, ignoring sentence boundaries. |
| `SentenceWindowNodeParser` | Store one sentence, and expand to the surrounding window after retrieval. |
| `SemanticSplitterNodeParser` | Split where the embedding of the next sentence drifts. |
| `SemanticDoubleMergingSplitterNodeParser` | Merge sentences whose embeddings stay close. |
| `HierarchicalNodeParser` | Parent chunks with smaller child chunks. Retrieval can then pull the parent. |
| `MarkdownNodeParser`, `HTMLNodeParser`, `JSONNodeParser`, `CodeSplitter` | Split on the structure of that format. The corpus is plain text, so these do not apply. |

### Similarity search

In use: cosine similarity. LlamaIndex's default similarity is cosine (`SimilarityMode.DEFAULT`). The question and each chunk are embedded with `nomic-embed-text`. The in-memory store scores every chunk and keeps `SIMILARITY_TOP_K` (10). No metadata filter is applied.

The same store can rank another way if `mode` is set on the query. This demo leaves the mode at `default`.

| Mode | Supported by this store | What it does |
|------|-------------------------|--------------|
| `default` | Yes. This is what runs. | Cosine similarity. |
| `mmr` | Yes. Not used. | Maximum marginal relevance. Trades some relevance for chunks that are less alike. |
| `svm`, `linear_regression`, `logistic_regression` | Yes. Not used. | Fit a small classifier on the embeddings instead of ranking by cosine. |
| `sparse`, `hybrid`, `text_search`, `semantic_hybrid` | No. This JSON store raises an error for these. | Keyword or hybrid search. Those need a store that has a sparse index. |

The library can also score vectors by dot product or Euclidean distance. The query path does not pass a mode, so those stay unused. Switching off cosine means changing the query call, not a setting in `rag/config.py`.

### Rerank

In use: `SentenceTransformerRerank` with `cross-encoder/ms-marco-MiniLM-L-6-v2`. It rescores the 10 cosine hits as (question, chunk) pairs and keeps `RERANK_TOP_N` (3). The score it returns is a logit. `confidence` on the API is that logit turned into a percentage. The cosine score is dropped (`keep_retrieval_score` stays at its default, `False`).

After rerank, `DocumentLabelPostprocessor` prefixes `[Document: file-name]`. That step does not change order or scores.

Also installed, and not wired up:

| Postprocessor | What it would do |
|---------------|------------------|
| `LLMRerank`, `StructuredLLMRerank` | Ask the LLM to rescore the chunks. |
| `SimilarityPostprocessor` | Drop chunks under a cosine cutoff. |
| `LongContextReorder` | Move the most relevant chunks to the start and end of the prompt. |
| `PrevNextNodePostprocessor`, `AutoPrevNextNodePostprocessor` | Pull the stored previous and next chunks. |
| `MetadataReplacementPostProcessor` | Swap the chunk text for a metadata field, such as a sentence window. |
| `SentenceEmbeddingOptimizer` | Trim sentences inside a chunk that sit far from the question. |
| `KeywordNodePostprocessor` | Keep chunks that contain required words. |
| `FixedRecencyPostprocessor`, `EmbeddingRecencyPostprocessor`, `TimeWeightedPostprocessor` | Prefer newer documents. |
| `PIINodePostprocessor`, `NERPIINodePostprocessor` | Strip personal data before the prompt. |

### Fusion and answer synthesis

No fusion runs. `QueryFusionRetriever` is installed and unused. If it were wired, it could generate extra phrasings of the question, run more than one retriever, and merge the lists. Its merge modes are reciprocal rank, relative score, distance-based score, and a simple reorder by the original scores. There is no BM25 index and no hybrid keyword-plus-vector search.

Answer synthesis is LlamaIndex `compact`, the default. The three reranked chunks are packed into one Gemini call with `QA_PROMPT`. `REFINE_PROMPT` runs only when the context does not fit in that single call. Other synthesis modes in the library, unused here, are `refine`, `simple_summarize`, `tree_summarize`, `generation`, `accumulate`, `compact_accumulate`, `context_only`, and `no_text`.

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
| `docs/architecture.md` | The architecture diagram. |
| `docs/request.md` | One chat question, from the typed line to the cited answer. |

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
