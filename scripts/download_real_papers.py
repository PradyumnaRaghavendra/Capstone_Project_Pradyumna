"""Download real papers from arXiv using Python requests."""

import requests
import sys
from pathlib import Path
from time import sleep

# Papers to download: (arxiv_id, filename)
PAPERS = [
    ("1706.03762", "attention_is_all_you_need"),
    ("1810.04805", "bert"),
    ("1902.08954", "gpt2"),
    ("1409.1556", "vgg"),
    ("1512.03385", "resnet"),
]

def download_paper(arxiv_id: str, filename: str, output_dir: Path) -> bool:
    """Download a paper from arXiv."""
    url = f"https://arxiv.org/pdf/{arxiv_id}.pdf"
    output_path = output_dir / f"{filename}.pdf"

    print(f"Downloading {arxiv_id} → {filename}...", end=" ", flush=True)

    try:
        # Use headers to avoid being blocked
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }

        response = requests.get(url, headers=headers, timeout=30)

        if response.status_code == 200:
            with open(output_path, 'wb') as f:
                f.write(response.content)
            size_mb = output_path.stat().st_size / (1024 * 1024)
            print(f"✓ ({size_mb:.1f} MB)")
            return True
        else:
            print(f"✗ (HTTP {response.status_code})")
            return False

    except requests.exceptions.Timeout:
        print("✗ (Timeout)")
        return False
    except requests.exceptions.RequestException as e:
        print(f"✗ ({e})")
        return False
    except Exception as e:
        print(f"✗ ({e})")
        return False

if __name__ == "__main__":
    output_dir = Path(__file__).parent.parent / "data" / "papers"
    output_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("DOWNLOADING REAL PAPERS FROM ARXIV")
    print("=" * 60)

    # First, check if requests is available
    try:
        import requests
    except ImportError:
        print("requests library not found. Installing...")
        import subprocess
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "requests"])
        import requests

    successful = 0
    for arxiv_id, filename in PAPERS:
        if download_paper(arxiv_id, filename, output_dir):
            successful += 1
            sleep(1)  # Be nice to arXiv servers
        else:
            print(f"  → If download fails, manually download from:")
            print(f"     https://arxiv.org/pdf/{arxiv_id}.pdf")
            print(f"     and save to: data/papers/{filename}.pdf")

    print("=" * 60)
    print(f"Downloaded {successful}/{len(PAPERS)} papers")
    print("=" * 60)

    if successful > 0:
        print("\n✓ Ready for Phase 2! Run:")
        print("  python tests/full_audit.py --papers data/papers --dataset data/test_cases/benchmark.json --output reports/full_audit_v1")
    else:
        print("\n✗ No papers downloaded. Manual download instructions above.")
