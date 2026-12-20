"""Extract citation claims from Q&A system answers."""

import re
from typing import NamedTuple


class Citation(NamedTuple):
    """A citation claim: the text claiming something + the passage it cites."""
    claim_text: str
    passage_id: str
    passage_text: str
    source_line: int = 0


class CitationExtractor:
    """Extract structured citation claims from answer text."""

    @staticmethod
    def extract_citations_from_answer(answer_text: str) -> list[Citation]:
        """
        Parse answer text and extract citations.

        Matches both formats:
        - "[Passage 2: '...text...']" (with brackets)
        - "Passage 2: '...text...'" (without brackets)
        """
        citations = []
        # Optional brackets: \[? ... \]?
        pattern = r'\[?Passage (\d+): ["\']([^"\']+)["\']\]?'

        for match in re.finditer(pattern, answer_text):
            passage_num = match.group(1)
            passage_text = match.group(2)

            citations.append(Citation(
                claim_text=passage_text,
                passage_id=f"passage_{passage_num}",
                passage_text=passage_text,
            ))

        return citations

    @staticmethod
    def extract_claims_and_citations(answer_text: str, citation_table: list[dict]) -> list[dict]:
        """
        Extract structured claim-citation pairs from answer and citation table.

        Citation table format:
        [{"claim": "...", "passage_source": "Passage 2", "supporting_text": "..."}]
        """
        claims = []
        for entry in citation_table:
            claims.append({
                "claim_text": entry.get("claim", ""),
                "passage_id": entry.get("passage_source", ""),
                "supporting_text": entry.get("supporting_text", ""),
            })
        return claims


def extract_fabrication_markers(answer_text: str) -> dict:
    """Identify markers of potential fabrication in answer."""
    markers = {
        "has_explicit_no_citation": "is not covered" in answer_text or "doesn't address" in answer_text,
        "has_gate_fail": "GATE_FAIL" in answer_text,
        "has_model_judgment": "MODEL JUDGMENT" in answer_text,
        "num_citations": len(re.findall(r'\[Passage \d+:', answer_text)),
    }
    return markers
