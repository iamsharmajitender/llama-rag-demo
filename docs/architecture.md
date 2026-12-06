# How a policy question becomes a cited answer

Documents are embedded once with a local model and kept on disk. Each question reuses that index, keeps the three most relevant passages, and asks Gemini to answer only from those passages.

## Contents

- [What each box does](#what-each-box-does)
- [Build the index](#build-the-index)
- [Retrieve, then rerank](#retrieve-then-rerank)
- [Stay inside the docs](#stay-inside-the-docs)

![Policy documents are embedded with Ollama into a local vector index. A question from the CLI or the API is retrieved from that index, reranked, sent to Gemini, and returned as a short answer with a source file.](architecture.svg)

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
