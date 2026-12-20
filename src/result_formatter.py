"""Format Q&A results with actual paper quotations and page numbers."""

from dataclasses import dataclass
from typing import List, Optional
from src.verifier_improved import ImprovedCitationVerifier
from src.page_extractor import PageExtractor
from src.citation_extractor import CitationExtractor


@dataclass
class VerifiedCitation:
    claim: str
    paper_quotation: str
    page_number: int
    verified: bool


class ResultFormatter:
    def __init__(self, paper_text: str, page_extractor: PageExtractor):
        self.paper_text = paper_text
        self.page_extractor = page_extractor
        self.verifier = ImprovedCitationVerifier()
        self.citation_extractor = CitationExtractor()

    def format_answer_with_quotations(self, answer: str, paper_title: str = "") -> str:
        """Format answer showing actual paper quotations with page numbers."""

        # Extract citations from Claude's answer
        citation_objs = self.citation_extractor.extract_citations_from_answer(answer)

        if not citation_objs:
            return f"ANSWER:\n{answer}\n\nSUPPORTING EVIDENCE: None found\n"

        # Verify each citation and get actual paper text
        verified_citations = []
        for citation_obj in citation_objs:
            claim = citation_obj.claim_text

            # Verify citation exists in paper
            verification = self.verifier.verify_citation(claim, self.paper_text)

            if verification.found_in_paper:
                # Find the actual paper text that matches
                paper_quotation = self._extract_paper_text(claim)
                page_num = self.page_extractor.find_citation_page(claim)

                verified_citations.append(VerifiedCitation(
                    claim=claim,
                    paper_quotation=paper_quotation,
                    page_number=page_num if page_num > 0 else "?",
                    verified=True
                ))

        # Format output
        output = f"ANSWER:\n{answer}\n\n"
        output += "="*80 + "\n"
        output += "SUPPORTING EVIDENCE FROM PAPER:\n"
        output += "="*80 + "\n"

        if not verified_citations:
            output += "No verified quotations found.\n"
        else:
            for i, vc in enumerate(verified_citations, 1):
                output += f"\n[{i}] PAPER QUOTATION:\n"
                output += f"    \"{vc.paper_quotation}\"\n"
                output += f"    PAGE: {vc.page_number}\n"
                output += f"    Paper: {paper_title}\n"

        output += "\n" + "="*80 + "\n"
        output += f"TOTAL CITATIONS VERIFIED: {len(verified_citations)}/{len(citation_objs)}\n"
        output += "="*80 + "\n"

        return output

    def _extract_paper_text(self, claim: str, context_chars: int = 150) -> str:
        """Extract the actual text from paper that matches the claim."""

        # Try to find exact match first
        if claim in self.paper_text:
            return claim

        # Try normalized match
        normalized_claim = ' '.join(claim.split())
        normalized_paper = ' '.join(self.paper_text.split())

        if normalized_claim in normalized_paper:
            # Find surrounding context
            idx = normalized_paper.find(normalized_claim)
            start = max(0, idx - context_chars)
            end = min(len(normalized_paper), idx + len(normalized_claim) + context_chars)
            return normalized_paper[start:end].strip()

        # For partial match, search for first N characters
        search_len = min(50, len(claim))
        search_text = claim[:search_len]

        if search_text in normalized_paper:
            idx = normalized_paper.find(search_text)
            start = max(0, idx - context_chars//2)
            end = min(len(normalized_paper), idx + search_len + context_chars//2)
            return normalized_paper[start:end].strip()

        # Fallback: return claim itself
        return claim
