import pytest

from consumer_rights_rag.chunking import TextChunk, chunk_text


def assert_offsets_match(text: str, chunks: list[TextChunk]) -> None:
    for chunk in chunks:
        assert text[chunk.start_offset : chunk.end_offset] == chunk.text


# --- edge cases ---------------------------------------------------------------


def test_empty_text_gives_no_chunks() -> None:
    assert chunk_text("", size=10, overlap=2) == []


def test_whitespace_only_gives_no_chunks() -> None:
    assert chunk_text("   \n\t  ", size=10, overlap=2) == []


def test_text_shorter_than_size_gives_one_chunk() -> None:
    chunks = chunk_text("Hej!", size=10, overlap=2)

    assert chunks == [TextChunk(text="Hej!", page=None, start_offset=0, end_offset=4)]


def test_text_exactly_size_gives_one_chunk() -> None:
    chunks = chunk_text("abcdefghij", size=10, overlap=2)

    assert len(chunks) == 1
    assert chunks[0].end_offset == 10


# --- splitting and overlap ----------------------------------------------------


def test_splits_with_overlap() -> None:
    # step = size - overlap = 4, so chunks start at 0 and 4; the second reaches the end
    chunks = chunk_text("0123456789", size=6, overlap=2)

    assert [(c.start_offset, c.end_offset) for c in chunks] == [(0, 6), (4, 10)]
    assert [c.text for c in chunks] == ["012345", "456789"]


def test_no_chunk_is_only_overlap() -> None:
    # (0,6) and (4,10) cover everything; a third chunk (8,10) would add nothing new
    chunks = chunk_text("0123456789", size=6, overlap=2)

    assert len(chunks) == 2


def test_neighbours_share_exactly_overlap_characters() -> None:
    text = "Konsumenten har rätt att frånträda avtalet inom fjorton dagar. " * 5
    chunks = chunk_text(text, size=50, overlap=10)

    for previous, current in zip(chunks, chunks[1:], strict=False):
        assert previous.end_offset - current.start_offset == 10


def test_chunks_cover_the_whole_text() -> None:
    text = "x" * 123
    chunks = chunk_text(text, size=20, overlap=5)

    assert chunks[0].start_offset == 0
    assert chunks[-1].end_offset == len(text)
    assert all(len(c.text) <= 20 for c in chunks)
    assert_offsets_match(text, chunks)


# --- unicode and pages ----------------------------------------------------------


def test_unicode_offsets_count_characters_not_bytes() -> None:
    text = "Ångerrätt på 14 dagar gäller även för köp på nätet 🛒 enligt lagen."
    chunks = chunk_text(text, size=15, overlap=3)

    assert_offsets_match(text, chunks)
    # dropping the 3 overlapping characters from every chunk after the first rebuilds the text
    assert "".join(c.text[3:] if i else c.text for i, c in enumerate(chunks)) == text


def test_page_is_copied_to_every_chunk() -> None:
    chunks = chunk_text("a" * 30, size=10, overlap=2, page=7)

    assert {c.page for c in chunks} == {7}


# --- invalid arguments ------------------------------------------------------------


@pytest.mark.parametrize(("size", "overlap"), [(0, 0), (-5, 0), (10, -1), (10, 10), (10, 11)])
def test_rejects_invalid_size_or_overlap(size: int, overlap: int) -> None:
    with pytest.raises(ValueError):
        chunk_text("some text", size=size, overlap=overlap)
