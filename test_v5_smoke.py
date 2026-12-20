#!/usr/bin/env python3
"""Quick smoke test: V5 on first 3 questions only"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.paper_loader import PaperLoader, load_benchmark_dataset
from src.qa_agent import QAAgent
from src.citation_extractor import CitationExtractor
from src.verifier import CitationVerifier


test_cases = load_benchmark_dataset("data/test_cases/benchmark.json")[:3]
loader = PaperLoader()
agent = QAAgent(use_semantic=True)
extractor = CitationExtractor()
verifier = CitationVerifier()

results = []
papers_cache = {}

for i, tc in enumerate(test_cases, 1):
    paper_id = tc.get("paper_id", "unknown")
    q = tc.get("question", "")

    if paper_id not in papers_cache:
        pdf_path = Path("data/papers") / f"{paper_id}.pdf"
        if not pdf_path.exists():
            print(f"[{i}] ⚠️ Not found: {paper_id}")
            continue
        papers_cache[paper_id] = loader.process_paper(str(pdf_path))

    paper = papers_cache[paper_id]
    print(f"[{i}] {q[:50]}...")

    result = agent.answer_question(q, paper["passages"], paper.get("title", paper_id))
    answer = result.get("answer", "")

    # Extract citations
    cites = extractor.extract_citations_from_answer(answer)
    verified = []
    for c in cites:
        v = verifier.verify_citation(c.claim_text, paper.get("full_text", ""))
        verified.append(v.found_in_paper)

    result["num_cites"] = len(cites)
    result["verified"] = sum(verified)
    results.append(result)
    print(f"    → {len(cites)} citations, {sum(verified)} verified")

total_cites = sum(r["num_cites"] for r in results)
verified_total = sum(r["verified"] for r in results)
precision = (verified_total / total_cites * 100) if total_cites > 0 else 0

print(f"\n📊 V5 Smoke Test (3 questions):")
print(f"   Total citations: {total_cites}")
print(f"   Verified: {verified_total}")
print(f"   Precision: {precision:.1f}%")
print(f"   V3 baseline: 8.3%")
print(f"   Status: {'✅ BETTER' if precision > 8.3 else '❌ WORSE'}")
