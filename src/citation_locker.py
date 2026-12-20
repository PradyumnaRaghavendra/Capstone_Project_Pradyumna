"""Citation Locking: Force citations to match actual passage text."""

import re
from difflib import SequenceMatcher


class CitationLocker:
    """Lock Claude's citations to actual passage text via fuzzy matching."""

    def __init__(self, threshold: float = 0.6):
        """
        Args:
            threshold: Minimum similarity score (0-1) to consider a match.
                      0.6 = 60% similar is good enough to lock.
        """
        self.threshold = threshold

    @staticmethod
    def extract_citations(answer_text: str) -> list[dict]:
        """Extract all [Passage N: "text"] citations from answer."""
        pattern = r'\[Passage (\d+): ["\']([^"\']+)["\']\]'
        citations = []

        for match in re.finditer(pattern, answer_text):
            passage_num = int(match.group(1))
            claimed_text = match.group(2)
            full_match = match.group(0)

            citations.append({
                "passage_num": passage_num,
                "claimed_text": claimed_text,
                "full_match": full_match,
                "start": match.start(),
                "end": match.end(),
            })

        return citations

    @staticmethod
    def find_similarity(text1: str, text2: str) -> float:
        """Calculate text similarity (0-1)."""
        return SequenceMatcher(None, text1.lower(), text2.lower()).ratio()

    def find_best_match(self, claimed_text: str, passage_text: str) -> str:
        """
        Find the best matching text in passage for the claimed text.

        Strategy: Search for substrings of claimed_text in passage.
        If exact match exists, return it.
        If not, find the longest substring that matches best.
        """
        # Try exact match first
        if claimed_text in passage_text:
            return claimed_text

        # Try case-insensitive exact match
        if claimed_text.lower() in passage_text.lower():
            start = passage_text.lower().find(claimed_text.lower())
            return passage_text[start:start + len(claimed_text)]

        # Try to find best substring match
        best_match = ""
        best_score = 0

        # Split claimed text into words and search for phrases
        words = claimed_text.split()

        # Try progressively shorter phrases
        for phrase_length in range(len(words), 0, -1):
            for i in range(len(words) - phrase_length + 1):
                phrase = " ".join(words[i:i + phrase_length])

                # Search for this phrase in passage
                for j in range(len(passage_text) - len(phrase) + 1):
                    passage_substring = passage_text[j:j + len(phrase)]
                    score = self.find_similarity(phrase, passage_substring)

                    if score > best_score:
                        best_score = score
                        # Expand to get more context (full sentence if possible)
                        best_match = passage_substring

        # If we found something above threshold, use it
        if best_score >= self.threshold:
            return best_match

        # If no good match, return empty (indicating fabrication)
        return ""

    def lock_citations(self, answer_text: str, passages: list[dict]) -> dict:
        """
        Lock citations to actual passage text.

        Args:
            answer_text: Answer with [Passage N: "text"] citations
            passages: List of dicts with 'id' and 'text' keys

        Returns:
            Dict with:
            - locked_answer: Answer with verified/corrected citations
            - changes_made: Number of citations corrected
            - fabrications_removed: Number of fabrications removed
            - verification_results: Details of each citation
        """
        citations = self.extract_citations(answer_text)

        if not citations:
            return {
                "locked_answer": answer_text,
                "changes_made": 0,
                "fabrications_removed": 0,
                "verification_results": [],
            }

        # Build a map of passage numbers to passage text
        passage_map = {}
        for p in passages:
            # Try to extract passage number from id (e.g., "paper_p001" -> 1)
            try:
                passage_num = int(re.search(r'p(\d+)', p.get('id', '')).group(1))
                passage_map[passage_num] = p.get('text', '')
            except:
                pass

        # Process each citation
        locked_answer = answer_text
        changes_made = 0
        fabrications_removed = 0
        verification_results = []

        # Process in reverse order to maintain position indices
        for citation in reversed(citations):
            passage_num = citation["passage_num"]
            claimed_text = citation["claimed_text"]
            full_match = citation["full_match"]

            # Get the passage text
            if passage_num not in passage_map:
                result = {
                    "passage_num": passage_num,
                    "claimed_text": claimed_text,
                    "status": "fabrication - passage not found",
                    "action": "removed",
                }
                fabrications_removed += 1
                # Remove the citation entirely
                locked_answer = locked_answer[:citation["start"]] + locked_answer[citation["end"]:]
            else:
                passage_text = passage_map[passage_num]

                # Try to find exact match
                if claimed_text in passage_text:
                    result = {
                        "passage_num": passage_num,
                        "claimed_text": claimed_text,
                        "status": "verified",
                        "action": "kept",
                    }
                else:
                    # Try to find best match
                    best_match = self.find_best_match(claimed_text, passage_text)

                    if best_match:
                        # Replace with actual text
                        new_citation = f'[Passage {passage_num}: "{best_match}"]'
                        locked_answer = (
                            locked_answer[:citation["start"]] +
                            new_citation +
                            locked_answer[citation["end"]:]
                        )
                        changes_made += 1
                        result = {
                            "passage_num": passage_num,
                            "claimed_text": claimed_text,
                            "corrected_text": best_match,
                            "status": "corrected",
                            "action": "replaced",
                        }
                    else:
                        # No good match found - fabrication
                        fabrications_removed += 1
                        locked_answer = locked_answer[:citation["start"]] + locked_answer[citation["end"]:]
                        result = {
                            "passage_num": passage_num,
                            "claimed_text": claimed_text,
                            "status": "fabrication - no match found",
                            "action": "removed",
                        }

            verification_results.insert(0, result)

        return {
            "locked_answer": locked_answer,
            "changes_made": changes_made,
            "fabrications_removed": fabrications_removed,
            "verification_results": verification_results,
        }
