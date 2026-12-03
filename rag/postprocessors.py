from llama_index.core.postprocessor.types import BaseNodePostprocessor
from llama_index.core.schema import MetadataMode, NodeWithScore, QueryBundle


class DocumentLabelPostprocessor(BaseNodePostprocessor):
    """Prefix each chunk with its file name so the LLM always sees the source."""

    def _postprocess_nodes(
        self,
        nodes: list[NodeWithScore],
        query_bundle: QueryBundle | None = None,
    ) -> list[NodeWithScore]:
        for nws in nodes:
            name = nws.node.metadata.get("file_name", "unknown")
            body = nws.node.get_content(metadata_mode=MetadataMode.NONE).strip()
            if not body.startswith("[Document:"):
                nws.node.set_content(f"[Document: {name}]\n{body}")
        return nodes
