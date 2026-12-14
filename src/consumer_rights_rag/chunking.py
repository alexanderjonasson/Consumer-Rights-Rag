import re
from dataclasses import dataclass

# A section starts at the beginning of a line: "1 §", "4 a §". A reference inside a
# sentence ("enligt 5 § gäller") is not at a line start, so it does not match.
SECTION_START = re.compile(r"^\d+ (?:[a-z] )?§", re.MULTILINE)


@dataclass(frozen=True)
class TextChunk:
    text: str
    page: int | None
    start_offset: int  # inclusive, in characters, relative to the text that was chunked
    end_offset: int  # exclusive, so original_text[start_offset:end_offset] == text


def chunk_text(text: str, *, size: int, overlap: int, page: int | None = None) -> list[TextChunk]:
    """Split text into fixed-size character chunks where neighbours share `overlap` characters.

    Each page is chunked on its own, so a chunk never spans two pages.
    """
    if size <= 0:
        raise ValueError("size must be positive")
    if overlap < 0 or overlap >= size:
        raise ValueError("overlap must be at least 0 and smaller than size")
    if not text.strip():
        return []

    step = size - overlap
    chunks: list[TextChunk] = []
    start = 0
    while True:
        end = min(start + size, len(text))
        chunks.append(
            TextChunk(text=text[start:end], page=page, start_offset=start, end_offset=end)
        )
        # Stop once a chunk reaches the end; another one would only repeat the overlap.
        if end == len(text):
            return chunks
        start += step


def chunk_by_section(
    text: str, *, max_size: int, overlap: int, page: int | None = None
) -> list[TextChunk]:
    """Split law text so each chunk holds one section (§), see tests/test_chunking_section.py.

    - A section starts at a line that begins with its number and "§", like "1 §" or "4 a §".
      A reference inside a sentence ("enligt 5 § gäller") does not start a section.
    - Text before the first section (title, chapter heading) is kept, so no text is lost.
    - A section longer than max_size is split further, for example with chunk_text.
    - Offsets are relative to `text`, like chunk_text.

    A heading between two sections ("Uttryck i lagen") ends up with the section before it:
    the simplest split, at the cost of headings not labelling the text they introduce.
    """
    # Cut points: the start of the text (keeps the title) and every section start
    cuts = sorted({0, *(match.start() for match in SECTION_START.finditer(text))})
    chunks: list[TextChunk] = []
    for start, end in zip(cuts, [*cuts[1:], len(text)], strict=True):
        # chunk_text splits long sections; shift its offsets from the section to the whole text
        for part in chunk_text(text[start:end], size=max_size, overlap=overlap, page=page):
            chunks.append(
                TextChunk(
                    text=part.text,
                    page=page,
                    start_offset=start + part.start_offset,
                    end_offset=start + part.end_offset,
                )
            )
    return chunks
