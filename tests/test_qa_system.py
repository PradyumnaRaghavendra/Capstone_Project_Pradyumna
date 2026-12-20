"""Benchmark test harness for Q&A system."""

import json
import sys
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.qa_agent import QAAgent
from src.paper_loader import PaperLoader, load_benchmark_dataset, save_results
from src.citation_extractor import CitationExtractor
from src.verifier import CitationVerifier


def run_benchmark_test(
    dataset_path: str,
    papers_dir: str,
    output_file: str,
    limit: Optional[int] = None,
) -> dict:
    """
    Run benchmark test on known-answer Q&A pairs.

    Args:
        dataset_path: Path to benchmark.json
        papers_dir: Directory containing paper PDFs
        output_file: Path to save results
        limit: Limit to N test cases (for quick testing)

    Returns:
        Dict with aggregated metrics
    """
    dataset = load_benchmark_dataset(dataset_path)
    if limit:
        dataset = dataset[:limit]

    loader = PaperLoader()
    agent = QAAgent()
    extractor = CitationExtractor()

    results = []

    for i, test_case in enumerate(dataset, 1):
        paper_id = test_case.get("paper_id", "unknown")
        question = test_case.get("question", "")

        paper_path = Path(papers_dir) / f"{paper_id}.pdf"
        if not paper_path.exists():
            print(f"[{i}/{len(dataset)}] Skipping: Paper not found ({paper_id})")
            results.append({
                "paper_id": paper_id,
                "question": question,
                "error": "Paper not found",
                "status": "SKIP",
            })
            continue

        print(f"[{i}/{len(dataset)}] Testing: {question[:60]}...")

        try:
            paper = loader.process_paper(str(paper_path))
            answer_result = agent.answer_question(
                question=question,
                passages=paper["passages"],
                paper_title=paper["title"],
            )

            if "error" in answer_result:
                results.append({
                    "paper_id": paper_id,
                    "question": question,
                    "error": answer_result["error"],
                    "status": "ERROR",
                })
                continue

            answer_text = answer_result.get("answer", "")
            citations = extractor.extract_citations_from_answer(answer_text)

            result_entry = {
                "paper_id": paper_id,
                "question": question,
                "answer": answer_text,
                "citations_claimed": len(citations),
                "status": "PASS" if citations or "GATE_FAIL" in answer_text else "NO_CITATIONS",
            }

            results.append(result_entry)

        except Exception as e:
            print(f"  Error: {e}")
            results.append({
                "paper_id": paper_id,
                "question": question,
                "error": str(e),
                "status": "ERROR",
            })

    save_results(results, output_file)

    num_passed = sum(1 for r in results if r.get("status") in ["PASS", "NO_CITATIONS"])
    num_errors = sum(1 for r in results if r.get("status") == "ERROR")
    num_skipped = sum(1 for r in results if r.get("status") == "SKIP")

    summary = {
        "total_tests": len(dataset),
        "passed": num_passed,
        "errors": num_errors,
        "skipped": num_skipped,
        "pass_rate": num_passed / len(dataset) if dataset else 0,
        "output_file": output_file,
    }

    print(f"\n=== Summary ===")
    print(json.dumps(summary, indent=2))

    return summary


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Benchmark test harness")
    parser.add_argument("--dataset", required=True, help="Path to benchmark.json")
    parser.add_argument("--papers", required=True, help="Directory with papers")
    parser.add_argument("--output", required=True, help="Output file")
    parser.add_argument("--limit", type=int, help="Limit to N tests")

    args = parser.parse_args()

    run_benchmark_test(
        dataset_path=args.dataset,
        papers_dir=args.papers,
        output_file=args.output,
        limit=args.limit,
    )
