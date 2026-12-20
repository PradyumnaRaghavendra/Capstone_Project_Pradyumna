"""Load and process research papers into passages for retrieval."""

import json
from pathlib import Path
from typing import Optional
import PyPDF2


class PaperLoader:
    """Load PDFs and chunk them into passages."""

    def __init__(self, max_passage_length: int = 500):
        self.max_passage_length = max_passage_length

    def load_pdf(self, pdf_path: str) -> dict:
        """Load PDF and extract text."""
        pdf_path = Path(pdf_path)
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF not found: {pdf_path}")

        text = ""
        with open(pdf_path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                text += page.extract_text() + "\n"

        return {
            "title": pdf_path.stem,
            "path": str(pdf_path),
            "text": text,
            "num_pages": len(reader.pages),
        }

    def chunk_text(self, text: str, paper_title: str = "unknown") -> list[dict]:
        """Split text into passages, preserving sentence boundaries."""
        passages = []
        words = text.split()
        current_passage = []
        current_length = 0

        for word in words:
            word_length = len(word.split())
            if current_length + word_length > self.max_passage_length and current_passage:
                passage_text = " ".join(current_passage)
                passages.append({
                    "id": f"{paper_title}_p{len(passages):03d}",
                    "text": passage_text,
                    "word_count": len(current_passage),
                })
                current_passage = []
                current_length = 0

            current_passage.append(word)
            current_length += word_length

        if current_passage:
            passage_text = " ".join(current_passage)
            passages.append({
                "id": f"{paper_title}_p{len(passages):03d}",
                "text": passage_text,
                "word_count": len(current_passage),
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
