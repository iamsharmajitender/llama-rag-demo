import os

from llama_index.core import (
    SimpleDirectoryReader,
    StorageContext,
    VectorStoreIndex,
    load_index_from_storage,
)
from llama_index.core.postprocessor import SentenceTransformerRerank

from rag.config import (
    DATA_DIR,
    RERANK_MODEL,
    RERANK_TOP_N,
    SIMILARITY_TOP_K,
    STORE,
    configure_settings,
)
from rag.postprocessors import DocumentLabelPostprocessor
from rag.prompts import QA_PROMPT, REFINE_PROMPT


def build_query_engine():
    """Load the on-disk index (or build it) and return a query engine plus a status line."""
    configure_settings()

    if os.path.exists(STORE):
        index = load_index_from_storage(StorageContext.from_defaults(persist_dir=STORE))
        status = "Loaded index from disk"
    else:
        docs = SimpleDirectoryReader(DATA_DIR).load_data()
        index = VectorStoreIndex.from_documents(docs, show_progress=True)
        index.storage_context.persist(persist_dir=STORE)
        status = f"Indexed {len(docs)} documents"

    engine = index.as_query_engine(
        similarity_top_k=SIMILARITY_TOP_K,
        text_qa_template=QA_PROMPT,
        refine_template=REFINE_PROMPT,
        node_postprocessors=[
            SentenceTransformerRerank(model=RERANK_MODEL, top_n=RERANK_TOP_N),
            DocumentLabelPostprocessor(),
        ],
    )
    return engine, status
