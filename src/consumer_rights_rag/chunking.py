from dataclasses import dataclass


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
