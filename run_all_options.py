#!/usr/bin/env python3
"""Run all improvement options and compare results."""

import json
import subprocess
import sys
from pathlib import Path
from datetime import datetime

def run_test(test_script: str, option_name: str):
    """Run a single test and extract results."""
    print(f"\n{'='*70}")
    print(f"Running: {option_name}")
    print(f"{'='*70}\n")

    result = subprocess.run([sys.executable, test_script], cwd=Path.cwd())

    if result.returncode != 0:
        print(f"\n❌ {option_name} FAILED")
        return None

    print(f"\n✅ {option_name} COMPLETED")
    return True


def main():
    """Run all options in sequence."""
    tests = [
        ("test_option1_sentence_chunking.py", "Option 1: Sentence-Level Chunking"),
        ("test_option2_fewshot.py", "Option 2: Few-Shot Prompting"),
        ("test_option3_multipass.py", "Option 3: Multi-Pass Validation"),
        ("test_option5_hybrid.py", "Option 5: Hybrid Super-Strategy"),
        # Option 4 (Semantic Retrieval fix) is optional for now
    ]

    results_summary = {
        "timestamp": datetime.now().isoformat(),
        "baseline": {"name": "V3 (Extraction-First)", "precision": 8.3},
        "tests": [],
    }

    for test_script, option_name in tests:
        success = run_test(test_script, option_name)
        if success:
            results_summary["tests"].append({
                "name": option_name,
                "script": test_script,
                "status": "COMPLETED",
            })
        else:
            results_summary["tests"].append({
                "name": option_name,
                "script": test_script,
                "status": "FAILED",
            })

    # Save summary
    summary_path = Path("reports/all_options_summary.json")
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    with open(summary_path, "w") as f:
        json.dump(results_summary, f, indent=2)

    print(f"\n{'='*70}")
    print("ALL OPTIONS COMPLETED")
    print(f"{'='*70}")
    print(f"Summary saved to: {summary_path}")
    print(f"\nTo compare results, check:")
    print(f"  - reports/benchmark_option1_sentence_chunking.json")
    print(f"  - reports/benchmark_option2_fewshot.json")
    print(f"  - reports/benchmark_option3_multipass.json")
    print(f"  - reports/benchmark_option5_hybrid.json")


if __name__ == "__main__":
    main()
