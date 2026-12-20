#!/usr/bin/env python3
"""Compare all options and show improvement over V3 baseline."""

import json
from pathlib import Path

def load_benchmark_results(json_path: str) -> dict:
    """Load benchmark results and calculate metrics."""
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
        "results": results,
    }


def main():
    """Compare all options."""

    options = {
        "V3 (Baseline)": None,  # No file, using reported value
        "Option 1 (Sentence Chunking)": "reports/benchmark_option1_sentence_chunking.json",
        "Option 2 (Few-Shot)": "reports/benchmark_option2_fewshot.json",
        "Option 3 (Multi-Pass)": "reports/benchmark_option3_multipass.json",
        "Option 5 (Hybrid)": "reports/benchmark_option5_hybrid.json",
    }

    results_data = {}

    # Load all results
    for name, path in options.items():
        if path is None:
            results_data[name] = {
                "total_citations": 48,
                "verified": 4,
                "precision": 8.3,
            }
        else:
            data = load_benchmark_results(path)
            if data:
                results_data[name] = data
            else:
                results_data[name] = None

    # Print comparison table
    print("\n" + "="*90)
    print("IMPROVEMENT OPTIONS COMPARISON")
    print("="*90)
    print(f"{'Option':<30} {'Citations':<15} {'Verified':<12} {'Precision':<12} {'vs V3':<12}")
    print("-"*90)

    v3_precision = 8.3

    for name in results_data:
        data = results_data[name]
        if data is None:
            print(f"{name:<30} {'N/A':<15} {'N/A':<12} {'N/A':<12} {'N/A':<12}")
            continue

        total = data["total_citations"]
        verified = data["verified"]
        precision = data["precision"]
        improvement = ((precision - v3_precision) / v3_precision * 100) if v3_precision > 0 else 0

        # Format improvement
        if improvement > 0:
            improvement_str = f"+{improvement:.1f}% ✅"
        elif improvement < 0:
            improvement_str = f"{improvement:.1f}% ❌"
        else:
            improvement_str = "0% ⚪"

        print(f"{name:<30} {total:<15} {verified:<12} {precision:>10.1f}% {improvement_str:<12}")

    print("="*90)

    # Find best option
    best_option = max(
        (name for name, data in results_data.items() if data is not None),
        key=lambda name: results_data[name]["precision"]
    )
    best_precision = results_data[best_option]["precision"]

    print(f"\n🏆 Best Option: {best_option} ({best_precision:.1f}% precision)")

    if best_precision > v3_precision:
        improvement_pct = ((best_precision - v3_precision) / v3_precision * 100)
        print(f"   Improvement: +{improvement_pct:.1f}% over V3")
    elif best_precision == v3_precision:
        print(f"   Same as V3 baseline")
    else:
        decline_pct = ((v3_precision - best_precision) / v3_precision * 100)
        print(f"   ⚠️ Decline: -{decline_pct:.1f}% vs V3")

    print("\n" + "="*90)


if __name__ == "__main__":
    main()
