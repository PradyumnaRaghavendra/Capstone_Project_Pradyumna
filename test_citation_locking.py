#!/usr/bin/env python3
"""Test Citation Locking: Force citations to actual passage text."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.paper_loader import PaperLoader, load_benchmark_dataset
from src.qa_agent import QAAgent
from src.citation_extractor import CitationExtractor
from src.citation_locker import CitationLocker
from src.verifier import CitationVerifier


def run_benchmark():
    """Run benchmark with Citation Locking."""

    test_cases = load_benchmark_dataset("data/test_cases/benchmark.json")

    loader = PaperLoader()
    agent = QAAgent()  # V3 extraction-first
    extractor = CitationExtractor()
    locker = CitationLocker(threshold=0.65)  # 65% similarity threshold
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

        # STEP 2: Lock citations to actual passage text
        lock_result = locker.lock_citations(answer_text, paper["passages"])
        locked_answer = lock_result["locked_answer"]

        # STEP 3: Extract and verify citations from LOCKED answer
        citation_objs = extractor.extract_citations_from_answer(locked_answer)
        citations = [c.claim_text for c in citation_objs]

        # Verify each citation
        verified = []
        for citation in citations:
            full_text = paper.get("full_text", "")
            verification = verifier.verify_citation(citation, full_text)
            verified.append(verification.found_in_paper)

        # Store results
        result["original_answer"] = answer_text
        result["locked_answer"] = locked_answer
        result["citations"] = citations
        result["verified"] = verified
        result["changes_made"] = lock_result["changes_made"]
        result["fabrications_removed"] = lock_result["fabrications_removed"]
        result["verification_details"] = lock_result["verification_results"]

        num_verified = sum(verified)
        print(f"→ {len(citations)} citations, {num_verified} verified (corrected: {lock_result['changes_made']})")
        results.append(result)

    # Save results
    output_path = Path("reports/benchmark_citation_locking.json")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(results, f, indent=2, default=str)

    # Print summary
    total_citations = sum(len(r.get("citations", [])) for r in results if "citations" in r)
    verified = sum(1 for r in results for v in r.get("verified", []) if v)
    precision = (verified / total_citations * 100) if total_citations > 0 else 0

    total_changes = sum(r.get("changes_made", 0) for r in results)
    total_removed = sum(r.get("fabrications_removed", 0) for r in results)

    print(f"\n{'='*70}")
    print(f"CITATION LOCKING: Force Citations to Actual Passage Text")
    print(f"{'='*70}")
    print(f"Total Citations After Locking: {total_citations}")
    print(f"Verified: {verified}")
    print(f"Precision: {precision:.1f}%")
    print(f"\nCorrections Made:")
    print(f"  Citations Corrected: {total_changes}")
    print(f"  Fabrications Removed: {total_removed}")
    print(f"\nComparison:")
    print(f"  V3 (baseline): 8.3%")
    print(f"  Citation Locking: {precision:.1f}%")
    if precision > 8.3:
        improvement = ((precision - 8.3) / 8.3 * 100)
        print(f"  ✅ IMPROVEMENT: +{improvement:.1f}%")
    elif precision == 8.3:
        print(f"  ⚪ SAME AS V3")
    else:
        decline = 8.3 - precision
        print(f"  ❌ REGRESS: -{decline:.1f}%")

    print(f"\nResults saved to: {output_path}")
    print(f"{'='*70}")


if __name__ == "__main__":
    run_benchmark()
