from pathlib import Path

import pytest

from main.homework import load_problems, check_answer

pytestmark = pytest.mark.integration

MD_PATH = (
        Path(__file__).parents[2] / "homework" / "md" / "2026-12-12.md"
)

pytestmark = pytest.mark.skipif(
    not MD_PATH.exists(),
    reason="local homework Markdown not present",
)

def test_load_problems_reads_real_homework_file() -> None:
    md_path = (
            Path(__file__).parents[2] / "homework" / "md" / "2026-12-12.md"
    )

    problems = load_problems(md_path)

    assert len(problems) == 17
    assert [p["id"] for p in problems] == list(range(1, 18))
    assert "[square]" in problems[5]["question"]
    assert "999" in problems[6]["question"]
    assert "32" in problems[7]["question"]

def test_real_check_answer_accepts_correct_and_hints_on_wrong() -> None:
    md_path = (
            Path(__file__).parents[2] / "homework" / "md" / "2026-12-12.md"
    )
    problem = load_problems(md_path)[0]  # Problem 1

    correct_feedback = check_answer(problem["question"], "45")
    assert correct_feedback.startswith("CORRECT")

    wrong_feedback = check_answer(problem["question"], "40")
    assert wrong_feedback.startswith("NOT YET")
    assert "45" not in wrong_feedback


def test_real_check_answer_on_harder_problem() -> None:
    md_path = (
            Path(__file__).parents[2] / "homework" / "md" / "2026-12-12.md"
    )
    problem = load_problems(md_path)[10]  # Problem 11

    correct_feedback = check_answer(
        problem["question"], "25 rabbits and 55 chickens"
    )
    assert correct_feedback.startswith("CORRECT")

    wrong_feedback = check_answer(
        problem["question"], "40 rabbits and 40 chickens"
    )
    assert wrong_feedback.startswith("NOT YET")