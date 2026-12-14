from collections.abc import Callable
from typing import Any

from fastapi import FastAPI, HTTPException
from main.homework import check_answer, load_problems
from pydantic import BaseModel
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from pathlib import Path

from main.main import COLLECTION_NAME, create_chroma_client
from main.rag import answer_question

BASE_DIR = Path(__file__).resolve().parents[1]

class AskRequest(BaseModel):
    question: str

class CheckRequest(BaseModel):
    problem_id: int
    answer: str

def create_answerer(
        base_dir: Path = BASE_DIR,
        client_factory: Callable[[Path], Any] = create_chroma_client,
        answer_func: Callable[..., dict[str, Any]] = answer_question,
) -> Callable[[str], dict[str, Any]]:
    cached: dict[str, Any] = {}

    def get_collection():
        if "collection" not in cached:
            client = client_factory(base_dir / "chroma-db")
            cached["collection"] = client.get_collection(COLLECTION_NAME)
        return cached["collection"]

    def answerer(question: str) -> dict[str, Any]:
        return answer_func(question, collection=get_collection())

    return answerer

def create_app(answerer, homework_problems=None, checker=check_answer):

    app = FastAPI(title="Kids Offline RAG")
    app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

    @app.post("/api/ask")
    def ask(request: AskRequest) -> dict[str, Any]:
        return answerer(request.question)

    @app.get("/")
    def home():
        return FileResponse(BASE_DIR / "templates" / "index.html")

    @app.get("/api/homework")
    def homework():
        problems = (
            homework_problems
            if homework_problems is not None
            else latest_homework_problems()
        )
        return {"problems": problems}

    @app.post("/api/homework/check")
    def homework_check(request: CheckRequest):
        problems = (
            homework_problems
            if homework_problems is not None
            else latest_homework_problems()
        )
        for problem in problems:
            if problem["id"] == request.problem_id:
                return {"feedback": checker(problem["question"], request.answer)}
        raise HTTPException(status_code=404, detail="Problem not found")

    @app.get("/homework")
    def homework_page():
        return FileResponse(BASE_DIR / "templates" / "homework.html")

    return app


def latest_homework_problems() -> list[dict]:
    md_files = sorted((BASE_DIR / "homework" / "md").glob("*.md"))
    if not md_files:
        return []
    return load_problems(md_files[-1])

app = create_app(create_answerer())