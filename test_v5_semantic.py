#!/usr/bin/env python3
"""Test V5: Extraction-First + Semantic Retrieval"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.paper_loader import PaperLoader, load_benchmark_dataset
from src.qa_agent import QAAgent
from src.citation_extractor import CitationExtractor
from src.verifier import CitationVerifier


def run_test():
    """Run benchmark with semantic retrieval."""

    # Load test cases
    benchmark_path = Path("data/test_cases/benchmark.json")
    test_cases = load_benchmark_dataset(str(benchmark_path))

    # Load papers
    loader = PaperLoader()
    papers_dir = Path("data/papers")
    agent = QAAgent(use_semantic=True)
    extractor = CitationExtractor()
    verifier = CitationVerifier()

    # Map paper IDs
    paper_map = {
        "attention_is_all_you_need": "attention_is_all_you_need",
        "bert": "bert",
        "gpt2": "gpt2",
        "resnet": "resnet",
        "vgg": "vgg",
    }

    results = []
    papers_cache = {}

    for i, test_case in enumerate(test_cases, 1):
        paper_id = test_case.get("paper_id", "unknown")
        question = test_case.get("question", "")

        # Load paper if not cached
        if paper_id not in papers_cache:
            pdf_path = papers_dir / f"{paper_map.get(paper_id, paper_id)}.pdf"
            if not pdf_path.exists():
                print(f"[{i}/{len(test_cases)}] ⚠️ Paper not found: {paper_id}")
                results.append({
                    "paper_id": paper_id,
                    "question": question,
                    "error": "Paper not found",
                })
                continue
            papers_cache[paper_id] = loader.process_paper(str(pdf_path))

        paper = papers_cache[paper_id]
        print(f"[{i}/{len(test_cases)}] {question[:50]}...")

        # Get answer
        result = agent.answer_question(
            question=question,
            passages=paper["passages"],
            paper_title=paper.get("title", paper_id),
        )

        # Extract and verify citations
        answer_text = result.get("answer", "")
        citation_objs = extractor.extract_citations_from_answer(answer_text)
        citations = [c.claim_text for c in citation_objs]
        result["citations"] = citations

        # Verify each citation
        verified = []
        for citation in citations:
            full_text = paper.get("full_text", "")
            verification = verifier.verify_citation(citation, full_text)
            verified.append(verification.found_in_paper)

        result["verified"] = verified
        results.append(result)

    # Save results
    output_path = Path("reports/benchmark_v5_semantic.json")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(results, f, indent=2, default=str)

    # Print summary
    total_citations = sum(len(r.get("citations", [])) for r in results if "citations" in r)
    verified = sum(1 for r in results for v in r.get("verified", []) if v)
    precision = (verified / total_citations * 100) if total_citations > 0 else 0

    print(f"\n✅ Results saved to {output_path}")
    print(f"Citations: {total_citations}")
    print(f"Verified: {verified}")
    print(f"Precision: {precision:.1f}%")


if __name__ == "__main__":
    run_test()
