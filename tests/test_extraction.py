import pytest

from consumer_rights_rag.extraction import extract_pages


# The chunker counts characters, so a line break of two characters would move every
# chunk border after it, and the same law would give other search results.
@pytest.mark.parametrize("line_break", ["\r\n", "\r"])
def test_line_breaks_do_not_change_the_text(line_break: str) -> None:
    text = "1 § Första raden\nandra raden\n\n2 § Nästa paragraf\n"

    pages = extract_pages("lag.txt", text.replace("\n", line_break).encode())

    assert pages == [(None, text)]
