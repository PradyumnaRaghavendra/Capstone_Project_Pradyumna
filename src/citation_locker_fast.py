"""Citation Locking (Fast): Force citations to actual passage text via sentence matching."""

import re
from difflib import SequenceMatcher


class CitationLockerFast:
    """Fast Citation Locking using sentence-level matching instead of substring matching."""

    def __init__(self, threshold: float = 0.6):
        """
        Args:
            threshold: Minimum similarity score (0-1) to consider a match.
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
        FAST: Find best matching sentence instead of all substrings.
        Much more efficient than substring comparison.
        """
        # Try exact match first
        if claimed_text in passage_text:
            return claimed_text

        # Try case-insensitive exact match
        if claimed_text.lower() in passage_text.lower():
            start = passage_text.lower().find(claimed_text.lower())
            return passage_text[start:start + len(claimed_text)]

        # FAST: Split passage into sentences and find best match
        # This is O(n) instead of O(n³)
        sentences = re.split(r'(?<=[.!?])\s+', passage_text.strip())

        best_sentence = ""
        best_score = 0

        # Find the sentence most similar to claimed text
        for sentence in sentences:
            score = self.find_similarity(claimed_text, sentence)

            if score > best_score:
                best_score = score
                best_sentence = sentence

        # Return if above threshold, else empty
        return best_sentence if best_score >= self.threshold else ""

    def lock_citations(self, answer_text: str, passages: list[dict]) -> dict:
        """
        Lock citations to actual passage text (FAST VERSION).
        """
        citations = self.extract_citations(answer_text)

        if not citations:
            return {
                "locked_answer": answer_text,
                "changes_made": 0,
                "fabrications_removed": 0,
                "verification_results": [],
            }

        # Build passage map
        passage_map = {}
        for p in passages:
            try:
                passage_num = int(re.search(r'p(\d+)', p.get('id', '')).group(1))
                passage_map[passage_num] = p.get('text', '')
            except:
                pass

        # Process citations (in reverse order to maintain indices)
        locked_answer = answer_text
        changes_made = 0
        fabrications_removed = 0
        verification_results = []

        for citation in reversed(citations):
            passage_num = citation["passage_num"]
            claimed_text = citation["claimed_text"]
            full_match = citation["full_match"]

            if passage_num not in passage_map:
                result = {
                    "passage_num": passage_num,
                    "claimed_text": claimed_text,
                    "status": "fabrication - passage not found",
                    "action": "removed",
                }
                fabrications_removed += 1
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
                    # Try to find best match (FAST)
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
                        # No good match - fabrication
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
