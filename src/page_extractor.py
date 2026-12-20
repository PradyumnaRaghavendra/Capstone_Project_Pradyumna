"""Extract page numbers for citations from PDFs."""

import fitz  # PyMuPDF
from pathlib import Path
from typing import NamedTuple


class PageMatch(NamedTuple):
    """Citation match with page information."""
    text: str
    page_number: int
    page_text: str


class PageExtractor:
    """Extract page information from PDFs for citations."""

    def __init__(self, pdf_path: str):
        """Initialize with PDF path."""
        self.pdf_path = Path(pdf_path)
        if not self.pdf_path.exists():
            raise FileNotFoundError(f"PDF not found: {pdf_path}")

        self.doc = fitz.open(str(self.pdf_path))
        self.total_pages = self.doc.page_count
        self.pages_cache = {}

    def _get_page_text(self, page_num: int) -> str:
        """Get text from a specific page (cached)."""
        if page_num not in self.pages_cache:
            if page_num < 0 or page_num >= self.total_pages:
                return ""
            page = self.doc[page_num]
            self.pages_cache[page_num] = page.get_text()
        return self.pages_cache[page_num]

    def _normalize_whitespace(self, text: str) -> str:
        """Normalize whitespace for matching."""
        return " ".join(text.split())

    def find_citation_page(self, citation_text: str) -> int:
        """
        Find which page contains the citation.
        Uses normalized whitespace matching.
        Returns page number (1-indexed), or -1 if not found.
        """
        norm_citation = self._normalize_whitespace(citation_text)

        # Search from start
        for page_num in range(self.total_pages):
            page_text = self._get_page_text(page_num)
            norm_page = self._normalize_whitespace(page_text)

            if norm_citation in norm_page:
                return page_num + 1  # Return 1-indexed page number

            # Also try partial match (first 50 chars)
            if len(norm_citation) >= 50:
                partial = norm_citation[:50]
                if partial in norm_page:
                    return page_num + 1

        return -1

    def find_citation_page_with_context(self, citation_text: str) -> PageMatch:
        """
        Find citation page and return with context.
        Returns PageMatch with page number and surrounding text.
        """
        norm_citation = self._normalize_whitespace(citation_text)

        for page_num in range(self.total_pages):
            page_text = self._get_page_text(page_num)
            norm_page = self._normalize_whitespace(page_text)

            # Try exact match first
            if norm_citation in norm_page:
                idx = norm_page.find(norm_citation)
                # Get context: 100 chars before and after
                context_start = max(0, idx - 100)
                context_end = min(len(page_text), idx + len(norm_citation) + 100)
                context = page_text[context_start:context_end].strip()

                return PageMatch(
                    text=citation_text,
                    page_number=page_num + 1,
                    page_text=context,
                )

            # Try partial match
            if len(norm_citation) >= 50:
                partial = norm_citation[:50]
                if partial in norm_page:
                    idx = norm_page.find(partial)
                    context_start = max(0, idx - 100)
                    context_end = min(len(page_text), idx + 200)
                    context = page_text[context_start:context_end].strip()

                    return PageMatch(
                        text=citation_text,
                        page_number=page_num + 1,
                        page_text=context,
                    )

        # Not found
        return PageMatch(
            text=citation_text,
            page_number=-1,
            page_text="",
        )

    def extract_section_from_page(self, page_num: int) -> str:
        """
        Extract section header from page (simple heuristic).
        Looks for all-caps lines or numbered sections.
        """
        if page_num < 1 or page_num > self.total_pages:
            return ""

        page_text = self._get_page_text(page_num - 1)
        lines = page_text.split("\n")

        for line in lines:
            stripped = line.strip()
            # Look for section headers
            if (len(stripped) > 2 and len(stripped) < 100 and
                (stripped.isupper() or stripped[0].isdigit())):
                return stripped

        return ""

    def get_pdf_info(self) -> dict:
        """Get metadata about the PDF."""
        metadata = self.doc.metadata or {}
        return {
            "title": metadata.get("title", "Unknown"),
            "author": metadata.get("author", "Unknown"),
            "pages": self.total_pages,
            "creation_date": metadata.get("creationDate", "Unknown"),
        }

    def close(self):
        """Close the PDF document."""
        if self.doc:
            self.doc.close()

    def __enter__(self):
        """Context manager support."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager support."""
        self.close()
