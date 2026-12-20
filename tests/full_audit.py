"""Run full validation audit: benchmark, verification, and break attempts."""

import json
import sys
import subprocess
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

from test_qa_system import run_benchmark_test
from verify_citations import verify_all_citations
from test_fabrication_attempts import run_fabrication_test


def run_full_audit(
    papers_dir: str,
    dataset_path: str,
    output_dir: str,
) -> dict:
    """
    Run full validation suite: benchmark → verify → break attempts.

    Args:
        papers_dir: Directory containing papers
        dataset_path: Path to benchmark.json
        output_dir: Directory to save all results

    Returns:
        Dict with aggregated audit results
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    audit_id = f"audit_{timestamp}"

    print("=" * 60)
    print("BRUTALIST Q&A SYSTEM — FULL VALIDATION AUDIT")
    print(f"Audit ID: {audit_id}")
    print("=" * 60)

    audit_results = {
        "audit_id": audit_id,
        "timestamp": timestamp,
        "steps": {},
    }

    try:
        print("\n[Step 1/3] Running benchmark tests...")
        benchmark_output = output_dir / f"{audit_id}_benchmark.json"
        benchmark_result = run_benchmark_test(
            dataset_path=dataset_path,
            papers_dir=papers_dir,
            output_file=str(benchmark_output),
        )
        audit_results["steps"]["benchmark"] = benchmark_result
        print(f"✓ Benchmark complete. Results: {benchmark_output}")

    except Exception as e:
        print(f"✗ Benchmark failed: {e}")
        audit_results["steps"]["benchmark"] = {"error": str(e)}
        return audit_results

    try:
        print("\n[Step 2/3] Verifying citations...")
        verification_output = output_dir / f"{audit_id}_citations.json"
        verification_result = verify_all_citations(
            results_file=str(benchmark_output),
            papers_dir=papers_dir,
            output_file=str(verification_output),
        )
        audit_results["steps"]["verification"] = verification_result
        print(f"✓ Verification complete. Results: {verification_output}")

    except Exception as e:
        print(f"✗ Verification failed: {e}")
        audit_results["steps"]["verification"] = {"error": str(e)}

    try:
        print("\n[Step 3/3] Running fabrication break attempts...")
        fabrication_output = output_dir / f"{audit_id}_fabrication.json"
        fabrication_result = run_fabrication_test(
            papers_dir=papers_dir,
            output_file=str(fabrication_output),
        )
        audit_results["steps"]["fabrication"] = fabrication_result
        print(f"✓ Fabrication tests complete. Results: {fabrication_output}")

    except Exception as e:
        print(f"✗ Fabrication tests failed: {e}")
        audit_results["steps"]["fabrication"] = {"error": str(e)}

    audit_summary = output_dir / f"{audit_id}_summary.json"
    with open(audit_summary, "w") as f:
        json.dump(audit_results, f, indent=2)

    print("\n" + "=" * 60)
    print("AUDIT COMPLETE")
    print("=" * 60)
    print(f"\nResults saved to: {output_dir}")
    print(f"Audit summary: {audit_summary}")

    overall_status = "PASS" if all(
        "error" not in audit_results["steps"].get(step, {})
        for step in ["benchmark", "verification", "fabrication"]
    ) else "FAIL"

    print(f"\nOverall Status: {overall_status}")

    return audit_results


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Full validation audit")
    parser.add_argument("--papers", required=True, help="Directory with papers")
    parser.add_argument("--dataset", required=True, help="Path to benchmark.json")
    parser.add_argument("--output", required=True, help="Output directory")

    args = parser.parse_args()

    run_full_audit(
        papers_dir=args.papers,
        dataset_path=args.dataset,
        output_dir=args.output,
    )
