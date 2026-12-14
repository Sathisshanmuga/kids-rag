import chromadb
import pytest

from main.ingest import rebuild_index
from main.rag import answer_question, retrieve


@pytest.mark.integration
def test_real_rag_answers_from_local_knowledge_base(tmp_path) -> None:
    knowledge_base = tmp_path / "knowledge-base"
    knowledge_base.mkdir()

    science = knowledge_base / "science.md"
    science.write_text(
        """## Zorblax Plant
The Zorblax plant stores moonlight in its purple leaves.

## The Moon
The Moon reflects sunlight.
""",
        encoding="utf-8",
    )

    client = chromadb.PersistentClient(path=str(tmp_path / "chroma-db"))
    collection = client.create_collection(
        name="kids_knowledge",
        metadata={"hnsw:space": "cosine"},
    )

    indexed_count = rebuild_index(knowledge_base, collection=collection)
    assert indexed_count == 2

    results = retrieve(
        "What does the Zorblax plant store, and where?",
        collection=collection,
        limit=1,
    )

    assert results[0]["source"] == "science.md"
    assert results[0]["heading"] == "Zorblax Plant"
    assert "stores moonlight in its purple leaves" in results[0]["text"]

    result = answer_question(
        "What does the Zorblax plant store, and where?",
        collection=collection,
    )

    assert "moonlight" in result["answer"].lower()
    assert "purple" in result["answer"].lower()
    assert result["sources"][0]["source"] == "science.md"
    assert result["sources"][0]["heading"] == "Zorblax Plant"