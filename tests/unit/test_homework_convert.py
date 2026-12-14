from pathlib import Path
from main.homework_convert import (
    convert_homework,
    expand_shared_context,
    render_pages,
    transcribe_page,
)
import base64


def test_render_pages_creates_one_png_per_pdf_page(tmp_path) -> None:
    pdf = Path(__file__).parents[2] / "homework" / "pdf" / "3_MNLEEN_A_C7.pdf"

    pages = render_pages(pdf, tmp_path)

    assert len(pages) == 8
    assert pages[0].name == "page-01.png"
    assert pages[-1].name == "page-08.png"
    assert all(page.exists() and page.stat().st_size > 0 for page in pages)


def test_transcribe_page_sends_image_to_vision_model(tmp_path) -> None:
    image = tmp_path / "page-01.png"
    image.write_bytes(b"fake-png")
    captured = {}

    def fake_post_json(url, payload):
        captured["url"] = url
        captured["payload"] = payload
        return {"message": {"content": "## Problem 1\nWhat is 12 times 8?"}}

    markdown = transcribe_page(image, post_json=fake_post_json)

    assert markdown == "## Problem 1\nWhat is 12 times 8?"
    assert captured["url"] == "http://localhost:11434/api/chat"
    assert captured["payload"]["model"] == "qwen2.5vl:7b"
    assert captured["payload"]["stream"] is False
    assert captured["payload"]["options"] == {"temperature": 0, "num_predict": 1500}

    message = captured["payload"]["messages"][0]
    assert message["images"] == [base64.b64encode(b"fake-png").decode("utf-8")]
    assert "Keep the original problem numbers" in message["content"]
    assert "Repeat any shared context" in message["content"]
    assert "blank" in message["content"]
    assert "[triangle]" in message["content"]
    assert "[circle] x 4 = 36" in message["content"]
    assert "Never output only the question" in message["content"]


def test_convert_homework_writes_markdown_for_all_pages(tmp_path, capsys) -> None:
    pdf = Path(__file__).parents[2] / "homework" / "pdf" / "3_MNLEEN_A_C7.pdf"
    md_path = tmp_path / "homework.md"

    def fake_transcriber(image_path: Path) -> str:
        return f"## From {image_path.name}"

    def fake_expander(markdown: str) -> str:
        return markdown + "\nExpanded."

    result = convert_homework(
        pdf, md_path, transcriber=fake_transcriber, expander=fake_expander
    )

    assert result == md_path
    text = md_path.read_text(encoding="utf-8")
    assert "## From page-01.png" in text
    assert "## From page-08.png" in text
    assert text.index("page-01.png") < text.index("page-08.png")
    assert text.count("Expanded.") == 8

    output = capsys.readouterr().out
    assert "Transcribing page-01.png" in output
    assert "Expanding page-01" in output


def test_transcribe_page_strips_markdown_code_fence(tmp_path) -> None:
    image = tmp_path / "page-01.png"
    image.write_bytes(b"fake-png")

    def fake_post_json(url, payload):
        return {"message": {"content": "```markdown\n## Problem 1\nWhat is 12 times 8?\n```"}}

    markdown = transcribe_page(image, post_json=fake_post_json)

    assert markdown == "## Problem 1\nWhat is 12 times 8?"


def test_expand_shared_context_asks_text_model_to_make_problems_self_contained() -> None:
    markdown = (
        "## Problem 2\nBag A: 121, 81\nPick two numbers.\n\n"
        "## Problem 3\nPick two numbers again."
    )
    captured = {}

    def fake_post_json(url, payload):
        captured["url"] = url
        captured["payload"] = payload
        return {"message": {"content": "## Problem 2\nBag A: 121, 81\nPick two numbers.\n\n## Problem 3\nBag A: 121, 81\nPick two numbers again."}}

    expanded = expand_shared_context(markdown, post_json=fake_post_json)

    assert expanded.count("121") == 2
    assert captured["url"] == "http://localhost:11434/api/chat"
    assert captured["payload"]["model"] == "qwen3:8b"
    assert captured["payload"]["stream"] is False
    assert captured["payload"]["options"] == {"temperature": 0, "num_predict": 1500}

    message = captured["payload"]["messages"][0]["content"]
    assert "self-contained" in message
    assert "blank" in message
    assert markdown in message


def test_transcribe_page_strips_underscore_blank_lines(tmp_path) -> None:
    image = tmp_path / "page-01.png"
    image.write_bytes(b"fake-png")

    def fake_post_json(url, payload):
        return {"message": {"content": "## Problem 15\nExplain the errors.\nExplanation:\n_____________________\n_____________________\n_____________________"}}

    markdown = transcribe_page(image, post_json=fake_post_json)

    assert markdown == "## Problem 15\nExplain the errors.\nExplanation:"
    assert "___" not in markdown