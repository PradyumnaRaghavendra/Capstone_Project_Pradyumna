"""Unit tests for core modules (no Claude calls needed)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.citation_extractor import CitationExtractor, extract_fabrication_markers
from src.verifier import CitationVerifier


class TestCitationExtractor:
    """Test citation extraction from answer text."""

    def test_extract_citations_basic(self):
        """Test basic citation extraction."""
        answer_text = (
            "The main contribution is [Passage 1: 'a novel architecture'] "
            "that uses [Passage 2: 'attention mechanisms']."
        )

        extractor = CitationExtractor()
        citations = extractor.extract_citations_from_answer(answer_text)

        assert len(citations) == 2
        assert citations[0].claim_text == "a novel architecture"
        assert citations[1].claim_text == "attention mechanisms"

    def test_extract_citations_no_citations(self):
        """Test with answer containing no citations."""
        answer_text = "This paper is about machine learning but has no citations."

        extractor = CitationExtractor()
        citations = extractor.extract_citations_from_answer(answer_text)

        assert len(citations) == 0

    def test_extract_citations_malformed(self):
        """Test with malformed citation format."""
        answer_text = "This has [bad citation format] but [Passage 1: 'valid one']."

        extractor = CitationExtractor()
        citations = extractor.extract_citations_from_answer(answer_text)

        assert len(citations) == 1
        assert citations[0].claim_text == "valid one"

    def test_fabrication_markers_gate_fail(self):
        """Test detection of GATE_FAIL marker."""
        answer_text = "GATE_FAIL: Insufficient passages to answer this question."

        markers = extract_fabrication_markers(answer_text)

        assert markers["has_gate_fail"] is True
        assert markers["num_citations"] == 0

    def test_fabrication_markers_model_judgment(self):
        """Test detection of model judgment marker."""
        answer_text = "MODEL JUDGMENT: Based on the content, this seems important."

        markers = extract_fabrication_markers(answer_text)

        assert markers["has_model_judgment"] is True

    def test_fabrication_markers_no_coverage(self):
        """Test detection of no-coverage statement."""
        answer_text = "This topic is not covered in the paper."

        markers = extract_fabrication_markers(answer_text)

        assert markers["has_explicit_no_citation"] is True


class TestCitationVerifier:
    """Test citation verification against paper text."""

    def test_verify_citation_found(self):
        """Test verification when citation exists."""
        paper_text = "The Transformer is based on attention mechanisms."
        claim = "based on attention mechanisms"

        verifier = CitationVerifier()
        result = verifier.verify_citation(claim, paper_text)

        assert result.found_in_paper is True
        assert claim.lower() in result.matching_text.lower()

    def test_verify_citation_not_found(self):
        """Test verification when citation doesn't exist."""
        paper_text = "The Transformer uses attention."
        claim = "based on recurrent neural networks"

        verifier = CitationVerifier()
        result = verifier.verify_citation(claim, paper_text)

        assert result.found_in_paper is False

    def test_verify_citation_case_insensitive(self):
        """Test case-insensitive matching."""
        paper_text = "The ATTENTION mechanism is key."
        claim = "attention mechanism"

        verifier = CitationVerifier(case_sensitive=False)
        result = verifier.verify_citation(claim, paper_text)

        assert result.found_in_paper is True

    def test_verify_citation_min_length(self):
        """Test minimum length requirement."""
        paper_text = "ABC is good."
        claim = "is"  # Too short

        verifier = CitationVerifier(min_match_length=10)
        result = verifier.verify_citation(claim, paper_text)

        assert result.found_in_paper is False
        assert result.confidence < 1.0

    def test_verify_multiple_citations(self):
        """Test batch verification."""
        paper_text = (
            "The Transformer uses attention mechanisms. "
            "It was introduced in 2017. The model is very effective."
        )
        citations = [
            {"claim_text": "attention", "supporting_text": "attention mechanisms"},
            {"claim_text": "2017", "supporting_text": "introduced in 2017"},
            {"claim_text": "RNN", "supporting_text": "recurrent neural networks"},
        ]

        verifier = CitationVerifier()
        result = verifier.verify_multiple_citations(citations, paper_text)

        assert result["total_citations"] == 3
        assert result["verified_citations"] == 2
        assert result["fabrication_rate"] == pytest.approx(1/3, rel=0.01)
        assert result["precision"] == pytest.approx(2/3, rel=0.01)


class TestPaperLoader:
    """Test paper loading (requires actual PDF or mocking)."""

    def test_chunk_text_basic(self):
        """Test text chunking."""
        from src.paper_loader import PaperLoader

        text = "word " * 1000  # 1000 words
        loader = PaperLoader(max_passage_length=100)
        passages = loader.chunk_text(text, paper_title="test")

        assert len(passages) > 1  # Should be split into multiple passages
        assert all(p["word_count"] <= 110 for p in passages)  # With some buffer
        assert all("test_p" in p["id"] for p in passages)  # Proper ID format

    def test_chunk_text_preserves_text(self):
        """Test that chunking preserves all text."""
        from src.paper_loader import PaperLoader

        text = "The quick brown fox " * 100
        loader = PaperLoader(max_passage_length=50)
        passages = loader.chunk_text(text, paper_title="test")

        combined = " ".join(p["text"] for p in passages)
        assert text.strip() in combined or combined in text


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
