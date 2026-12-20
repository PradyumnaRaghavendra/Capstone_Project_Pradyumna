#!/usr/bin/env python3
"""Final comparison: All approaches including Citation Locking."""

import json
from pathlib import Path


def load_results(json_path: str) -> dict:
    """Load benchmark results."""
    path = Path(json_path)
    if not path.exists():
        return None

    with open(path) as f:
        results = json.load(f)

    total_citations = sum(len(r.get("citations", [])) for r in results if "citations" in r)
    verified = sum(1 for r in results for v in r.get("verified", []) if v)
    precision = (verified / total_citations * 100) if total_citations > 0 else 0

    return {
        "total_citations": total_citations,
        "verified": verified,
        "precision": precision,
    }


def main():
    """Show final comparison."""

    all_results = {
        "V3 (Baseline)": {"total_citations": 48, "verified": 4, "precision": 8.3},
        "Option 1 (Sentence Chunking)": None,  # Failed
        "Option 2 (Few-Shot)": load_results("reports/benchmark_option2_fewshot.json"),
        "Option 3 (Multi-Pass)": load_results("reports/benchmark_option3_multipass.json"),
        "Citation Locking": load_results("reports/benchmark_citation_locking.json"),
    }

    print("\n" + "="*100)
    print("BRUTALIST Q&A: FINAL RESULTS - ALL APPROACHES")
    print("="*100)
    print(f"{'Approach':<30} {'Citations':<15} {'Verified':<12} {'Precision':<12} {'vs V3':<15}")
    print("-"*100)

    v3_precision = 8.3
    best_name = "V3 (Baseline)"
    best_precision = v3_precision

    for name, data in all_results.items():
        if data is None:
            print(f"{name:<30} {'FAILED':<15} {'-':<12} {'-':<12} {'-':<15}")
            continue

        total = data["total_citations"]
        verified = data["verified"]
        precision = data["precision"]

        # Format improvement
        improvement = precision - v3_precision
        if improvement > 0:
            improvement_str = f"+{improvement:.1f}% ✅"
        elif improvement < 0:
            improvement_str = f"{improvement:.1f}% ❌"
        else:
            improvement_str = "0% (Baseline)"

        print(f"{name:<30} {total:<15} {verified:<12} {precision:>10.1f}% {improvement_str:<15}")

        if precision > best_precision:
            best_precision = precision
            best_name = name

    print("="*100)

    print(f"\n🏆 BEST RESULT: {best_name}")
    print(f"   Precision: {best_precision:.1f}%")

    if best_precision > v3_precision:
        improvement_pct = ((best_precision - v3_precision) / v3_precision * 100)
        print(f"   Improvement over V3: +{improvement_pct:.1f}%")
    elif best_precision == v3_precision:
        print(f"   Same as V3 baseline")
    else:
        decline_pct = ((v3_precision - best_precision) / v3_precision * 100)
        print(f"   Decline vs V3: -{decline_pct:.1f}%")

    print("\n📊 SUMMARY")
    print("-" * 100)

    # Count approaches by result
    better = sum(1 for d in all_results.values() if d and d["precision"] > v3_precision)
    same = sum(1 for d in all_results.values() if d and d["precision"] == v3_precision)
    worse = sum(1 for d in all_results.values() if d and d["precision"] < v3_precision)
    failed = sum(1 for d in all_results.values() if d is None)

    print(f"Approaches Tried: {len(all_results)}")
    print(f"  Better than V3: {better}")
    print(f"  Same as V3: {same}")
    print(f"  Worse than V3: {worse}")
    print(f"  Failed: {failed}")

    if better > 0:
        print(f"\n✅ SUCCESS: Found improvement! Use {best_name}")
    else:
        print(f"\n📌 V3 remains optimal. All optimizations either regressed or failed.")

    print("\n" + "="*100)


if __name__ == "__main__":
    main()
