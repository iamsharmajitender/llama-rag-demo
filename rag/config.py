import os

from dotenv import load_dotenv
from llama_index.core import Settings
from llama_index.core.node_parser import SentenceSplitter
from llama_index.embeddings.ollama import OllamaEmbedding
from llama_index.llms.google_genai import GoogleGenAI

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STORE = os.path.join(ROOT, "storage")
DATA_DIR = os.path.join(ROOT, "data")
SHOW_CHUNKS = False

RERANK_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"
SIMILARITY_TOP_K = 10
RERANK_TOP_N = 3


def configure_settings() -> None:
    """Load .env and configure global LlamaIndex settings."""
    load_dotenv(os.path.join(ROOT, ".env"))

    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise SystemExit("GOOGLE_API_KEY missing. Add it to .env and retry.")

    Settings.llm = GoogleGenAI(model="gemini-3.5-flash-lite", api_key=api_key)
    Settings.embed_model = OllamaEmbedding(model_name="nomic-embed-text")
    Settings.node_parser = SentenceSplitter(chunk_size=512, chunk_overlap=64)
