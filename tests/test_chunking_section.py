"""Specification for chunk_by_section."""

from consumer_rights_rag.chunking import TextChunk, chunk_by_section

LAW = (
    "Konsumentköplag (2022:260)\n"
    "\n"
    "1 kap. Grundläggande bestämmelser\n"
    "\n"
    "1 § Lagen gäller köp av varor.\n"
    "\n"
    "Uttryck i lagen\n"
    "\n"
    "2 § Med vara avses lös egendom. Se även 5 § om undantag.\n"
    "\n"
    "4 a § Särskilt om digitala varor.\n"
)
SECTION_STARTS = [LAW.index("1 §"), LAW.index("2 §"), LAW.index("4 a §")]


def assert_offsets_match(text: str, chunks: list[TextChunk]) -> None:
    for chunk in chunks:
        assert text[chunk.start_offset : chunk.end_offset] == chunk.text


def sections_in(chunk: TextChunk) -> list[int]:
    return [s for s in SECTION_STARTS if chunk.start_offset <= s < chunk.end_offset]


def test_empty_text_gives_no_chunks() -> None:
    assert chunk_by_section("  \n ", max_size=1000, overlap=0) == []


def test_offsets_point_into_the_original_text() -> None:
    assert_offsets_match(LAW, chunk_by_section(LAW, max_size=1000, overlap=0))


def test_each_section_gets_its_own_chunk() -> None:
    chunks = chunk_by_section(LAW, max_size=1000, overlap=0)

    # Every section start is in exactly one chunk, and no chunk holds two
    for start in SECTION_STARTS:
        assert sum(start in range(c.start_offset, c.end_offset) for c in chunks) == 1
    assert all(len(sections_in(c)) <= 1 for c in chunks)


def test_reference_inside_a_sentence_does_not_split() -> None:
    chunks = chunk_by_section(LAW, max_size=1000, overlap=0)
    reference = LAW.index("5 § om undantag")

    assert any(c.start_offset < reference < c.end_offset for c in chunks)


def test_no_text_is_lost() -> None:
    chunks = chunk_by_section(LAW, max_size=1000, overlap=0)
    covered = {i for c in chunks for i in range(c.start_offset, c.end_offset)}

    assert all(i in covered for i, char in enumerate(LAW) if not char.isspace())


def test_long_section_is_split_within_max_size() -> None:
    text = "1 § " + "ord " * 100 + "\n2 § Kort.\n"
    chunks = chunk_by_section(text, max_size=120, overlap=20)

    assert all(len(c.text) <= 120 for c in chunks)
    assert_offsets_match(text, chunks)
    assert any(c.text.startswith("2 §") for c in chunks)


def test_page_is_kept() -> None:
    chunks = chunk_by_section(LAW, max_size=1000, overlap=0, page=3)

    assert chunks and all(c.page == 3 for c in chunks)
