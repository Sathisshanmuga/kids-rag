from collections.abc import Callable
from typing import Any

from main.ingest import EMBEDDING_MODEL, OLLAMA_EMBED_URL, default_post_json

OLLAMA_CHAT_URL = "http://localhost:11434/api/chat"
CHAT_MODEL = "qwen3:8b"

def embed_query(
        question: str,
        post_json: Callable[[str, dict], dict] = default_post_json,
) -> list[float]:
    payload = {
        "model": EMBEDDING_MODEL,
        "input": f"search_query: {question}",
    }
    result = post_json(OLLAMA_EMBED_URL, payload)
    return result["embeddings"][0]

def retrieve(
        question: str,
        collection: Any,
        embedder: Callable[[str], list[float]] = embed_query,
        limit: int = 3,
) -> list[dict[str, Any]]:
    result = collection.query(
        query_embeddings=[embedder(question)],
        n_results=limit,
        include=["documents", "metadatas", "distances"],
    )

    documents = result["documents"][0]
    metadatas = result["metadatas"][0]
    distances = result["distances"][0]

    return [
        {
            "source": metadata["source"],
            "heading": metadata["heading"],
            "text": document,
            "distance": distance,
        }
        for document, metadata, distance in zip(
            documents,
            metadatas,
            distances,
            strict=True,
        )
    ]

def build_prompt(question: str, chunks: list[dict[str, Any]]) -> str:
    notes = "\n\n".join(
        f"[{chunk['source']} > {chunk['heading']}]\n{chunk['text']}"
        for chunk in chunks
    )

    return f"""You are a helpful tutor for kids.
First, try to answer using the notes below.
Use simple language.
Mention the source file and heading you used.

If the notes do not contain the answer, you MUST solve it step by step using your own knowledge, in simple language.
Do not say "I don't know" — always try to solve it first.
Start a solved answer with: Not from your notes — I worked this out, please check it:

Notes:
{notes}

Question: {question}
Answer:"""


def generate_answer(
        question: str,
        chunks: list[dict[str, Any]],
        post_json: Callable[[str, dict], dict] = default_post_json,
) -> str:
    payload = {
        "model": CHAT_MODEL,
        "messages": [
            {
                "role": "user",
                "content": build_prompt(question, chunks),
            }
        ],
        "stream": False,
        "think": False,
        "options": {
            "temperature": 0.2,
            "num_ctx": 8192,
        },
    }

    result = post_json(OLLAMA_CHAT_URL, payload)
    return result["message"]["content"].strip()

def answer_question(
        question: str,
        collection: Any,
        retriever: Callable[..., list[dict[str, Any]]] = retrieve,
        generator: Callable[[str, list[dict[str, Any]]], str] = generate_answer,
) -> dict[str, Any]:
    chunks = retriever(question, collection=collection)
    answer = generator(question, chunks)

    return {
        "answer": answer,
        "sources": [
            {
                "source": chunk["source"],
                "heading": chunk["heading"],
                "distance": chunk["distance"],
            }
            for chunk in chunks
        ],
    }