#!/usr/bin/env python3
"""Monitor progress of parallel tests."""

import time
import subprocess
from pathlib import Path

def get_latest_lines(file_path: str, num_lines: int = 3) -> list:
    """Get the last N lines from a file."""
    path = Path(file_path)
    if not path.exists():
        return ["[file not found]"]
    try:
        with open(path) as f:
            lines = f.readlines()
        return [line.strip() for line in lines[-num_lines:]]
    except:
        return ["[error reading file]"]


def check_test_status(output_file: str, test_name: str):
    """Check if test completed and get latest progress."""
    lines = get_latest_lines(output_file, 2)

    # Check if completed (look for "OPTION" in last lines)
    completed = any("OPTION" in line for line in lines)

    if completed:
        # Extract final precision
        for line in reversed(lines):
            if "Precision:" in line:
                return f"✅ {test_name}: {line.strip()}"
        return f"✅ {test_name}: COMPLETED"
    else:
        # Show progress (last question)
        return f"⏳ {test_name}: {lines[-1] if lines else 'Starting...'}"


def main():
    """Monitor all three tests in parallel."""

    tests = [
        ("/private/tmp/claude-501/-Users-pradyumna/b6f09891-9832-4cad-9711-582237d281bb/tasks/b5lm28lxx.output", "Option 1 (Sentence Chunking)"),
        ("/private/tmp/claude-501/-Users-pradyumna/b6f09891-9832-4cad-9711-582237d281bb/tasks/bjee6l64c.output", "Option 2 (Few-Shot)"),
        ("/private/tmp/claude-501/-Users-pradyumna/b6f09891-9832-4cad-9711-582237d281bb/tasks/bnxeso2we.output", "Option 3 (Multi-Pass)"),
    ]

    print("Monitoring parallel tests...")
    print("="*70)

    max_checks = 60  # Check for up to 60 minutes
    check_interval = 60  # Check every 60 seconds

    for check_num in range(max_checks):
        print(f"\n[{check_num*check_interval//60}m] Status:")

        all_done = True
        for output_file, test_name in tests:
            status = check_test_status(output_file, test_name)
            print(f"  {status}")
            if "✅" not in status:
                all_done = False

        if all_done:
            print("\n" + "="*70)
            print("✅ ALL TESTS COMPLETED!")
            print("="*70)
            print("\nTo compare results, run:")
            print("  python compare_options.py")
            break

        if check_num < max_checks - 1:
            time.sleep(check_interval)

    if not all_done:
        print("\n⏱️ Max wait time reached. Tests still running.")


if __name__ == "__main__":
    main()
