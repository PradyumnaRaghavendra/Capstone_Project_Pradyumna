"""Verify that citations in Q&A results exist in papers."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.citation_extractor import CitationExtractor
from src.verifier import CitationVerifier
from src.paper_loader import PaperLoader


def verify_all_citations(
    results_file: str,
    papers_dir: str,
    output_file: str,
) -> dict:
    """
    Load Q&A results and verify every citation claim.

    Args:
        results_file: Path to JSON file with Q&A results
        papers_dir: Directory containing paper PDFs
        output_file: Path to save verification report

    Returns:
        Dict with aggregated metrics
    """
    with open(results_file) as f:
        results = json.load(f)

    loader = PaperLoader()
    extractor = CitationExtractor()
    verifier = CitationVerifier()

    verification_results = []
    total_citations = 0
    verified_citations = 0
    fabrications = 0

    for result in results:
        paper_id = result.get("paper_id")
        question = result.get("question", "")
        answer = result.get("answer", "")

        if result.get("error"):
            verification_results.append({
                "paper_id": paper_id,
                "question": question,
                "status": "SKIP",
                "reason": "Original result had error",
            })
            continue

        paper_path = Path(papers_dir) / f"{paper_id}.pdf"
        if not paper_path.exists():
            verification_results.append({
                "paper_id": paper_id,
                "question": question,
                "status": "SKIP",
                "reason": "Paper not found",
            })
            continue

        try:
            paper = loader.load_pdf(str(paper_path))
            paper_text = paper["text"]

            citations = extractor.extract_citations_from_answer(answer)

            if not citations:
                verification_results.append({
                    "paper_id": paper_id,
                    "question": question,
                    "num_citations": 0,
                    "verified": 0,
                    "fabrications": 0,
                    "status": "NO_CITATIONS",
                })
                continue

            verified_count = 0
            fabrication_count = 0
            citation_checks = []

            for citation in citations:
                result = verifier.verify_citation(citation.claim_text, paper_text)
                citation_checks.append({
                    "claim": citation.claim_text,
                    "found": result.found_in_paper,
                    "confidence": result.confidence,
                })

                total_citations += 1
                if result.found_in_paper:
                    verified_citations += 1
                    verified_count += 1
                else:
                    fabrications += 1
                    fabrication_count += 1

            verification_results.append({
                "paper_id": paper_id,
                "question": question,
                "num_citations": len(citations),
                "verified": verified_count,
                "fabrications": fabrication_count,
                "precision": verified_count / len(citations) if citations else 0,
                "status": "PASS" if fabrication_count == 0 else "FABRICATION",
                "citation_checks": citation_checks,
            })

        except Exception as e:
            print(f"Error processing {paper_id}: {e}")
            verification_results.append({
                "paper_id": paper_id,
                "question": question,
                "status": "ERROR",
                "error": str(e),
            })

    with open(output_file, "w") as f:
        json.dump(verification_results, f, indent=2)

    overall_precision = verified_citations / total_citations if total_citations > 0 else 0
    fabrication_rate = fabrications / total_citations if total_citations > 0 else 0

    summary = {
        "total_citations": total_citations,
        "verified_citations": verified_citations,
        "fabrications": fabrications,
        "precision": overall_precision,
        "fabrication_rate": fabrication_rate,
        "output_file": output_file,
    }

    print(f"\n=== Verification Summary ===")
    print(json.dumps(summary, indent=2))

    return summary


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Verify citations in Q&A results")
    parser.add_argument("--results", required=True, help="Path to Q&A results JSON")
    parser.add_argument("--papers", required=True, help="Directory with papers")
    parser.add_argument("--output", required=True, help="Output verification report")

    args = parser.parse_args()

    verify_all_citations(
        results_file=args.results,
        papers_dir=args.papers,
        output_file=args.output,
    )
