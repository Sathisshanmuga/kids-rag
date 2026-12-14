from pathlib import Path

import pytest

from main.homework_convert import expand_shared_context, render_pages, transcribe_page

import pytest

PDF_PATH = (
        Path(__file__).parents[2]
        / "homework" / "pdf" / "3_MNLEEN_A_C7.pdf"
)

pytestmark = pytest.mark.skipif(
    not PDF_PATH.exists(),
    reason="local homework PDF not present",
)

@pytest.mark.integration
def test_real_transcribe_page_one_reads_bags(tmp_path) -> None:
    pdf = Path(__file__).parents[2] / "homework" / "pdf" / "3_MNLEEN_A_C7.pdf"
    pages = render_pages(pdf, tmp_path)

    markdown = expand_shared_context(transcribe_page(pages[0]))

    print(markdown)
    assert "Problem 1" in markdown
    assert markdown.count("121") >= 3
    assert "169" in markdown
    assert "Bag A" in markdown
    assert "Bag B" in markdown