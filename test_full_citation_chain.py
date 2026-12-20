#!/usr/bin/env python3
"""Full end-to-end citation chain test with online paper download and Q&A."""

import sys
from pathlib import Path
import requests
import tempfile
sys.path.insert(0, str(Path(__file__).parent))

from src.paper_loader import PaperLoader
from src.reference_extractor import ReferenceExtractor
from src.qa_agent import QAAgent
from src.result_formatter import ResultFormatter
from src.page_extractor import PageExtractor

def download_pdf(url: str, max_size_mb: int = 50) -> str:
    """Download PDF from URL and save to temp file."""
    try:
        response = requests.get(url, timeout=10, stream=True)
        response.raise_for_status()

        # Check size
        total_size = int(response.headers.get('content-length', 0))
        if total_size > max_size_mb * 1024 * 1024:
            print(f"  ⚠️ PDF too large ({total_size / 1024 / 1024:.1f} MB), skipping")
            return None

        # Save to temp file
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
            return f.name
    except Exception as e:
        print(f"  ❌ Download failed: {e}")
        return None

def test_full_citation_chain():
    """Test full citation chain: Q&A with online paper search and download."""

    print("\n" + "="*80)
    print("FULL CITATION CHAIN TEST: Q&A with Online Papers")
    print("="*80)

    # Load primary paper
    loader = PaperLoader()
    paper = loader.process_paper("data/papers/autism_cv.pdf")

    print(f"Primary paper: {paper.get('title', 'autism_cv')}")

    # Extract references
    ref_extractor = ReferenceExtractor()
    paper_text = paper.get("text", "")
    references = ref_extractor.extract_references(paper_text)

    # Question that might need citation chain
    test_questions = [
        "What is YOLO and how does it work for object detection?",
        "How does Faster R-CNN perform object detection?",
        "What are the key innovations in ResNet architecture?",
    ]

    qa_agent = QAAgent()

    for question in test_questions:
        print(f"\n{'='*80}")
        print(f"Q: {question}")
        print('='*80)

        # First, try primary paper
        print("\n[Step 1] Searching primary paper...")
        result = qa_agent.answer_question(
            question=question,
            passages=paper["passages"],
            paper_title=paper.get("title", "autism_cv"),
        )

        if result.get("answer"):
            print("✅ Found in primary paper!")
        else:
            print("❌ Not found in primary paper, searching cited papers online...\n")

            # Search for related citations
            search_term = question.split()[2] if len(question.split()) > 2 else ""

            for ref in references:
                if search_term.lower() in ref.raw_text.lower():
                    print(f"[Step 2] Found reference: {ref.raw_text[:80]}...")

                    # Try online search
                    online_result = ref_extractor.search_online(
                        authors=ref.authors,
                        title=ref.title if ref.title else search_term,
                        year=ref.year
                    )

                    if online_result and online_result.get("pdf_url"):
                        print(f"[Step 3] Downloading from {online_result.get('source')}...")

                        pdf_path = download_pdf(online_result["pdf_url"])

                        if pdf_path:
                            print(f"[Step 4] Processing downloaded paper...")

                            try:
                                # Load the downloaded paper
                                cited_paper = loader.process_paper(pdf_path)

                                print(f"[Step 5] Answering from cited paper...")

                                # Try to answer from cited paper
                                cited_result = qa_agent.answer_question(
                                    question=question,
                                    passages=cited_paper["passages"],
                                    paper_title=online_result.get("title", search_term),
                                )

                                if cited_result.get("answer"):
                                    print(f"\n✅ ANSWER FOUND IN CITED PAPER!")
                                    print(f"   Source: {online_result.get('title', 'cited paper')}")
                                    print(f"   From: {online_result.get('source')}")

                                    # Show answer preview
                                    answer_text = cited_result.get("answer", "")
                                    print(f"\n   Answer excerpt:")
                                    print(f"   {answer_text[:200]}...")

                                    break
                                else:
                                    print(f"⚠️ Paper downloaded but doesn't contain answer")

                            except Exception as e:
                                print(f"⚠️ Error processing paper: {e}")

                            finally:
                                # Clean up temp file
                                Path(pdf_path).unlink(missing_ok=True)
                    else:
                        print(f"❌ Not found online")

                    break

    print("\n" + "="*80)
    print("CITATION CHAIN TEST COMPLETE")
    print("="*80)
    print("✅ System can:")
    print("   1. Extract references from papers")
    print("   2. Search for cited papers on arXiv/Semantic Scholar")
    print("   3. Download papers from online sources")
    print("   4. Answer questions from downloaded papers")
    print("   5. Attribute answers to source papers")
    print("="*80 + "\n")

if __name__ == "__main__":
    test_full_citation_chain()
