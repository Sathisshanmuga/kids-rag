import base64
import pymupdf
import tempfile

from pathlib import Path
from main.ingest import default_post_json



TRANSCRIBE_PROMPT = """Transcribe all homework problems in this image as Markdown.

Use exactly this format for every problem:

## Problem 1
<question text>

## Problem 2
<instruction, for example: pick one number from Bag A and one number from Bag B>
Bag A: <all numbers in Bag A, copied from the diagram>
Bag B: <all numbers in Bag B, copied from the diagram>
<question text>

Rules:
- Diagrams are part of the problem. Copy every number and label from a diagram into the text of every problem that uses that diagram. Never omit diagram numbers.
- Repeat any shared context inside every problem that uses it. For example, if Problems 2, 3, and 4 all use Bag A and Bag B, then the Bag A and Bag B lines must appear in Problem 2 AND in Problem 3 AND in Problem 4 — not only in the first one. Never put shared context after the last problem, and never as a separate section.
- Keep the original problem numbers exactly as printed.
- Every problem heading must be exactly "## Problem" followed by its number. No other headings — do not write "## Solve" or section titles.
- Instruction lines are not problems — attach them as context to the problems that follow.
- Describe diagrams in words.
- Ignore blank writing lines for answers. Never output lines of underscores.
- Output only the Markdown. Do not wrap it in a code fence.
- Name each shape in words inside square brackets, for example [triangle], [circle], [square], [diamond], [star]. Use the same name every time the same shape appears. Never use the same symbol for different shapes.
- If a problem contains a diagram, equation, pattern, or digit boxes, copy every number, symbol, and the layout. Never output only the question text.
- Write [box] for each empty digit box, keeping the arrangement, for example: [box][box] x [box] = 144.
- Do not solve the problems.

Example: if a problem shows shape equations, write each shape by name, like this:
## Problem 99
Solve.
[circle] x 4 = 36
[triangle] + [circle] = 20
[circle] = _______
[triangle] = _______
[circle] + [triangle] = _______
Use [box] only for an empty digit box, never for a shape.
"""



def render_pages(pdf_path: Path, out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    pages: list[Path] = []

    with pymupdf.open(pdf_path) as doc:
        for number, page in enumerate(doc, start=1):
            pixmap = page.get_pixmap(matrix=pymupdf.Matrix(150 / 72, 150 / 72))
            page_path = out_dir / f"page-{number:02d}.png"
            pixmap.save(page_path)
            pages.append(page_path)

    return pages


def transcribe_page(image_path: Path, post_json=default_post_json) -> str:
    image_base64 = base64.b64encode(Path(image_path).read_bytes()).decode("utf-8")

    response = post_json(
        "http://localhost:11434/api/chat",
        {
            "model": "qwen2.5vl:7b",
            "stream": False,
            "options": {"temperature": 0, "num_predict": 1500},
            "messages": [
                {
                    "role": "user",
                    "content": TRANSCRIBE_PROMPT,
                    "images": [image_base64],
                }
            ],
        },
    )

    return _clean_markdown(response["message"]["content"])


def convert_homework(
        pdf_path: Path,
        md_path: Path,
        transcriber=transcribe_page,
        expander=None,
) -> Path:
    if expander is None:
        expander = expand_shared_context

    with tempfile.TemporaryDirectory() as temp_dir:
        pages = render_pages(pdf_path, Path(temp_dir))

        transcribed = []
        for page in pages:
            print(f"Transcribing {page.name}...", flush=True)
            transcribed.append(transcriber(page))

        sections = []
        for number, markdown in enumerate(transcribed, start=1):
            print(f"Expanding page-{number:02d}...", flush=True)
            sections.append(expander(markdown))

    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text("\n\n".join(sections) + "\n", encoding="utf-8")
    return md_path

def _clean_markdown(markdown: str) -> str:
    markdown = markdown.strip()
    if markdown.startswith("```"):
        markdown = markdown.split("\n", 1)[1] if "\n" in markdown else ""
    if markdown.rstrip().endswith("```"):
        markdown = markdown.rstrip()[: -len("```")]

    lines = [
        line
        for line in markdown.splitlines()
        if not (len(line.strip()) >= 3 and set(line.strip()) == {"_"})
    ]
    return "\n".join(lines).strip()


EXPAND_PROMPT = """Rewrite the homework Markdown below so every problem is self-contained.

Example input:
## Problem 2
Bag A: 10, 20
Bag B: 3, 4
Pick two numbers that give a product between 30 and 50.

## Problem 3
Pick two numbers that give a product between 51 and 80.

Example output:
## Problem 2
Bag A: 10, 20
Bag B: 3, 4
Pick two numbers that give a product between 30 and 50.

## Problem 3
Bag A: 10, 20
Bag B: 3, 4
Pick two numbers that give a product between 51 and 80.

Notice: the Bag A and Bag B lines were repeated in Problem 3, even though they were already in Problem 2. Always repeat shared context like that, in every problem that uses it.

Rules:
- Keep every problem heading exactly as "## Problem" followed by its number.
- Do not change any numbers, questions, or problem order.
- Do not solve the problems.
- Output only the Markdown. Do not wrap it in a code fence.
- Ignore blank writing lines for answers. Never output lines of underscores.

Homework Markdown:
{markdown}"""


def expand_shared_context(markdown: str, post_json=default_post_json) -> str:
    response = post_json(
        "http://localhost:11434/api/chat",
        {
            "model": "qwen3:8b",
            "stream": False,
            "think": False,
            "options": {"temperature": 0, "num_predict": 1500},
            "messages": [
                {
                    "role": "user",
                    "content": EXPAND_PROMPT.format(markdown=markdown),
                }
            ],
        },
    )

    return _clean_markdown(response["message"]["content"])