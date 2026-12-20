"""Extract references/citations from research papers."""

import re
from typing import NamedTuple
from pathlib import Path
import requests
import urllib.parse
from urllib.request import urlopen
import tempfile


class Reference(NamedTuple):
    """A single reference extracted from a paper."""
    index: int
    raw_text: str
    authors: str
    year: str
    title: str
    venue: str


class ReferenceExtractor:
    """Extract references from research papers (from References/Bibliography section)."""

    @staticmethod
    def find_references_section(text: str) -> str:
        """
        Find the References or Bibliography section in paper text.
        Returns text from References onward.
        """
        # Common patterns for references section
        patterns = [
            r"(?i)(^|\n)(references?|bibliography|citations?|works cited)(\s|:|\n)",
            r"(?i)\n\s*(REFERENCES?|BIBLIOGRAPHY|CITATIONS?|WORKS CITED)\s*\n",
        ]

        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                # Return text from match onward
                return text[match.start() :]

        # If no explicit section found, assume last 20% of paper might be references
        lines = text.split("\n")
        ref_start = int(len(lines) * 0.8)
        return "\n".join(lines[ref_start:])

    @staticmethod
    def extract_references(text: str, max_refs: int = 100) -> list[Reference]:
        """
        Extract individual references from References section.

        Handles common formats:
        - [1] Author et al., "Title", Venue, Year
        - 1. Author, A., "Title", Venue, Year
        - Author, A., & B., "Title", Venue, Year
        """
        refs = []

        # Find references section
        ref_section = ReferenceExtractor.find_references_section(text)

        # Split by common patterns (numbered or bulleted)
        # Pattern 1: [1], [2], etc.
        ref_pattern = r"\[\d+\]"
        # Pattern 2: 1., 2., etc.
        ref_pattern_2 = r"^\s*\d+\.\s"
        # Pattern 3: • or -
        ref_pattern_3 = r"^\s*[-•]\s"

        lines = ref_section.split("\n")
        current_ref = ""
        ref_num = 0

        for line in lines:
            line = line.strip()
            if not line:
                # Empty line might end a reference
                if current_ref and len(refs) < max_refs:
                    refs.append(
                        Reference(
                            index=ref_num,
                            raw_text=current_ref.strip(),
                            authors=ReferenceExtractor._extract_authors(current_ref),
                            year=ReferenceExtractor._extract_year(current_ref),
                            title=ReferenceExtractor._extract_title(current_ref),
                            venue=ReferenceExtractor._extract_venue(current_ref),
                        )
                    )
                    current_ref = ""
                    ref_num += 1
            else:
                # Check if this starts a new reference
                if re.match(r"^\[?\d+[\]\.]", line) or re.match(ref_pattern_3, line):
                    if current_ref and len(refs) < max_refs:
                        refs.append(
                            Reference(
                                index=ref_num,
                                raw_text=current_ref.strip(),
                                authors=ReferenceExtractor._extract_authors(current_ref),
                                year=ReferenceExtractor._extract_year(current_ref),
                                title=ReferenceExtractor._extract_title(current_ref),
                                venue=ReferenceExtractor._extract_venue(current_ref),
                            )
                        )
                        ref_num += 1
                    current_ref = line
                else:
                    # Continuation of current reference
                    current_ref += " " + line

        # Add last reference
        if current_ref and len(refs) < max_refs:
            refs.append(
                Reference(
                    index=ref_num,
                    raw_text=current_ref.strip(),
                    authors=ReferenceExtractor._extract_authors(current_ref),
                    year=ReferenceExtractor._extract_year(current_ref),
                    title=ReferenceExtractor._extract_title(current_ref),
                    venue=ReferenceExtractor._extract_venue(current_ref),
                )
            )

        return refs

    @staticmethod
    def _extract_authors(ref_text: str) -> str:
        """Extract author names from reference."""
        # Assumes format: "Author et al." or "Author, A., & Author, B."
        # Simple heuristic: everything before first quote or year
        match = re.match(r"([^\"\']*?)(?:\s*[\"\'']|,\s*\d{4})", ref_text)
        if match:
            authors = match.group(1).strip()
            # Remove leading brackets/numbers
            authors = re.sub(r"^\s*[\[\]0-9\.\-\*]*\s*", "", authors)
            return authors[:100]  # Limit length
        return ""

    @staticmethod
    def _extract_year(ref_text: str) -> str:
        """Extract year from reference (4-digit number between 1900-2099)."""
        match = re.search(r"\b(19|20)\d{2}\b", ref_text)
        if match:
            return match.group(0)
        return ""

    @staticmethod
    def _extract_title(ref_text: str) -> str:
        """Extract title (usually in quotes)."""
        # Try double quotes first
        match = re.search(r'["\']([^"\']+)["\']', ref_text)
        if match:
            return match.group(1)[:100]  # Limit length
        return ""

    @staticmethod
    def _extract_venue(ref_text: str) -> str:
        """Extract venue/journal/conference name."""
        # Usually after the title or year
        # Remove authors, year, and title parts
        cleaned = ref_text

        # Remove quoted title
        cleaned = re.sub(r'["\']([^"\']+)["\']', "", cleaned)
        # Remove author part (before first quote usually)
        # Remove year
        cleaned = re.sub(r"\b(19|20)\d{2}\b", "", cleaned)

        # Take last meaningful part
        parts = [p.strip() for p in cleaned.split(",")]
        venue_candidates = [p for p in parts if len(p) > 5 and p.lower() not in ["pp", "vol"]]

        if venue_candidates:
            return venue_candidates[-1][:100]
        return ""

    def search_arxiv(self, authors: str = "", title: str = "", year: str = "") -> dict:
        """
        Search arXiv for a paper by author/title/year.
        Returns: {"found": bool, "arxiv_id": str, "pdf_url": str, "title": str} or None
        """
        try:
            # Build query string
            query_parts = []
            if title:
                query_parts.append(f'title:"{title[:50]}"')
            if authors:
                first_author = authors.split()[0].lower()
                query_parts.append(f'au:{first_author}')
            if year:
                query_parts.append(f'submittedDate:[{year}0101000000 TO {year}1231235959]')

            query = " AND ".join(query_parts) if query_parts else f'all:{title[:30]}'

            # ArXiv API endpoint
            base_url = "http://export.arxiv.org/api/query?"
            params = {
                "search_query": query,
                "max_results": 1,
                "sortBy": "relevance",
                "sortOrder": "descending"
            }

            url = base_url + urllib.parse.urlencode(params)
            response = requests.get(url, timeout=5)
            response.raise_for_status()

            # Parse XML response
            if "<entry>" in response.text:
                # Extract arxiv ID
                match = re.search(r'arxiv\.org/abs/(\d+\.\d+)', response.text)
                if match:
                    arxiv_id = match.group(1)
                    pdf_url = f"http://arxiv.org/pdf/{arxiv_id}.pdf"

                    return {
                        "found": True,
                        "arxiv_id": arxiv_id,
                        "pdf_url": pdf_url,
                        "source": "arXiv"
                    }

            return None

        except Exception as e:
            print(f"[arXiv search] Error: {e}")
            return None

    def search_online(self, authors: str = "", title: str = "", year: str = "") -> dict:
        """
        Search for papers online using multiple sources.
        Strategy: arXiv → Google Scholar → Semantic Scholar
        Returns downloaded PDF path or URL
        """
        # Try 1: arXiv
        result = self.search_arxiv(authors, title, year)
        if result:
            return result

        # Try 2: Semantic Scholar API (free, no auth)
        try:
            if title:
                api_url = "https://api.semanticscholar.org/graph/v1/paper/search"
                params = {
                    "query": title,
                    "limit": 1,
                    "fields": "openAccessPdf,title,authors,year"
                }
                response = requests.get(api_url, params=params, timeout=5)
                response.raise_for_status()
                data = response.json()

                if data.get("data") and len(data["data"]) > 0:
                    paper = data["data"][0]
                    if paper.get("openAccessPdf", {}).get("url"):
                        return {
                            "found": True,
                            "pdf_url": paper["openAccessPdf"]["url"],
                            "title": paper.get("title"),
                            "source": "Semantic Scholar"
                        }
        except Exception as e:
            print(f"[Semantic Scholar search] Error: {e}")

        return None

    def resolve_reference(self, reference: Reference, local_papers_dir: str = "data/papers") -> str:
        """
        Try to resolve reference to a local PDF.
        Returns path if found, None otherwise.
        """
        papers_dir = Path(local_papers_dir)
        if not papers_dir.exists():
            return None

        # Simple heuristic: match reference title against PDF names
        for pdf in papers_dir.glob("*.pdf"):
            pdf_name = pdf.stem.lower()
            # Check if key words from reference match PDF name
            ref_title = reference.title.lower()
            ref_authors = reference.authors.lower()

            # Basic matching
            if any(word in pdf_name for word in ref_title.split()[:3]):
                return str(pdf)
            if any(word in pdf_name for word in ref_authors.split()[:2]):
                return str(pdf)

        return None
