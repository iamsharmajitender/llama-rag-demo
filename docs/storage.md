# Stored index

There is no database. The first start writes JSON under `storage/`. Later starts load those files. `scripts/stop.sh` deletes the folder.

## Contents

- [Chunk record](#chunk-record)
- [Metadata on each chunk](#metadata-on-each-chunk)
- [Vector store maps](#vector-store-maps)

| File | What it holds |
|------|----------------|
| `docstore.json` | The chunk text, file metadata, and links between neighboring chunks. |
| `index_store.json` | The index id and that this index is a vector index. |
| `default__vector_store.json` | One embedding per chunk, plus a copy of the metadata used for filtering. |
| `graph_store.json` | Empty. Nothing in this demo writes a graph. |
| `property_graph_store.json` | Empty. No property graph is built. |
| `image_store.json` | Empty. The policies are plain text. |

## Chunk record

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

## Metadata on each chunk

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

## Vector store maps

`default__vector_store.json` is three dictionaries, keyed by chunk id:

| Map | Contents |
|-----|----------|
| `embedding_dict` | The `nomic-embed-text` vector for that chunk. |
| `text_id_to_ref_doc_id` | Chunk id → source document id. |
| `metadata_dict` | The same file metadata, plus `document_id`, `doc_id`, `ref_doc_id`, `_node_type`, and `_node_content` (the chunk serialized again, without the vector). |
