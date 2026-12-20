"""Verify that cited passages actually exist in the paper."""

from typing import NamedTuple


class VerificationResult(NamedTuple):
    """Result of verifying a single citation."""
    claim_text: str
    passage_id: str
    supporting_text: str
    found_in_paper: bool
    matching_text: str = ""
    confidence: float = 1.0


class CitationVerifier:
    """Verify citations against paper text via exact substring match."""

    def __init__(self, case_sensitive: bool = False, min_match_length: int = 10):
        self.case_sensitive = case_sensitive
        self.min_match_length = min_match_length

    @staticmethod
    def _normalize_whitespace(text: str) -> str:
        """Normalize whitespace: collapse newlines and multiple spaces into single spaces."""
        return " ".join(text.split())

    def verify_citation(self, claim_text: str, paper_text: str) -> VerificationResult:
        """
        Check if claim text appears in paper (substring match with whitespace normalization).

        Args:
            claim_text: The text claimed to be from the paper
            paper_text: Full paper text to search

        Returns:
            VerificationResult with found status and matching text if found
        """
        if len(claim_text) < self.min_match_length:
            return VerificationResult(
                claim_text=claim_text,
                passage_id="unknown",
                supporting_text=claim_text,
                found_in_paper=False,
                confidence=0.5,  # Uncertain due to short text
            )

        # Try exact match first (strict)
        search_text = claim_text if self.case_sensitive else claim_text.lower()
        paper_search = paper_text if self.case_sensitive else paper_text.lower()

        if search_text in paper_search:
            idx = paper_search.find(search_text)
            context_start = max(0, idx - 50)
            context_end = min(len(paper_text), idx + len(claim_text) + 50)
            matching_context = paper_text[context_start:context_end].strip()

            return VerificationResult(
                claim_text=claim_text,
                passage_id="unknown",
                supporting_text=claim_text,
                found_in_paper=True,
                matching_text=matching_context,
                confidence=1.0,
            )

        # Try with normalized whitespace (handles PDF newlines, etc.)
        norm_claim = self._normalize_whitespace(search_text)
        norm_paper = self._normalize_whitespace(paper_search)

        if norm_claim in norm_paper:
            idx = norm_paper.find(norm_claim)
            context_start = max(0, idx - 50)
            context_end = min(len(norm_paper), idx + len(norm_claim) + 50)
            matching_context = norm_paper[context_start:context_end].strip()

            return VerificationResult(
                claim_text=claim_text,
                passage_id="unknown",
                supporting_text=claim_text,
                found_in_paper=True,
                matching_text=matching_context,
                confidence=0.95,  # Slightly lower due to whitespace normalization
            )

        return VerificationResult(
            claim_text=claim_text,
            passage_id="unknown",
            supporting_text=claim_text,
            found_in_paper=False,
            confidence=0.0,
        )

    def verify_multiple_citations(self, citations: list[dict], paper_text: str) -> dict:
        """
        Verify a batch of citations and compute metrics.

        Args:
            citations: List of dicts with 'claim_text' and 'supporting_text'
            paper_text: Full paper text

        Returns:
            Dict with metrics: precision, recall, fabrication_rate, results
        """
        results = []
        verified_count = 0

        for citation in citations:
            claim_text = citation.get("claim_text", "")
            supporting_text = citation.get("supporting_text", "")

            result = self.verify_citation(supporting_text, paper_text)
            results.append(result._asdict())

            if result.found_in_paper:
                verified_count += 1

        total_citations = len(citations)
        precision = verified_count / total_citations if total_citations > 0 else 0.0
        fabrication_rate = 1.0 - precision

        return {
            "precision": precision,
            "fabrication_rate": fabrication_rate,
            "total_citations": total_citations,
            "verified_citations": verified_count,
            "results": results,
        }
