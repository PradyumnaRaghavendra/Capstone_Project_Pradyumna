#!/usr/bin/env python3
"""Test improved verifier and show before/after metrics."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.paper_loader import PaperLoader, load_benchmark_dataset
from src.qa_agent import QAAgent
from src.citation_extractor import CitationExtractor
from src.verifier import CitationVerifier  # Original
from src.verifier_improved import ImprovedCitationVerifier  # Improved


def run_improved_benchmark():
    """Compare original vs improved verifier on same benchmark."""

    test_cases = load_benchmark_dataset("data/test_cases/benchmark.json")

    agent = QAAgent()
    citation_extractor = CitationExtractor()
    verifier_original = CitationVerifier()
    verifier_improved = ImprovedCitationVerifier()

    loader = PaperLoader()

    paper_map = {
        "attention_is_all_you_need": "attention_is_all_you_need",
        "bert": "bert",
        "gpt2": "gpt2",
        "resnet": "resnet",
        "vgg": "vgg",
    }

    results = []
    papers_cache = {}

    print("IMPROVED VERIFIER: Before vs. After Comparison")
    print("=" * 80)

    for i, test_case in enumerate(test_cases, 1):
        paper_id = test_case.get("paper_id", "unknown")
        question = test_case.get("question", "")

        # Load paper if not cached
        if paper_id not in papers_cache:
            pdf_path = Path("data/papers") / f"{paper_map.get(paper_id, paper_id)}.pdf"
            if not pdf_path.exists():
                print(f"[{i}/{len(test_cases)}] ⚠️ Paper not found: {paper_id}")
                continue
            papers_cache[paper_id] = loader.process_paper(str(pdf_path))

        paper = papers_cache[paper_id]
        print(f"[{i}/{len(test_cases)}] {question[:60]}...", end=" ", flush=True)

        # Get answer from Claude
        result = agent.answer_question(
            question=question,
            passages=paper["passages"],
            paper_title=paper.get("title", paper_id),
        )

        answer_text = result.get("answer") or ""

        if not answer_text:
            print("❌ No answer")
            continue

        # Extract citations
        citation_objs = citation_extractor.extract_citations_from_answer(answer_text)
        citations = [c.claim_text for c in citation_objs]

        if not citations:
            print("❌ No citations")
            continue

        # Get full paper text
        full_text = paper.get("text", "")

        # Verify with ORIGINAL verifier
        verified_original = []
        for cit in citations:
            verification = verifier_original.verify_citation(cit, full_text)
            verified_original.append(verification.found_in_paper)

        original_verified_count = sum(verified_original)
        original_precision = (original_verified_count / len(citations) * 100) if citations else 0

        # Verify with IMPROVED verifier
        verified_improved = []
        match_types = {"exact": 0, "whitespace_normalized": 0, "partial_match": 0}
        for cit in citations:
            verification = verifier_improved.verify_citation(cit, full_text)
            verified_improved.append(verification.found_in_paper)
            if verification.found_in_paper:
                match_type = verification.match_type
                if match_type in match_types:
                    match_types[match_type] += 1

        improved_verified_count = sum(verified_improved)
        improved_precision = (improved_verified_count / len(citations) * 100) if citations else 0

        improvement = improved_precision - original_precision

        print(
            f"→ Orig: {original_verified_count}/{len(citations)} ({original_precision:.0f}%) | "
            f"Improved: {improved_verified_count}/{len(citations)} ({improved_precision:.0f}%) "
            f"[{improvement:+.0f}%]"
        )

        # Store results
        results.append({
            "question": question,
            "paper_id": paper_id,
            "citations_total": len(citations),
            "citations": citations,
            "original": {
                "verified": original_verified_count,
                "precision": original_precision,
            },
            "improved": {
                "verified": improved_verified_count,
                "precision": improved_precision,
                "match_types": match_types,
            },
        })

    # Calculate aggregate metrics
    print("\n" + "=" * 80)
    print("AGGREGATE RESULTS")
    print("=" * 80)

    total_questions = len(results)
    total_citations = sum(r["citations_total"] for r in results)

    # Original metrics
    original_verified_total = sum(r["original"]["verified"] for r in results)
    original_precision_total = (original_verified_total / total_citations * 100) if total_citations > 0 else 0
    original_fabrication = 100 - original_precision_total

    # Improved metrics
    improved_verified_total = sum(r["improved"]["verified"] for r in results)
    improved_precision_total = (improved_verified_total / total_citations * 100) if total_citations > 0 else 0
    improved_fabrication = 100 - improved_precision_total

    # Match type distribution
    exact_total = sum(r["improved"]["match_types"].get("exact", 0) for r in results)
    normalized_total = sum(r["improved"]["match_types"].get("whitespace_normalized", 0) for r in results)
    partial_total = sum(r["improved"]["match_types"].get("partial_match", 0) for r in results)

    print(f"\nORIGINAL VERIFIER (Strict):")
    print(f"  Total questions: {total_questions}")
    print(f"  Total citations: {total_citations}")
    print(f"  Verified: {original_verified_total}")
    print(f"  Precision: {original_precision_total:.1f}%")
    print(f"  Fabrication rate: {original_fabrication:.1f}%")

    print(f"\nIMPROVED VERIFIER (Flexible + Partial):")
    print(f"  Total questions: {total_questions}")
    print(f"  Total citations: {total_citations}")
    print(f"  Verified: {improved_verified_total}")
    print(f"  Precision: {improved_precision_total:.1f}%")
    print(f"  Fabrication rate: {improved_fabrication:.1f}%")

    print(f"\nMATCH TYPE BREAKDOWN (Improved):")
    print(f"  Exact match: {exact_total}")
    print(f"  Whitespace normalized: {normalized_total}")
    print(f"  Partial match (50+ chars): {partial_total}")
    print(f"  Total verified: {improved_verified_total} = {exact_total} + {normalized_total} + {partial_total}")

    print(f"\nIMPROVEMENT:")
    improvement_pct = improved_precision_total - original_precision_total
    improvement_ratio = (improved_verified_total - original_verified_total)
    print(f"  Precision gain: {improvement_pct:+.1f} percentage points")
    print(f"  Additional citations verified: {improvement_ratio}")
    if original_precision_total > 0:
        relative_improvement = (improvement_pct / original_precision_total * 100)
        print(f"  Relative improvement: {relative_improvement:+.1f}%")

    # Save detailed results
    output_path = Path("reports/improved_verifier_comparison.json")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump({
            "summary": {
                "original_precision": original_precision_total,
                "improved_precision": improved_precision_total,
                "improvement": improvement_pct,
                "original_verified": original_verified_total,
                "improved_verified": improved_verified_total,
                "total_citations": total_citations,
            },
            "match_types": {
                "exact": exact_total,
                "whitespace_normalized": normalized_total,
                "partial_match": partial_total,
            },
            "results": results,
        }, f, indent=2, default=str)

    print(f"\nResults saved to: {output_path}")
    print("=" * 80)


if __name__ == "__main__":
    run_improved_benchmark()
