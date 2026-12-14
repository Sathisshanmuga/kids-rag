import re
import json
import urllib.request
from pathlib import Path
from typing import Any
from collections.abc import Callable

OLLAMA_EMBED_URL = "http://localhost:11434/api/embed"
EMBEDDING_MODEL = "nomic-embed-text"


def split_markdown(markdown: str) -> list[tuple[str, str]]:
    sections = re.split(r"(?m)^(?=#{1,6}\s+)", markdown)
    chunks: list[tuple[str, str]] = []

    for section in sections:
        section = section.strip()
        if not section:
            continue

        lines = section.splitlines()
        if not lines[0].startswith("#"):
            continue

        heading = lines[0].lstrip("#").strip()
        body = "\n".join(lines[1:]).strip()

        if body:
            chunks.append((heading, body))

    return chunks


def load_markdown_chunks(
        knowledge_base_dir: Path,
) -> list[tuple[str, str, str]]:
    chunks: list[tuple[str, str, str]] = []

    for file_path in sorted(knowledge_base_dir.rglob("*.md")):
        source = file_path.relative_to(knowledge_base_dir).as_posix()
        markdown = file_path.read_text(encoding="utf-8")

        for heading, text in split_markdown(markdown):
            chunks.append((source, heading, text))

    return chunks



def default_post_json(url: str, payload: dict) -> dict:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    with urllib.request.urlopen(request) as response:
        return json.loads(response.read().decode("utf-8"))


def embed_documents(
        texts: list[str],
        post_json: Callable[[str, dict], dict] = default_post_json,
) -> list[list[float]]:
    payload = {
        "model": EMBEDDING_MODEL,
        "input": [f"search_document: {text}" for text in texts],
    }
    result = post_json(OLLAMA_EMBED_URL, payload)
    return result["embeddings"]


def index_chunks(
        chunks: list[tuple[str, str, str]],
        collection: Any,
        embedder: Callable[[list[str]], list[list[float]]] = embed_documents,
) -> int:
    documents = [text for _, _, text in chunks]
    embeddings = embedder(documents)

    collection.add(
        ids=[
            f"{source}:{heading}:{index}"
            for index, (source, heading, _) in enumerate(chunks)
        ],
        documents=documents,
        embeddings=embeddings,
        metadatas=[
            {"source": source, "heading": heading}
            for source, heading, _ in chunks
        ],
    )

    return len(chunks)


def rebuild_index(
        knowledge_base_dir: Path,
        collection: Any,
        embedder: Callable[[list[str]], list[list[float]]] = embed_documents,
) -> int:
    chunks = load_markdown_chunks(knowledge_base_dir)
    return index_chunks(chunks, collection=collection, embedder=embedder)