from main.rag import (
    answer_question,
    build_prompt,
    embed_query,
    generate_answer,
    retrieve,
)

def test_embed_query_sends_search_query_prefix() -> None:
    captured = {}

    def fake_post_json(url: str, payload: dict) -> dict:
        captured["url"] = url
        captured["payload"] = payload
        return {"embeddings": [[0.1, 0.2, 0.3]]}

    embedding = embed_query(
        "How do plants make food?",
        post_json=fake_post_json,
    )

    assert embedding == [0.1, 0.2, 0.3]
    assert captured == {
        "url": "http://localhost:11434/api/embed",
        "payload": {
            "model": "nomic-embed-text",
            "input": "search_query: How do plants make food?",
        },
    }


def test_retrieve_returns_relevant_chunks_with_sources() -> None:
    captured = {}

    class FakeCollection:
        def query(self, **kwargs) -> dict:
            captured.update(kwargs)
            return {
                "documents": [[
                    "Photosynthesis is how green plants make food.",
                    "Plants release oxygen during photosynthesis.",
                ]],
                "metadatas": [[
                    {"source": "science.md", "heading": "Photosynthesis"},
                    {"source": "science.md", "heading": "Photosynthesis"},
                ]],
                "distances": [[0.12, 0.25]],
            }

    def fake_embedder(question: str) -> list[float]:
        assert question == "How do plants make food?"
        return [0.1, 0.2, 0.3]

    results = retrieve(
        "How do plants make food?",
        collection=FakeCollection(),
        embedder=fake_embedder,
        limit=2,
    )

    assert captured == {
        "query_embeddings": [[0.1, 0.2, 0.3]],
        "n_results": 2,
        "include": ["documents", "metadatas", "distances"],
    }
    assert results == [
        {
            "source": "science.md",
            "heading": "Photosynthesis",
            "text": "Photosynthesis is how green plants make food.",
            "distance": 0.12,
        },
        {
            "source": "science.md",
            "heading": "Photosynthesis",
            "text": "Plants release oxygen during photosynthesis.",
            "distance": 0.25,
        },
    ]

def test_build_prompt_uses_only_retrieved_notes() -> None:
    chunks = [
        {
            "source": "science.md",
            "heading": "Photosynthesis",
            "text": "Plants make food using sunlight, water, and carbon dioxide.",
            "distance": 0.12,
        }
    ]

    prompt = build_prompt("How do plants make food?", chunks)

    assert "First, try to answer using the notes below." in prompt
    assert "you MUST solve it step by step" in prompt
    assert "Do not say \"I don't know\"" in prompt
    assert "solve it step by step" in prompt
    assert "Not from your notes" in prompt
    assert "worked this out" in prompt
    assert "[science.md > Photosynthesis]" in prompt
    assert (
            "Plants make food using sunlight, water, and carbon dioxide."
            in prompt
    )
    assert "Question: How do plants make food?" in prompt


def test_generate_answer_calls_ollama_chat_without_thinking() -> None:
    captured = {}
    chunks = [
        {
            "source": "science.md",
            "heading": "Photosynthesis",
            "text": "Plants make food using sunlight.",
            "distance": 0.12,
        }
    ]

    def fake_post_json(url: str, payload: dict) -> dict:
        captured["url"] = url
        captured["payload"] = payload
        return {
            "message": {
                "content": "Plants use sunlight to make food. [science.md > Photosynthesis]"
            }
        }

    answer = generate_answer(
        "How do plants make food?",
        chunks,
        post_json=fake_post_json,
    )

    assert answer == (
        "Plants use sunlight to make food. "
        "[science.md > Photosynthesis]"
    )
    assert captured["url"] == "http://localhost:11434/api/chat"
    assert captured["payload"]["model"] == "qwen3:8b"
    assert captured["payload"]["stream"] is False
    assert captured["payload"]["think"] is False
    assert captured["payload"]["options"] == {
        "temperature": 0.2,
        "num_ctx": 8192,
    }

    messages = captured["payload"]["messages"]
    assert messages[0]["role"] == "user"
    assert "First, try to answer using the notes below." in messages[0]["content"]
    assert "How do plants make food?" in messages[0]["content"]


def test_answer_question_retrieves_then_generates() -> None:
    fake_collection = object()
    chunks = [
        {
            "source": "science.md",
            "heading": "Photosynthesis",
            "text": "Plants make food using sunlight.",
            "distance": 0.12,
        }
    ]

    def fake_retriever(question: str, collection) -> list[dict]:
        assert question == "How do plants make food?"
        assert collection is fake_collection
        return chunks

    def fake_generator(question: str, retrieved_chunks: list[dict]) -> str:
        assert question == "How do plants make food?"
        assert retrieved_chunks == chunks
        return "Plants use sunlight to make food."

    result = answer_question(
        "How do plants make food?",
        collection=fake_collection,
        retriever=fake_retriever,
        generator=fake_generator,
    )

    assert result == {
        "answer": "Plants use sunlight to make food.",
        "sources": [
            {
                "source": "science.md",
                "heading": "Photosynthesis",
                "distance": 0.12,
            }
        ],
    }