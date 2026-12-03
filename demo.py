"""Thin CLI entrypoint for the local RAG demo."""

from rag import build_query_engine, format_response
from rag.config import SHOW_CHUNKS


def main() -> None:
    query_engine, status = build_query_engine()
    print(status)

    while True:
        q = input("\nAsk (or 'exit'): ").strip()
        if q.lower() == "exit":
            break
        resp = query_engine.query(q)
        print("\n" + format_response(resp))
        if SHOW_CHUNKS:
            print("\nChunks:")
            for n in resp.source_nodes:
                print(
                    f"  {n.score:.3f}  {n.metadata.get('file_name')}  "
                    f"p.{n.metadata.get('page_label', '-')}"
                )
                print("    " + " ".join(n.node.get_content().split()) + "\n")


if __name__ == "__main__":
    main()
