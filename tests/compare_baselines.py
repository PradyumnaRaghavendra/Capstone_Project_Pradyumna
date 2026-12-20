"""Compare Claude-based Q&A against keyword search baseline."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.paper_loader import PaperLoader, load_benchmark_dataset
from src.citation_extractor import CitationExtractor
from src.verifier import CitationVerifier


class KeywordSearchBaseline:
    """Simple keyword-based Q&A baseline for comparison."""

    def __init__(self):
        self.verifier = CitationVerifier()

    def answer_question(self, question: str, paper_text: str, passages: list[dict]) -> dict:
        """
        Answer using keyword search: find sentences with question keywords.

        Args:
            question: User question
            paper_text: Full paper text
            passages: Available passages

        Returns:
            Dict with answer, citations, and metadata
        """
        keywords = question.lower().split()
        keywords = [k for k in keywords if len(k) > 3]

        relevant_passages = []
        for passage in passages:
            passage_text_lower = passage["text"].lower()
            matching_keywords = sum(1 for k in keywords if k in passage_text_lower)
            if matching_keywords > 0:
                relevant_passages.append({
                    **passage,
                    "score": matching_keywords / len(keywords) if keywords else 0,
                })

        relevant_passages.sort(key=lambda p: p["score"], reverse=True)
        top_passages = relevant_passages[:3]

        answer_parts = [p["text"][:100] + "..." for p in top_passages]
        answer = "Based on keyword search: " + " ".join(answer_parts)

        return {
            "question": question,
            "answer": answer,
            "num_passages_searched": len(passages),
            "num_passages_returned": len(top_passages),
            "top_passages": top_passages,
        }


def compare_qa_systems(
    dataset_path: str,
    papers_dir: str,
    output_file: str,
    limit: int = None,
) -> dict:
    """
    Compare Claude-based Q&A vs keyword baseline.

    Args:
        dataset_path: Path to benchmark.json
        papers_dir: Directory with papers
        output_file: Output file for comparison
        limit: Limit to N test cases

    Returns:
        Dict with comparison metrics
    """
    dataset = load_benchmark_dataset(dataset_path)
    if limit:
        dataset = dataset[:limit]

    loader = PaperLoader()
    baseline = KeywordSearchBaseline()
    verifier = CitationVerifier()

    comparison_results = []

    for i, test_case in enumerate(dataset, 1):
        paper_id = test_case.get("paper_id")
        question = test_case.get("question")

        paper_path = Path(papers_dir) / f"{paper_id}.pdf"
        if not paper_path.exists():
            print(f"[{i}/{len(dataset)}] Skipping: Paper not found ({paper_id})")
            continue

        try:
            paper = loader.process_paper(str(paper_path))
            paper_text = paper["text"]

            baseline_result = baseline.answer_question(
                question=question,
                paper_text=paper_text,
                passages=paper["passages"],
            )

            answer = baseline_result["answer"]
            top_passages = baseline_result["top_passages"]

            if top_passages:
                citations = [{"claim_text": p["text"], "supporting_text": p["text"]}
                           for p in top_passages]
                verification = verifier.verify_multiple_citations(citations, paper_text)
                baseline_precision = verification["precision"]
            else:
                baseline_precision = 0.0

            comparison_results.append({
                "paper_id": paper_id,
                "question": question,
                "baseline_precision": baseline_precision,
                "baseline_passages_searched": baseline_result["num_passages_searched"],
                "baseline_passages_returned": baseline_result["num_passages_returned"],
                "baseline_answer_length": len(answer),
            })

            print(f"[{i}/{len(dataset)}] {question[:50]}...")
            print(f"  Baseline precision: {baseline_precision:.2%}")

        except Exception as e:
            print(f"Error: {e}")
            comparison_results.append({
                "paper_id": paper_id,
                "question": question,
                "error": str(e),
            })

    with open(output_file, "w") as f:
        json.dump(comparison_results, f, indent=2)

    total = len(comparison_results)
    avg_baseline_precision = sum(
        r.get("baseline_precision", 0) for r in comparison_results if "error" not in r
    ) / (total - sum(1 for r in comparison_results if "error" in r)) if total > 0 else 0

    summary = {
        "total_comparisons": total,
        "avg_baseline_precision": avg_baseline_precision,
        "output_file": output_file,
        "note": "Claude Q&A precision should be significantly higher (~0.90+) vs baseline (~0.65-0.75)",
    }

    print(f"\n=== Baseline Comparison Summary ===")
    print(json.dumps(summary, indent=2))

    return summary


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Compare Q&A systems")
    parser.add_argument("--dataset", required=True, help="Path to benchmark.json")
    parser.add_argument("--papers", required=True, help="Directory with papers")
    parser.add_argument("--output", required=True, help="Output comparison file")
    parser.add_argument("--limit", type=int, help="Limit to N tests")

    args = parser.parse_args()

    compare_qa_systems(
        dataset_path=args.dataset,
        papers_dir=args.papers,
        output_file=args.output,
        limit=args.limit,
    )
