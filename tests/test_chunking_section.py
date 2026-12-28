"""Specification for chunk_by_section."""

import pytest

from consumer_rights_rag.chunking import TextChunk, chunk_by_section
from consumer_rights_rag.extraction import extract_pages
from eval.run import ROOT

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
TRANSITION = (
    "\nÖvergångsbestämmelser\n"
    "\n"
    "2014:14\n"
    "\n"
    "1. Denna lag träder i kraft den 13 juni 2014.\n"
    "\n"
    "2022:655\n"
    "\n"
    "1. Denna lag träder i kraft den 1 september 2022.\n"
)
SECTION_STARTS = [LAW.index("1 §"), LAW.index("2 §"), LAW.index("4 a §")]


def split(text: str, *, max_size: int = 1000, overlap: int = 0) -> list[TextChunk]:
    return chunk_by_section([(None, text)], max_size=max_size, overlap=overlap)


def assert_offsets_match(text: str, chunks: list[TextChunk]) -> None:
    for chunk in chunks:
        assert text[chunk.start_offset : chunk.end_offset] == chunk.text


def sections_in(chunk: TextChunk) -> list[int]:
    return [s for s in SECTION_STARTS if chunk.start_offset <= s < chunk.end_offset]


def test_empty_text_gives_no_chunks() -> None:
    assert split("  \n ") == []


def test_offsets_point_into_the_original_text() -> None:
    assert_offsets_match(LAW, split(LAW))


def test_each_section_gets_its_own_chunk() -> None:
    chunks = split(LAW)

    # Every section start is in exactly one chunk, and no chunk holds two
    for start in SECTION_STARTS:
        assert sum(start in range(c.start_offset, c.end_offset) for c in chunks) == 1
    assert all(len(sections_in(c)) <= 1 for c in chunks)


def test_reference_inside_a_sentence_does_not_split() -> None:
    chunks = split(LAW)
    reference = LAW.index("5 § om undantag")

    assert any(c.start_offset < reference < c.end_offset for c in chunks)


def test_no_text_is_lost() -> None:
    chunks = split(LAW)
    covered = {i for c in chunks for i in range(c.start_offset, c.end_offset)}

    assert all(i in covered for i, char in enumerate(LAW) if not char.isspace())


def test_long_section_is_split_within_max_size() -> None:
    text = "1 § " + "ord " * 100 + "\n2 § Kort.\n"
    chunks = split(text, max_size=120, overlap=20)

    assert all(len(c.text) <= 120 for c in chunks)
    assert_offsets_match(text, chunks)
    assert any(c.text.startswith("2 §") for c in chunks)


def test_page_is_kept() -> None:
    chunks = chunk_by_section([(3, LAW)], max_size=1000, overlap=0)

    assert chunks and all(c.page == 3 for c in chunks)


def test_chunks_know_their_chapter_and_section() -> None:
    assert [c.section for c in split(LAW)] == ["1 kap. 1 §", "1 kap. 2 §", "1 kap. 4 a §"]


def test_a_law_without_chapters_has_only_the_section() -> None:
    assert [c.section for c in split("1 § Lagen gäller tjänster.\n")] == ["1 §"]


def test_text_without_sections_has_no_label() -> None:
    assert [c.section for c in split("Ett vanligt brev om en vara.")] == [None]


def test_a_heading_joins_the_section_it_names() -> None:
    texts = {c.section: c.text for c in split(LAW)}

    assert texts["1 kap. 2 §"].startswith("Uttryck i lagen")
    assert "Uttryck i lagen" not in texts["1 kap. 1 §"]


def test_a_reference_at_a_line_start_does_not_split() -> None:
    # From 2 kap. 10 § distansavtalslagen: the line break falls right before "12 §"
    text = "10 § Ångerrätt gäller inom 14 dagar från den dag som anges i\n12 § (ångerfrist). Mer.\n"

    assert [c.text for c in split(text)] == [text]


def test_transition_rules_are_apart_from_the_law() -> None:
    chunks = split(LAW + TRANSITION)

    assert [c.section for c in chunks][-3:] == [
        "1 kap. 4 a §",
        "Övergångsbestämmelser (2014:14)",
        "Övergångsbestämmelser (2022:655)",
    ]
    assert not any("träder i kraft" in c.text for c in chunks[:-2])


def test_a_section_goes_on_on_the_next_page() -> None:
    pages: list[tuple[int | None, str]] = [
        (1, "3 kap. Dröjsmål\n1 § Början"),
        (2, "fortsättning.\n2 § Nästa.\n"),
    ]
    chunks = chunk_by_section(pages, max_size=1000, overlap=0)

    assert [(c.page, c.section) for c in chunks if c.section] == [
        (1, "3 kap. 1 §"),
        (2, "3 kap. 1 §"),
        (2, "3 kap. 2 §"),
    ]


def test_a_missed_chapter_heading_gives_no_chapter_instead_of_a_wrong_one() -> None:
    text = "5 kap. Fel\n\n1 § Ett.\n\n2 § Två.\n\noläslig rubrik\n\n1 § Nytt kapitel.\n"

    assert [c.section for c in split(text)][-1] == "1 §"


@pytest.mark.parametrize(
    ("name", "count", "first", "last"),
    [
        ("sfs-2022-260.txt", 97, "1 kap. 1 §", "9 kap. 21 §"),
        ("SFS2022-260.pdf", 97, "1 kap. 1 §", "9 kap. 21 §"),
        ("sfs-2005-59.txt", 55, "1 kap. 1 §", "3 kap. 24 §"),
        ("sfs-1985-716.txt", 63, "1 §", "61 §"),
    ],
)
def test_every_section_of_the_real_laws_is_found(
    name: str, count: int, first: str, last: str
) -> None:
    data = (ROOT / "data" / "laws" / name).read_bytes()
    chunks = chunk_by_section(extract_pages(name, data), max_size=1000, overlap=200)
    labels = list(dict.fromkeys(c.section for c in chunks if c.section and "§" in c.section))

    assert (len(labels), labels[0], labels[-1]) == (count, first, last)
