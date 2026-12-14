from fastapi.testclient import TestClient

from main.app import create_answerer, create_app


def test_ask_returns_answer_and_sources() -> None:
    def fake_answerer(question: str) -> dict:
        assert question == "How do plants make food?"
        return {
            "answer": "Plants use sunlight to make food.",
            "sources": [
                {
                    "source": "science.md",
                    "heading": "Photosynthesis",
                    "distance": 0.12,
                }
            ],
        }

    client = TestClient(create_app(answerer=fake_answerer))

    response = client.post(
        "/api/ask",
        json={"question": "How do plants make food?"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "answer": "Plants use sunlight to make food.",
        "sources": [
            {
                "source": "science.md",
                "heading": "Photosynthesis",
                "distance": 0.12,
            }
        ],
    }

def test_create_answerer_uses_existing_collection(tmp_path) -> None:
    calls = []
    fake_collection = object()

    class FakeClient:
        def get_collection(self, name: str):
            calls.append(("get_collection", name))
            return fake_collection

    def fake_client_factory(path):
        calls.append(("client_factory", path))
        return FakeClient()

    def fake_answer_func(question: str, collection) -> dict:
        calls.append(("answer", question, collection))
        return {"answer": "Plants use sunlight.", "sources": []}

    answerer = create_answerer(
        base_dir=tmp_path,
        client_factory=fake_client_factory,
        answer_func=fake_answer_func,
    )

    result = answerer("How do plants make food?")

    assert result == {"answer": "Plants use sunlight.", "sources": []}
    assert calls == [
        ("client_factory", tmp_path / "chroma-db"),
        ("get_collection", "kids_knowledge"),
        ("answer", "How do plants make food?", fake_collection),
    ]


def test_create_answerer_connects_lazily(tmp_path) -> None:
    calls = []

    def fake_client_factory(path):
        calls.append(path)
        raise AssertionError("Should not connect yet")

    create_answerer(
        base_dir=tmp_path,
        client_factory=fake_client_factory,
        answer_func=lambda question, collection: {},
    )

    assert calls == []


def test_home_page_returns_html() -> None:
    client = TestClient(create_app(lambda q: {"answer": "hi", "sources": []}))
    response = client.get("/")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert 'href="/homework"' in response.text
    assert "Ask" in response.text
    assert "Clear" in response.text

def test_static_css_is_served() -> None:
    client = TestClient(create_app(lambda q: {"answer": "hi", "sources": []}))
    response = client.get("/static/style.css")

    assert response.status_code == 200
    assert "font-family" in response.text

def test_static_js_is_served() -> None:
    client = TestClient(create_app(lambda q: {"answer": "hi", "sources": []}))
    response = client.get("/static/app.js")

    assert response.status_code == 200
    assert "async function ask" in response.text

def test_homework_endpoints_list_problems_and_check_answer() -> None:
    problems = [
        {"id": 1, "title": "Problem 1", "question": "What is 12 times 8?"}
    ]

    def fake_checker(question, answer):
        assert question == "What is 12 times 8?"
        assert answer == "96"
        return "CORRECT. Well done!"

    client = TestClient(
        create_app(
            lambda question: {"answer": "unused", "sources": []},
            homework_problems=problems,
            checker=fake_checker,
        )
    )

    response = client.get("/api/homework")
    assert response.status_code == 200
    assert response.json() == {"problems": problems}

    response = client.post(
        "/api/homework/check", json={"problem_id": 1, "answer": "96"}
    )
    assert response.status_code == 200
    assert response.json() == {"feedback": "CORRECT. Well done!"}

def test_homework_page_returns_html() -> None:
    client = TestClient(
        create_app(lambda question: {"answer": "unused", "sources": []})
    )

    response = client.get("/homework")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "Homework" in response.text
    assert "Check my answer" in response.text
    assert "<textarea" in response.text