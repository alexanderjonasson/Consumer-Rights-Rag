from io import BytesIO

from pypdf import PdfReader
from pypdf.errors import PyPdfError


class UnsupportedFileError(ValueError):
    pass


def clean(text: str) -> str:
    # PostgreSQL text columns cannot store NUL characters, which some PDFs contain
    text = text.replace("\x00", "")
    # Windows ends lines with two characters. The chunker counts characters, so the same
    # law would be cut in other places and give other search results.
    return text.replace("\r\n", "\n").replace("\r", "\n")


def extract_pages(filename: str, data: bytes) -> list[tuple[int | None, str]]:
    """Return (page_number, text) pairs. PDF pages start at 1; plain text has no pages."""
    name = filename.lower()
    pages: list[tuple[int | None, str]]
    if name.endswith(".pdf"):
        try:
            reader = PdfReader(BytesIO(data))
            pages = [(number, page.extract_text()) for number, page in enumerate(reader.pages, 1)]
        except PyPdfError as error:
            raise UnsupportedFileError(f"could not read PDF: {error}") from error
    elif name.endswith(".txt"):
        try:
            pages = [(None, data.decode("utf-8"))]
        except UnicodeDecodeError as error:
            raise UnsupportedFileError("text files must be UTF-8") from error
    else:
        raise UnsupportedFileError("only .pdf and .txt files are supported")

    return [(number, clean(text)) for number, text in pages]
