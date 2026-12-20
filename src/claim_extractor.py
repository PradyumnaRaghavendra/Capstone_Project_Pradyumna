"""Extract claims and their supporting quotes from Q&A answers."""

import re
from typing import NamedTuple


class Claim(NamedTuple):
    """A claim with its supporting citation."""
    claim_text: str
    supporting_quote: str
    passage_id: str
    passage_num: int


class ClaimExtractor:
    """Extract individual claims from answers with their citations."""

    @staticmethod
    def extract_claims_from_answer(answer_text: str) -> list[Claim]:
        """
        Extract claims and their supporting citations from an answer.

        Looks for patterns like:
        "Claim text [Passage N: "quote"] more text"
        or
        "Claim text Passage N: "quote" more text"

        Returns list of (claim, supporting_quote) pairs.
        """
        claims = []

        # Pattern to find citations: optional brackets + Passage N: "quote" + optional brackets
        citation_pattern = r'\[?Passage (\d+): ["\']([^"\']+)["\']\]?'

        # Split answer into sentences to group claims with citations
        sentences = re.split(r'(?<=[.!?])\s+', answer_text.strip())

        current_claim_parts = []

        for sentence in sentences:
            current_claim_parts.append(sentence)
            current_claim_text = " ".join(current_claim_parts)

            # Find all citations in this accumulated text
            matches = list(re.finditer(citation_pattern, current_claim_text))

            if matches:
                # Process each citation found
                for match in matches:
                    passage_num = int(match.group(1))
                    supporting_quote = match.group(2)

                    # The claim is everything before the citation (or the last sentence)
                    # Remove the citation format from the claim text
                    claim_without_citation = re.sub(
                        r'\[?Passage \d+: ["\'][^"\']+["\']\]?',
                        '',
                        current_claim_text
                    ).strip()

                    # Only add if claim is meaningful
                    if len(claim_without_citation) > 10:
                        claims.append(Claim(
                            claim_text=claim_without_citation,
                            supporting_quote=supporting_quote,
                            passage_id=f"passage_{passage_num}",
                            passage_num=passage_num,
                        ))

                # Reset for next claim group
                current_claim_parts = []

        return claims

    @staticmethod
    def group_claims_by_citation(answer_text: str) -> list[dict]:
        """
        Group the answer text by citation.

        Returns list of dicts:
        {
            "text_before": "...",
            "passage_num": N,
            "quote": "...",
            "claim_context": "text before and after the citation"
        }
        """
        citation_pattern = r'\[?Passage (\d+): ["\']([^"\']+)["\']\]?'
        groups = []

        last_end = 0
        for match in re.finditer(citation_pattern, answer_text):
            passage_num = int(match.group(1))
            quote = match.group(2)

            # Text before this citation
            text_before = answer_text[last_end:match.start()].strip()

            # Context: sentence containing the citation
            context_start = max(0, match.start() - 100)
            context_end = min(len(answer_text), match.end() + 100)
            context = answer_text[context_start:context_end]

            groups.append({
                "text_before": text_before,
                "passage_num": passage_num,
                "quote": quote,
                "claim_context": context.strip(),
            })

            last_end = match.end()

        return groups
