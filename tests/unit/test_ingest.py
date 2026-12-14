from main.ingest import (
    embed_documents,
    index_chunks,
    load_markdown_chunks,
    rebuild_index,
    split_markdown,
)

def test_split_markdown_keeps_heading_with_each_section() -> None:
    markdown = """# Science Notes

## Photosynthesis
Plants make food using sunlight.

## The Moon
The Moon reflects sunlight.
"""

    chunks = split_markdown(markdown)

    assert chunks == [
        ("Photosynthesis", "Plants make food using sunlight."),
        ("The Moon", "The Moon reflects sunlight."),
    ]


def test_load_markdown_chunks_reads_nested_files(tmp_path) -> None:
    science = tmp_path / "science.md"
    science.write_text(
        "## Photosynthesis\nPlants make food using sunlight.\n",
        encoding="utf-8",
    )

    history_dir = tmp_path / "history"
    history_dir.mkdir()
    history = history_dir / "moon.md"
    history.write_text(
        "## Apollo 11\nApollo 11 landed on the Moon in 1969.\n",
        encoding="utf-8",
    )

    chunks = load_markdown_chunks(tmp_path)

    assert chunks == [
        (
            "history/moon.md",
            "Apollo 11",
            "Apollo 11 landed on the Moon in 1969.",
        ),
        (
            "science.md",
            "Photosynthesis",
            "Plants make food using sunlight.",
        ),
    ]

def test_embed_documents_sends_search_document_prefix() -> None:
    captured = {}

    def fake_post_json(url: str, payload: dict) -> dict:
        captured["url"] = url
        captured["payload"] = payload
        return {"embeddings": [[0.1, 0.2], [0.3, 0.4]]}

    embeddings = embed_documents(
        ["Plants make food.", "The Moon reflects sunlight."],
        post_json=fake_post_json,
    )

    assert embeddings == [[0.1, 0.2], [0.3, 0.4]]
    assert captured == {
        "url": "http://localhost:11434/api/embed",
        "payload": {
            "model": "nomic-embed-text",
            "input": [
                "search_document: Plants make food.",
                "search_document: The Moon reflects sunlight.",
            ],
        },
    }

def test_index_chunks_adds_documents_embeddings_and_metadata() -> None:
    captured = {}

    class FakeCollection:
        def add(self, **kwargs) -> None:
            captured.update(kwargs)

    def fake_embedder(texts: list[str]) -> list[list[float]]:
        assert texts == [
            "Plants make food using sunlight.",
            "The Moon reflects sunlight.",
        ]
        return [[0.1, 0.2], [0.3, 0.4]]

    chunks = [
        ("science.md", "Photosynthesis", "Plants make food using sunlight."),
        ("science.md", "The Moon", "The Moon reflects sunlight."),
    ]

    indexed_count = index_chunks(
        chunks,
        collection=FakeCollection(),
        embedder=fake_embedder,
    )

    assert indexed_count == 2
    assert captured == {
        "ids": [
            "science.md:Photosynthesis:0",
            "science.md:The Moon:1",
        ],
        "documents": [
            "Plants make food using sunlight.",
            "The Moon reflects sunlight.",
        ],
        "embeddings": [[0.1, 0.2], [0.3, 0.4]],
        "metadatas": [
            {"source": "science.md", "heading": "Photosynthesis"},
            {"source": "science.md", "heading": "The Moon"},
        ],
    }

def test_rebuild_index_loads_and_indexes_markdown_files(tmp_path) -> None:
    science = tmp_path / "science.md"
    science.write_text(
        """## Photosynthesis
Plants make food using sunlight.

## The Moon
The Moon reflects sunlight.
""",
        encoding="utf-8",
    )

    captured = {}

    class FakeCollection:
        def add(self, **kwargs) -> None:
            captured.update(kwargs)

    def fake_embedder(texts: list[str]) -> list[list[float]]:
        return [[0.1, 0.2] for _ in texts]

    indexed_count = rebuild_index(
        tmp_path,
        collection=FakeCollection(),
        embedder=fake_embedder,
    )

    assert indexed_count == 2
    assert captured["documents"] == [
        "Plants make food using sunlight.",
        "The Moon reflects sunlight.",
    ]
    assert captured["metadatas"] == [
        {"source": "science.md", "heading": "Photosynthesis"},
        {"source": "science.md", "heading": "The Moon"},
    ]