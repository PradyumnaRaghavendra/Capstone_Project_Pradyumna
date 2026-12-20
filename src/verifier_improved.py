"""Improved citation verifier with flexible format matching and partial match support."""

from typing import NamedTuple
import re


class VerificationResult(NamedTuple):
    """Result of verifying a single citation."""
    claim_text: str
    passage_id: str
    supporting_text: str
    found_in_paper: bool
    matching_text: str = ""
    confidence: float = 1.0
    match_type: str = "none"  # "exact", "partial", "format_variation"
    page_number: int = -1


class ImprovedCitationVerifier:
    """Enhanced verifier: exact quotes, flexible formats, partial matches OK."""

    def __init__(
        self,
        case_sensitive: bool = False,
        min_match_length: int = 10,
        partial_match_threshold: int = 50,  # First 50 chars must match
    ):
        self.case_sensitive = case_sensitive
        self.min_match_length = min_match_length
        self.partial_match_threshold = partial_match_threshold

    @staticmethod
    def _normalize_whitespace(text: str) -> str:
        """Normalize whitespace: collapse newlines and multiple spaces."""
        return " ".join(text.split())

    @staticmethod
    def _extract_page_from_context(full_text: str, match_start: int) -> int:
        """
        Estimate page number from character position.
        Assumes ~3000 chars per page (rough estimate).
        """
        chars_per_page = 3000
        page = (match_start // chars_per_page) + 1
        return max(1, page)

    def _try_exact_match(self, search_text: str, paper_search: str) -> tuple[bool, int, str]:
        """Try exact substring match."""
        if search_text in paper_search:
            idx = paper_search.find(search_text)
            page = self._extract_page_from_context(paper_search, idx)
            return True, page, "exact"
        return False, -1, "none"

    def _try_normalized_match(self, search_text: str, paper_search: str) -> tuple[bool, int, str]:
        """Try match after whitespace normalization."""
        norm_search = self._normalize_whitespace(search_text)
        norm_paper = self._normalize_whitespace(paper_search)

        if norm_search in norm_paper:
            idx = norm_paper.find(norm_search)
            page = self._extract_page_from_context(norm_paper, idx)
            return True, page, "normalized"
        return False, -1, "none"

    def _try_partial_match(self, search_text: str, paper_search: str) -> tuple[bool, int, str]:
        """
        Try partial match: first N characters must match exactly.
        Tolerance for truncation/ellipsis.
        """
        if len(search_text) < self.partial_match_threshold:
            return False, -1, "none"

        partial = search_text[: self.partial_match_threshold]
        norm_partial = self._normalize_whitespace(partial)
        norm_paper = self._normalize_whitespace(paper_search)

        if norm_partial in norm_paper:
            idx = norm_paper.find(norm_partial)
            page = self._extract_page_from_context(norm_paper, idx)
            return True, page, "partial"
        return False, -1, "none"

    def verify_citation(self, claim_text: str, paper_text: str) -> VerificationResult:
        """
        Verify citation with improved matching strategy:
        1. Try exact match (strict)
        2. Try normalized whitespace (handles PDF newlines)
        3. Try partial match (first 50+ chars, handles truncation)

        Returns detailed verification with match type and page number.
        """
        if len(claim_text) < self.min_match_length:
            return VerificationResult(
                claim_text=claim_text,
                passage_id="unknown",
                supporting_text=claim_text,
                found_in_paper=False,
                confidence=0.5,
                match_type="too_short",
            )

        # Prepare search text
        search_text = claim_text if self.case_sensitive else claim_text.lower()
        paper_search = paper_text if self.case_sensitive else paper_text.lower()

        # Strategy 1: Exact match
        found, page, match_type = self._try_exact_match(search_text, paper_search)
        if found:
            context_start = max(0, paper_search.find(search_text) - 50)
            context_end = min(
                len(paper_text),
                paper_search.find(search_text) + len(search_text) + 50,
            )
            matching_context = paper_text[context_start:context_end].strip()

            return VerificationResult(
                claim_text=claim_text,
                passage_id="unknown",
                supporting_text=claim_text,
                found_in_paper=True,
                matching_text=matching_context,
                confidence=1.0,
                match_type="exact",
                page_number=page,
            )

        # Strategy 2: Normalized whitespace
        found, page, match_type = self._try_normalized_match(search_text, paper_search)
        if found:
            norm_search = self._normalize_whitespace(search_text)
            norm_paper = self._normalize_whitespace(paper_search)
            idx = norm_paper.find(norm_search)
            context_start = max(0, idx - 50)
            context_end = min(len(norm_paper), idx + len(norm_search) + 50)
            matching_context = norm_paper[context_start:context_end].strip()

            return VerificationResult(
                claim_text=claim_text,
                passage_id="unknown",
                supporting_text=claim_text,
                found_in_paper=True,
                matching_text=matching_context,
                confidence=0.95,  # Slightly lower for normalized match
                match_type="whitespace_normalized",
                page_number=page,
            )

        # Strategy 3: Partial match (first 50+ chars)
        found, page, match_type = self._try_partial_match(search_text, paper_search)
        if found:
            partial = search_text[: self.partial_match_threshold]
            norm_partial = self._normalize_whitespace(partial)
            norm_paper = self._normalize_whitespace(paper_search)
            idx = norm_paper.find(norm_partial)
            context_start = max(0, idx - 50)
            context_end = min(len(norm_paper), idx + self.partial_match_threshold + 50)
            matching_context = norm_paper[context_start:context_end].strip()

            return VerificationResult(
                claim_text=claim_text,
                passage_id="unknown",
                supporting_text=claim_text,
                found_in_paper=True,
                matching_text=matching_context,
                confidence=0.85,  # Lower confidence for partial match
                match_type="partial_match",
                page_number=page,
            )

        # No match found
        return VerificationResult(
            claim_text=claim_text,
            passage_id="unknown",
            supporting_text=claim_text,
            found_in_paper=False,
            confidence=0.0,
            match_type="not_found",
        )

    def verify_multiple_citations(self, citations: list[dict], paper_text: str) -> dict:
        """
        Verify a batch of citations and compute metrics.

        Args:
            citations: List of dicts with 'claim_text' and 'supporting_text'
            paper_text: Full paper text

        Returns:
            Dict with metrics: precision, by_match_type, results
        """
        results = []
        verified_count = 0
        match_type_counts = {
            "exact": 0,
            "whitespace_normalized": 0,
            "partial_match": 0,
            "not_found": 0,
        }

        for citation in citations:
            claim_text = citation.get("claim_text", "")
            supporting_text = citation.get("supporting_text", "")

            result = self.verify_citation(supporting_text, paper_text)
            results.append(result._asdict())

            if result.found_in_paper:
                verified_count += 1

            # Count by match type
            match_type = result.match_type
            if match_type in match_type_counts:
                match_type_counts[match_type] += 1

        total_citations = len(citations)
        precision = verified_count / total_citations if total_citations > 0 else 0.0
        fabrication_rate = 1.0 - precision

        return {
            "precision": precision,
            "fabrication_rate": fabrication_rate,
            "total_citations": total_citations,
            "verified_citations": verified_count,
            "by_match_type": match_type_counts,
            "results": results,
        }
