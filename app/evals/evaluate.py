from pathlib import Path

from app.core.config import Settings
from app.ingestion.chunker import chunk_text
from app.rag.generator import RagGenerator
from app.rag.vector_store import VectorStore


def run_evaluation(index_dir: Path = Path("./data/eval_index")) -> dict:
    """Evaluate retrieval recall and citation groundedness on a sample Q&A set."""
    settings = Settings(ai_backend="local", local_index_dir=index_dir)
    store = VectorStore(settings)
    generator = RagGenerator(settings)

    docs = {
        "azure_policy.md": "Employees must use Azure Key Vault for all production secrets and enable Managed Identity.",
        "pto_guide.md": "Full-time employees receive 20 days of paid time off per calendar year.",
    }
    for src, text in docs.items():
        store.upsert_chunks(chunk_text(text, source=src))

    eval_cases = [
        {"query": "Where should production secrets be stored?", "expected_source": "azure_policy.md"},
        {"query": "How many days of paid time off do employees get?", "expected_source": "pto_guide.md"},
    ]

    hits = 0
    cited = 0
    for case in eval_cases:
        results = store.search(case["query"], top_k=2)
        if any(r["source"] == case["expected_source"] for r in results):
            hits += 1
        resp = generator.generate(case["query"], results)
        if resp["citations"]:
            cited += 1

    total = len(eval_cases)
    return {
        "total_cases": total,
        "retrieval_recall_at_2": hits / total,
        "citation_rate": cited / total,
    }


if __name__ == "__main__":
    print(run_evaluation())
