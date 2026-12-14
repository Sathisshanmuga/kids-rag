from collections.abc import Callable
from pathlib import Path
from typing import Any

import chromadb

from main.ingest import rebuild_index

BASE_DIR = Path(__file__).resolve().parents[1]
COLLECTION_NAME = "kids_knowledge"


def create_chroma_client(path: Path) -> Any:
    return chromadb.PersistentClient(path=str(path))


def main(
        base_dir: Path = BASE_DIR,
        client_factory: Callable[[Path], Any] = create_chroma_client,
        rebuild: Callable[..., int] = rebuild_index,
) -> int:
    client = client_factory(base_dir / "chroma-db")
    try:
        client.delete_collection(COLLECTION_NAME)
    except Exception:
        pass
    collection = client.create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )
    return rebuild(base_dir / "knowledge-base", collection=collection)


if __name__ == "__main__":
    indexed_count = main()
    print(f"Indexed {indexed_count} chunks.")