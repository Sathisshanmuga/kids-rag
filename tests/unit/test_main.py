from main.main import main


def test_main_recreates_collection_and_rebuilds_index(tmp_path) -> None:
    calls = []
    fake_collection = object()

    class FakeClient:
        def delete_collection(self, name: str) -> None:
            calls.append(("delete_collection", name))

        def create_collection(self, name: str, metadata: dict):
            calls.append(("create_collection", name, metadata))
            return fake_collection

    def fake_client_factory(path):
        calls.append(("client_factory", path))
        return FakeClient()

    def fake_rebuild(knowledge_base_dir, collection) -> int:
        calls.append(("rebuild", knowledge_base_dir, collection))
        return 3

    indexed_count = main(
        base_dir=tmp_path,
        client_factory=fake_client_factory,
        rebuild=fake_rebuild,
    )

    assert indexed_count == 3
    assert calls == [
        ("client_factory", tmp_path / "chroma-db"),
        ("delete_collection", "kids_knowledge"),
        (
            "create_collection",
            "kids_knowledge",
            {"hnsw:space": "cosine"},
        ),
        ("rebuild", tmp_path / "knowledge-base", fake_collection),
    ]

def test_main_creates_collection_when_none_exists(tmp_path) -> None:
    fake_collection = object()

    class FakeClient:
        def delete_collection(self, name: str) -> None:
            raise ValueError("Collection does not exist")

        def create_collection(self, name: str, metadata: dict):
            return fake_collection

    def fake_client_factory(path):
        return FakeClient()

    def fake_rebuild(knowledge_base_dir, collection) -> int:
        assert collection is fake_collection
        return 2

    indexed_count = main(
        base_dir=tmp_path,
        client_factory=fake_client_factory,
        rebuild=fake_rebuild,
    )

    assert indexed_count == 2