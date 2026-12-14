import re
from pathlib import Path
from main.ingest import default_post_json

PROBLEM_HEADING = re.compile(r"^## Problem (\d+)\s*$", re.MULTILINE)

SOLVE_PROMPT = """Solve this homework problem carefully.
Check your calculation before answering.
If the problem allows more than one correct answer, list the possible correct answers.
Give the correct answer and a short explanation.

Problem:
{question}
"""

JUDGE_PROMPT = """You are a kind tutor for kids.
Here is a homework problem, the correct answer, and the child's answer.

If the child's answer matches the correct answer, or is another valid answer the problem allows, start with: CORRECT
Then praise them in one simple sentence.

If the child's answer is different from the correct answer, start with: NOT YET
Then give one small hint or first step in simple language, and ask them to try again.
When the answer is not correct, do not reveal the final answer.
Your hint must not contain the correct answer. Give a first step only, not the final result.
Do not praise a wrong answer as correct.

Problem:
{question}

Correct answer:
{correct_answer}

Child's answer:
{answer}
"""


def _ask_qwen(prompt: str, post_json, think: bool = True) -> str:
    response = post_json(
        "http://localhost:11434/api/chat",
        {
            "model": "qwen3:8b",
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            "think": think,
            "options": {
                "temperature": 0,
                "num_predict": 2000 if think else 500,
            },
        },
    )
    return response["message"]["content"].strip()


def check_answer(question: str, answer: str, post_json=default_post_json) -> str:
    correct_answer = _ask_qwen(
        SOLVE_PROMPT.format(question=question), post_json, think=False
    )
    return _ask_qwen(
        JUDGE_PROMPT.format(
            question=question, correct_answer=correct_answer, answer=answer
        ),
        post_json,
        think=False,
    )

def load_problems(md_path: Path) -> list[dict]:
    text = md_path.read_text(encoding="utf-8")
    parts = PROBLEM_HEADING.split(text)

    problems = []
    # parts = [preamble, id1, body1, id2, body2, ...]
    for index in range(1, len(parts), 2):
        problem_id = int(parts[index])
        question = parts[index + 1].strip()
        problems.append(
            {
                "id": problem_id,
                "title": f"Problem {problem_id}",
                "question": question,
            }
        )
    return problems