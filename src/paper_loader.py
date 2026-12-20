"""Load and process research papers into passages for retrieval."""

import json
import re
from pathlib import Path
from typing import Optional
import PyPDF2


class PaperLoader:
    """Load PDFs and chunk them into passages."""

    def __init__(self, max_passage_length: int = 500):
        self.max_passage_length = max_passage_length

    def load_pdf(self, pdf_path: str) -> dict:
        """Load PDF and extract text, cleaning problematic characters."""
        pdf_path = Path(pdf_path)
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF not found: {pdf_path}")

        text = ""
        with open(pdf_path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                text += page.extract_text() + "\n"

        # Clean text: remove null bytes and other problematic characters
        text = text.replace('\x00', '')  # Remove null bytes
        text = ''.join(c for c in text if ord(c) >= 32 or c in '\n\t\r')  # Keep printable + whitespace

        return {
            "title": pdf_path.stem,
            "path": str(pdf_path),
            "text": text,
            "num_pages": len(reader.pages),
        }

    @staticmethod
    def split_sentences(text: str) -> list[str]:
        """Split text into sentences using regex."""
        # Split on sentence boundaries: period, question mark, exclamation followed by space and uppercase
        sentences = re.split(r'(?<=[.!?])\s+(?=[A-Z])', text)
        # Filter out empty sentences
        return [s.strip() for s in sentences if s.strip()]

    def chunk_text(self, text: str, paper_title: str = "unknown") -> list[dict]:
        """Split text into passages using sentence-level chunking.

        This keeps complete sentences together, grouping them until word limit.
        More precise for exact-text matching than word-count chunking.
        """
        passages = []
        sentences = self.split_sentences(text)

        current_passage = []
        current_word_count = 0

        for sentence in sentences:
            sentence_words = len(sentence.split())

            # If adding this sentence would exceed limit and we have content, save passage
            if current_word_count + sentence_words > self.max_passage_length and current_passage:
                passage_text = " ".join(current_passage)
                passages.append({
                    "id": f"{paper_title}_p{len(passages):03d}",
                    "text": passage_text,
                    "word_count": current_word_count,
                })
                current_passage = []
                current_word_count = 0

            current_passage.append(sentence)
            current_word_count += sentence_words

        # Add final passage
        if current_passage:
            passage_text = " ".join(current_passage)
            passages.append({
                "id": f"{paper_title}_p{len(passages):03d}",
                "text": passage_text,
                "word_count": current_word_count,
            })

        return passages

    def process_paper(self, pdf_path: str) -> dict:
        """Load PDF and return paper with chunked passages."""
        paper = self.load_pdf(pdf_path)
        passages = self.chunk_text(paper["text"], paper["title"])
        paper["passages"] = passages
        return paper


def load_benchmark_dataset(dataset_path: str) -> list[dict]:
    """Load benchmark Q&A dataset from JSON."""
    with open(dataset_path) as f:
        return json.load(f)


def save_results(results: list[dict], output_path: str) -> None:
    """Save Q&A results to JSON."""
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(results, f, indent=2)
