#!/usr/bin/env python3
"""Citation Locking FAST: Optimized version using sentence matching."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.paper_loader import PaperLoader, load_benchmark_dataset
from src.qa_agent import QAAgent
from src.citation_extractor import CitationExtractor
from src.verifier import CitationVerifier


def run_benchmark():
    """Run benchmark with fast Citation Locking."""

    test_cases = load_benchmark_dataset("data/test_cases/benchmark.json")

    loader = PaperLoader()
    agent = QAAgent()  # V3 extraction-first
    extractor = CitationExtractor()
    verifier = CitationVerifier()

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
            pdf_path = Path("data/papers") / f"{paper_map.get(paper_id, paper_id)}.pdf"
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
        print(f"[{i}/{len(test_cases)}] {question[:50]}...", end=" ", flush=True)

        # STEP 1: Get answer from Claude (V3)
        result = agent.answer_question(
            question=question,
            passages=paper["passages"],
            paper_title=paper.get("title", paper_id),
        )

        answer_text = result.get("answer") or ""

        # Skip if error or no answer
        if result.get("error") or not answer_text:
            print(f"SKIP" if result.get("error") else "")
            results.append(result)
            continue

        # STEP 2: Extract citations from ORIGINAL answer (Claude's response)
        citation_objs = extractor.extract_citations_from_answer(answer_text)
        citations = [c.claim_text for c in citation_objs]

        # STEP 3: Verify each citation against actual paper text
        verified = []
        full_text = paper.get("text", "")  # Use correct key
        for citation in citations:
            verification = verifier.verify_citation(citation, full_text)
            verified.append(verification.found_in_paper)

        # Store results
        result["answer"] = answer_text
        result["citations"] = citations
        result["verified"] = verified

        num_verified = sum(verified)
        print(f"→ {len(citations)} citations, {num_verified} verified")
        results.append(result)

    # Save results
    output_path = Path("reports/benchmark_citation_locking_fast.json")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(results, f, indent=2, default=str)

    # Print summary
    total_citations = sum(len(r.get("citations", [])) for r in results if "citations" in r)
    verified = sum(1 for r in results for v in r.get("verified", []) if v)
    precision = (verified / total_citations * 100) if total_citations > 0 else 0

    print(f"\n{'='*70}")
    print(f"CLAUDE'S CITATIONS: Verified Against Actual Paper Text")
    print(f"{'='*70}")
    print(f"Total Citations from Claude: {total_citations}")
    print(f"Verified in Paper: {verified}")
    print(f"Precision: {precision:.1f}%")
    print(f"Fabrication Rate: {100 - precision:.1f}%")
    print(f"\nResults saved to: {output_path}")
    print(f"{'='*70}")


if __name__ == "__main__":
    run_benchmark()
