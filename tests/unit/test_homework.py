from pathlib import Path

from main.homework import check_answer, load_problems


def test_load_problems_splits_markdown_by_problem_heading(tmp_path) -> None:
    md_path = tmp_path / "2026-12-12.md"
    md_path.write_text(
        "## Problem 1\n"
        "Multiply 199 by 5.\n"
        "\n"
        "## Problem 2\n"
        "Pick one number from Bag A and one number from Bag B.\n"
        "Bag A: 121, 81, 64, 169\n"
        "Bag B: 2, 5, 3, 4\n",
        encoding="utf-8",
    )

    problems = load_problems(md_path)

    assert problems == [
        {"id": 1, "title": "Problem 1", "question": "Multiply 199 by 5."},
        {
            "id": 2,
            "title": "Problem 2",
            "question": (
                "Pick one number from Bag A and one number from Bag B.\n"
                "Bag A: 121, 81, 64, 169\n"
                "Bag B: 2, 5, 3, 4"
            ),
        },
    ]


def test_check_answer_solves_first_then_judges() -> None:
    calls = []
    responses = [
        {"message": {"content": "96"}},
        {"message": {"content": "CORRECT. Well done!"}},
    ]

    def fake_post_json(url, payload):
        calls.append(payload)
        return responses[len(calls) - 1]

    feedback = check_answer(
        "What is 12 times 8?", "96", post_json=fake_post_json
    )

    assert feedback == "CORRECT. Well done!"
    assert len(calls) == 2

    solve_message = calls[0]["messages"][0]["content"]
    assert "What is 12 times 8?" in solve_message
    assert "Child's answer" not in solve_message

    judge_message = calls[1]["messages"][0]["content"]
    assert "96" in judge_message
    assert "Child's answer" in judge_message
    assert "do not reveal the final answer" in judge_message
    assert calls[0]["think"] is False
    assert calls[1]["think"] is False
    assert "must not contain the correct answer" in judge_message