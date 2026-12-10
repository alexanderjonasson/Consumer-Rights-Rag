# 0005: PDF text extraction with pypdf, and upload limits

**Context.** `POST /documents` takes untrusted files. Laws are published as text-based PDFs and as plain text; we need text per page so citations can name the page.

**Decision.** pypdf (pure Python, BSD-3) extracts text page by page; `.txt` must be UTF-8 and has no pages. Only `.pdf` and `.txt` are accepted (415 otherwise, also for unreadable PDFs). Files over `MAX_UPLOAD_BYTES` (default 10 MB) get 413. A file with no extractable text gets 422 and nothing is saved. NUL characters are removed before chunking because PostgreSQL text cannot store them. The endpoint is a plain `def` so FastAPI runs the CPU-heavy work in a thread pool.

**Alternatives.** PyMuPDF (better layout handling, but AGPL). pdfplumber (good with tables, slower). OCR such as Tesseract (needed only for scanned PDFs, which these laws are not). Checking file type by content instead of extension (more robust, more code).

**Consequences.** Small dependency, simple code. Layout is lost: columns, headers, footers and tables come out as plain lines, and page headers may end up inside chunks. Scanned PDFs are rejected rather than silently stored empty. On the SFS 2022:260 PDF the text is readable, but the page header and the line-number gutter ("1 2 3 4 5 6 7 8 9 0") end up inside chunks.
