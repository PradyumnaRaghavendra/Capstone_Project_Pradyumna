#!/usr/bin/env python3
"""Compare baseline (no refusal) vs claims-based (with refusal) Q&A systems."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.paper_loader import PaperLoader, load_benchmark_dataset
from src.qa_agent import QAAgent  # Baseline - no refusal
from src.qa_agent_strict import StrictQAAgent  # Strict - refuses unsupported
from src.citation_extractor import CitationExtractor  # For baseline extraction
from src.verifier import CitationVerifier  # For baseline verification


def run_comparison():
    """Run both systems on benchmark and compare."""

    test_cases = load_benchmark_dataset("data/test_cases/benchmark.json")

    baseline_agent = QAAgent()  # Baseline (current)
    strict_agent = StrictQAAgent(claim_support_threshold=0.5)  # Strict (new)
    loader = PaperLoader()
    citation_extractor = CitationExtractor()  # For baseline
    citation_verifier = CitationVerifier()  # For baseline

    paper_map = {
        "attention_is_all_you_need": "attention_is_all_you_need",
        "bert": "bert",
        "gpt2": "gpt2",
        "resnet": "resnet",
        "vgg": "vgg",
    }

    baseline_results = []
    strict_results = []
    papers_cache = {}

    print("COMPARING BASELINE vs CLAIMS-BASED Q&A")
    print("="*80)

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
        print(f"\n[{i}/{len(test_cases)}] {question[:60]}...", end=" ", flush=True)

        # BASELINE: Get answer (no refusal mechanism)
        baseline_result = baseline_agent.answer_question(
            question=question,
            passages=paper["passages"],
            paper_title=paper.get("title", paper_id),
        )

        # Extract citations from baseline answer
        baseline_answer = baseline_result.get("answer", "")
        baseline_cit_objs = citation_extractor.extract_citations_from_answer(baseline_answer)
        baseline_citations = [c.claim_text for c in baseline_cit_objs]

        # Verify citations
        baseline_verified = []
        full_text = paper.get("text", "")
        for cit in baseline_citations:
            verification = citation_verifier.verify_citation(cit, full_text)
            baseline_verified.append(verification.found_in_paper)

        baseline_cit_count = len(baseline_citations)
        baseline_verified_count = sum(baseline_verified)

        # STRICT: Get answer (with refusal mechanism)
        strict_result = strict_agent.answer_question(
            question=question,
            passages=paper["passages"],
            paper_title=paper.get("title", paper_id),
        )

        strict_status = strict_result.get("status", "ERROR")
        strict_cit_count = len(strict_result.get("citations", []))

        print(f"→ Baseline: {baseline_cit_count} cit ({baseline_verified_count} ver) | Strict: {strict_status}")

        # Store results
        baseline_results.append({
            "question": question,
            "paper_id": paper_id,
            **baseline_result,
            "citations": baseline_citations,
            "verified": baseline_verified,
        })

        strict_results.append({
            "question": question,
            "paper_id": paper_id,
            **strict_result
        })

    # Calculate metrics
    print("\n" + "="*80)
    print("RESULTS COMPARISON")
    print("="*80)

    # Baseline metrics
    baseline_total_q = len([r for r in baseline_results if r.get("answer")])
    baseline_total_cit = sum(len(r.get("citations", [])) for r in baseline_results)
    baseline_verified = sum(1 for r in baseline_results for v in r.get("verified", []) if v)
    baseline_precision = (baseline_verified / baseline_total_cit * 100) if baseline_total_cit > 0 else 0

    # Strict metrics
    strict_answered = len([r for r in strict_results if r["status"] == "ANSWERED"])
    strict_refused = len([r for r in strict_results if r["status"] == "REFUSED"])
    strict_total_cit = sum(len(r.get("citations", [])) for r in strict_results if r["status"] == "ANSWERED")
    strict_verified = sum(r.get("metrics", {}).get("citations_verified", 0) for r in strict_results if r["status"] == "ANSWERED")
    strict_precision = (strict_verified / strict_total_cit * 100) if strict_total_cit > 0 else 0

    print(f"\nBASELINE (Current - No Refusal):")
    print(f"  Questions: {len(baseline_results)}")
    print(f"  Answered: {baseline_total_q}")
    print(f"  Total citations: {baseline_total_cit}")
    print(f"  Verified: {baseline_verified}")
    print(f"  Precision: {baseline_precision:.1f}%")
    print(f"  Hallucination rate: {100-baseline_precision:.1f}%")

    print(f"\nSTRICT (Claims-Based - With Refusal):")
    print(f"  Questions: {len(strict_results)}")
    print(f"  Answered: {strict_answered}")
    print(f"  Refused: {strict_refused}")
    print(f"  Total citations (in answered): {strict_total_cit}")
    print(f"  Verified: {strict_verified}")
    if strict_total_cit > 0:
        print(f"  Precision (in answered): {strict_precision:.1f}%")
        print(f"  Hallucination rate: {100-strict_precision:.1f}%")
    else:
        print(f"  Precision: N/A (no answers given)")
        print(f"  Hallucination rate: 0% (all answers refused)")

    print(f"\nIMPROVEMENT:")
    print(f"  Hallucination reduction: {100-baseline_precision:.1f}% → {max(0, 100-strict_precision):.1f}%")
    if len(strict_results) > 0:
        print(f"  Refusal rate: {strict_refused/len(strict_results)*100:.1f}%")
    else:
        print(f"  Refusal rate: N/A (no results)")
    print(f"  Trade-off: Refuse {strict_refused} Q to prevent {baseline_total_cit - strict_total_cit} potential hallucinations")

    # Save results
    output = {
        "baseline": {
            "total_questions": len(baseline_results),
            "answered": baseline_total_q,
            "total_citations": baseline_total_cit,
            "verified": baseline_verified,
            "precision": baseline_precision,
            "hallucination_rate": 100 - baseline_precision,
            "results": baseline_results,
        },
        "strict": {
            "total_questions": len(strict_results),
            "answered": strict_answered,
            "refused": strict_refused,
            "total_citations": strict_total_cit,
            "verified": strict_verified,
            "precision": strict_precision,
            "hallucination_rate": max(0, 100 - strict_precision),
            "results": strict_results,
        },
        "comparison": {
            "baseline_hallucination": 100 - baseline_precision,
            "strict_hallucination": max(0, 100 - strict_precision),
            "improvement": max(0, (100 - baseline_precision) - (100 - strict_precision)),
            "refusal_rate": strict_refused / len(strict_results) * 100,
        }
    }

    output_path = Path("reports/comparison_baseline_vs_strict.json")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(output, f, indent=2, default=str)

    print(f"\nResults saved to: {output_path}")
    print("="*80)


if __name__ == "__main__":
    run_comparison()
