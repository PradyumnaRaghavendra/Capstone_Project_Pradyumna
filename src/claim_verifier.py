"""Verify that cited quotes actually support the claims they're supposed to back."""

from typing import NamedTuple
from difflib import SequenceMatcher


class ClaimVerification(NamedTuple):
    """Result of verifying a claim against its supporting quote."""
    claim: str
    quote: str
    is_supported: bool
    relevance_score: float
    confidence: float
    reasoning: str


class ClaimVerifier:
    """Verify whether quotes actually support their claims."""

    def __init__(self, min_relevance: float = 0.5):
        """
        Args:
            min_relevance: Minimum relevance score (0-1) to consider claim supported.
                          0.5 = moderate relevance required.
        """
        self.min_relevance = min_relevance

    @staticmethod
    def _extract_key_terms(text: str, top_n: int = 5) -> set[str]:
        """Extract key terms (words) from text."""
        # Simple: get unique non-common words
        common = {'the', 'a', 'an', 'is', 'are', 'and', 'or', 'in', 'of', 'to', 'that', 'this', 'it', 'with', 'by'}
        words = text.lower().split()
        words = [w.strip('.,!?;:') for w in words if len(w) > 2]
        words = [w for w in words if w not in common]
        return set(words[:top_n])

    def _calculate_relevance(self, claim: str, quote: str) -> float:
        """
        Calculate how relevant the quote is to the claim (0-1).

        Uses:
        1. Keyword overlap: how many claim keywords appear in quote
        2. Semantic similarity: overall text similarity
        """
        # Extract key terms from claim
        claim_terms = self._extract_key_terms(claim)
        quote_terms = self._extract_key_terms(quote)

        # Keyword overlap score
        if claim_terms:
            overlap = len(claim_terms & quote_terms) / len(claim_terms)
        else:
            overlap = 0.0

        # Text similarity (simple SequenceMatcher)
        similarity = SequenceMatcher(None, claim.lower(), quote.lower()).ratio()

        # Combined score: 60% keyword overlap, 40% text similarity
        relevance = (overlap * 0.6) + (similarity * 0.4)

        return relevance

    def verify_claim(self, claim: str, quote: str) -> ClaimVerification:
        """
        Verify that a quote supports a claim.

        Returns ClaimVerification with:
        - is_supported: True if relevance >= min_relevance
        - relevance_score: 0-1 similarity score
        - confidence: How confident we are in this judgment
        - reasoning: Why we made this decision
        """
        relevance = self._calculate_relevance(claim, quote)
        is_supported = relevance >= self.min_relevance

        # Confidence depends on how clear the signal is
        if relevance > 0.7:
            confidence = 0.95
            reasoning = "Strong keyword overlap and semantic similarity"
        elif relevance > 0.5:
            confidence = 0.75
            reasoning = "Moderate relevance; claim likely supported"
        elif relevance > 0.3:
            confidence = 0.5
            reasoning = "Weak relevance; claim may not be fully supported"
        else:
            confidence = 0.95
            reasoning = "Quote and claim have little in common; claim not supported"

        return ClaimVerification(
            claim=claim,
            quote=quote,
            is_supported=is_supported,
            relevance_score=relevance,
            confidence=confidence,
            reasoning=reasoning,
        )

    def verify_multiple_claims(self, claims: list[tuple[str, str]]) -> dict:
        """
        Verify multiple (claim, quote) pairs.

        Args:
            claims: List of (claim_text, supporting_quote) tuples

        Returns dict with:
            - all_supported: True if all claims are supported
            - supported_count: How many claims are supported
            - average_relevance: Average relevance score
            - results: Detailed verification for each claim
        """
        results = []
        supported_count = 0
        total_relevance = 0.0

        for claim_text, quote_text in claims:
            verification = self.verify_claim(claim_text, quote_text)
            results.append(verification._asdict())

            if verification.is_supported:
                supported_count += 1

            total_relevance += verification.relevance_score

        total_claims = len(claims)
        average_relevance = total_relevance / total_claims if total_claims > 0 else 0.0
        all_supported = supported_count == total_claims

        return {
            "all_supported": all_supported,
            "supported_count": supported_count,
            "total_claims": total_claims,
            "average_relevance": average_relevance,
            "support_rate": supported_count / total_claims if total_claims > 0 else 0.0,
            "results": results,
        }
