# Retrieval choices

The pipeline uses one splitter, cosine search, a cross-encoder rerank, and compact answer synthesis. It does not fuse several retrievers, and it does not mix keyword search with vectors.

## Contents

- [Chunking](#chunking)
- [Similarity search](#similarity-search)
- [Rerank](#rerank)
- [Fusion and answer synthesis](#fusion-and-answer-synthesis)

## Chunking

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

## Similarity search

In use: cosine similarity. LlamaIndex's default similarity is cosine (`SimilarityMode.DEFAULT`). The question and each chunk are embedded with `nomic-embed-text`. The in-memory store scores every chunk and keeps `SIMILARITY_TOP_K` (10). No metadata filter is applied.

The same store can rank another way if `mode` is set on the query. This demo leaves the mode at `default`.

| Mode | Supported by this store | What it does |
|------|-------------------------|--------------|
| `default` | Yes. This is what runs. | Cosine similarity. |
| `mmr` | Yes. Not used. | Maximum marginal relevance. Trades some relevance for chunks that are less alike. |
| `svm`, `linear_regression`, `logistic_regression` | Yes. Not used. | Fit a small classifier on the embeddings instead of ranking by cosine. |
| `sparse`, `hybrid`, `text_search`, `semantic_hybrid` | No. This JSON store raises an error for these. | Keyword or hybrid search. Those need a store that has a sparse index. |

The library can also score vectors by dot product or Euclidean distance. The query path does not pass a mode, so those stay unused. Switching off cosine means changing the query call, not a setting in `rag/config.py`.

## Rerank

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

## Fusion and answer synthesis

No fusion runs. `QueryFusionRetriever` is installed and unused. If it were wired, it could generate extra phrasings of the question, run more than one retriever, and merge the lists. Its merge modes are reciprocal rank, relative score, distance-based score, and a simple reorder by the original scores. There is no BM25 index and no hybrid keyword-plus-vector search.

Answer synthesis is LlamaIndex `compact`, the default. The three reranked chunks are packed into one Gemini call with `QA_PROMPT`. `REFINE_PROMPT` runs only when the context does not fit in that single call. Other synthesis modes in the library, unused here, are `refine`, `simple_summarize`, `tree_summarize`, `generation`, `accumulate`, `compact_accumulate`, `context_only`, and `no_text`.
