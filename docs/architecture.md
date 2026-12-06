# How a policy question becomes a cited answer

Documents are embedded once with a local model and kept on disk. Each question reuses that index, keeps the three most relevant passages, and asks Gemini to answer only from those passages.

## Contents

- [What each box does](#what-each-box-does)
- [Build the index](#build-the-index)
- [Retrieve, then rerank](#retrieve-then-rerank)
- [Stay inside the docs](#stay-inside-the-docs)

![Policy documents are embedded with Ollama into a local vector index. A question from the CLI or the API is retrieved from that index, reranked, sent to Gemini, and returned as a short answer with a source file.](architecture/architecture.svg)

## What each box does

The top band runs once and builds the index. The bottom band runs on every question and reads that index.

### Index once

**Policy documents** (`data/*.txt`) are the only knowledge the assistant has. Five plain-text Acme policies: code of conduct, expenses, leave, information security, and remote work.

**Ollama embeddings** (`nomic-embed-text`) turn each chunk into a vector on your machine. This step stays local. The same model later embeds the question, so the question and the chunks sit in one space and can be compared.

**Vector index** (`storage/`) keeps the chunk text, the file each chunk came from, and one vector per chunk. The next start loads this folder. `scripts/stop.sh` deletes it, and the following start builds it again.

Between those boxes, documents are split into chunks of 512 tokens with 64 tokens of overlap. The chunks become vectors, and the vectors are written into the index.

### Each question

**You** is the terminal (`python demo.py`) or `POST /ask`. The chat window is the API path: it posts the question and does not open the index itself.

**Query engine** embeds the question, asks the index for the 10 nearest chunks, then a local cross-encoder (`cross-encoder/ms-marco-MiniLM-L-6-v2`) keeps the best 3. Each of those three is prefixed with `[Document: file-name]` so the file name travels with the passage.

**Gemini** (`gemini-3.5-flash-lite`) writes the reply. It receives those three passages and must answer in one to three sentences from that text. If the passages do not state the fact, it abstains and points to customercare@jitu.com.

**Cited answer** is the `Answer` line plus `Source`. The source is taken from the chunks that were retrieved.

### Arrows on a question

| Arrow | What moves |
|-------|------------|
| Question | Your text, from the terminal or `POST /ask` into the query engine. |
| Embed | The question, up to the same local model that embedded the policies. The line is dashed because it reuses the index-time model. |
| Retrieve | The 10 nearest chunks, from `storage/` down into the query engine. |
| Context | The 3 reranked passages, each labeled with its file, sent to Gemini. |
| Answer | Gemini's reply, turned into `Answer` and `Source`. |

<a id="build-the-index"></a>

## Once — Build the index

- Read the five policy files in `data/`.
- Split them into 512-token chunks with 64 tokens of overlap.
- Embed locally and save the index under `storage/`.

<a id="retrieve-then-rerank"></a>

## Every question — Retrieve, then rerank

- Embed the question with the same local model.
- Take the 10 nearest chunks, then keep the best 3.
- Prefix each chunk with its file name.

<a id="stay-inside-the-docs"></a>

## Answer — Stay inside the docs

- Gemini may use only the retrieved text.
- The reply is one to three sentences.
- The source line is the file names actually retrieved.

llama-rag-demo · LlamaIndex · Ollama · Gemini
