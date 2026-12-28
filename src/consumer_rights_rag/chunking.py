import re
from dataclasses import dataclass

# A section starts at the beginning of a line, and its text with a capital: "4 a § Särskilt".
# The laws break lines anywhere, so a reference can start a line too ("12 § (ångerfrist)",
# "10 § eller"). Without the capital it would cut a sentence in two and get the wrong label.
# "SFS" is the margin text of the PDFs, which ends up on the first line of a page.
SECTION = re.compile(r"^(?:SFS )?((\d+) (?:[a-z] )?§)\s+(?=[A-ZÅÄÖ])", re.MULTILINE)
CHAPTER = re.compile(r"^(?:SFS )?(\d+ (?:[a-z] )?kap\.) [A-ZÅÄÖ]", re.MULTILINE)
# Rules about older contracts come last. The PDF has no heading for them, so their first
# sentence counts too.
TRANSITION = re.compile(
    r"^(?:Övergångsbestämmelser\s*$|(?:1\. )?Denna lag träder i kraft)", re.MULTILINE
)
# In the transition rules, a line with only a number names the act they came with
ACT = re.compile(r"^(\d{4}:\d+)\s*$", re.MULTILINE)
TRANSITION_LABEL = "Övergångsbestämmelser"


@dataclass(frozen=True)
class TextChunk:
    text: str
    page: int | None
    start_offset: int  # inclusive, in characters, relative to the text that was chunked
    end_offset: int  # exclusive, so original_text[start_offset:end_offset] == text
    section: str | None = None  # "2 kap. 10 §"; None before the first section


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


def heading_start(text: str, start: int) -> int:
    """Move `start` back over the headings right before it, so they join the text they name."""
    while True:
        before = text[:start].rstrip()
        paragraph = before.rfind("\n\n") + 2 if "\n\n" in before else 0
        heading = before[paragraph:]
        # A heading is short and does not end like a sentence or a list item
        if not heading or len(heading) > 150 or heading[-1] in ".,:;":
            return start
        start = paragraph


def chunk_by_section(
    pages: list[tuple[int | None, str]], *, max_size: int, overlap: int
) -> list[TextChunk]:
    """Split law text so each chunk holds one section (§), see tests/test_chunking_section.py.

    - All pages are read together: a section or chapter can go on on the next page. A chunk
      still never spans two pages, and its offsets are relative to its page.
    - Text before the first section (title) is kept, so no text is lost.
    - The transition rules get chunks of their own, one per amending act.
    - A section longer than max_size is split further with chunk_text.
    - Text without sections is split with chunk_text only.
    """
    chunks: list[TextChunk] = []
    chapter = section = None
    number = 0
    in_transition = False
    for page, text in pages:
        cuts: dict[int, str | None] = {0: section}
        transition = None if in_transition else TRANSITION.search(text)
        law_end = 0 if in_transition else transition.start() if transition else len(text)

        chapters = list(CHAPTER.finditer(text, 0, law_end))
        for match in SECTION.finditer(text, 0, law_end):
            while chapters and chapters[0].start() < match.start():
                chapter, number = chapters.pop(0)[1], 0
            if int(match[2]) < number:
                # Numbering started over, so a chapter heading was missed. A source without
                # a chapter is better than one that points to the wrong chapter.
                chapter = None
            number = int(match[2])
            section = f"{chapter} {match[1]}" if chapter else match[1]
            cuts[heading_start(text, match.start())] = section

        if transition:
            in_transition = True
            section = TRANSITION_LABEL
            cuts[transition.start()] = section
        if in_transition:
            for match in ACT.finditer(text, law_end):
                section = f"{TRANSITION_LABEL} ({match[1]})"
                cuts[heading_start(text, match.start())] = section

        for start, end in zip(cuts, [*list(cuts)[1:], len(text)], strict=True):
            # chunk_text splits long sections; shift its offsets from the section to the page
            for part in chunk_text(text[start:end], size=max_size, overlap=overlap, page=page):
                chunks.append(
                    TextChunk(
                        text=part.text,
                        page=page,
                        start_offset=start + part.start_offset,
                        end_offset=start + part.end_offset,
                        section=cuts[start],
                    )
                )
    return chunks
