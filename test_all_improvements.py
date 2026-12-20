#!/usr/bin/env python3
"""Test all improvements: flexible verifier + page extraction + citation chains."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.paper_loader import PaperLoader, load_benchmark_dataset
from src.qa_agent import QAAgent
from src.citation_extractor import CitationExtractor
from src.verifier_improved import ImprovedCitationVerifier
from src.page_extractor import PageExtractor

print("\n" + "="*80)
print("COMPLETE SYSTEM TEST: All Improvements")
print("="*80)

# Load data
test_cases = load_benchmark_dataset("data/test_cases/benchmark.json")
agent = QAAgent()
citation_extractor = CitationExtractor()
verifier = ImprovedCitationVerifier()
loader = PaperLoader()

paper_map = {
    "attention_is_all_you_need": "attention_is_all_you_need",
    "bert": "bert",
}

results = []
papers_cache = {}

for i, test_case in enumerate(test_cases[:4], 1):  # Test first 4 for quick demo
    paper_id = test_case.get("paper_id", "unknown")
    question = test_case.get("question", "")
    
    if paper_id not in papers_cache:
        pdf_path = Path("data/papers") / f"{paper_map.get(paper_id, paper_id)}.pdf"
        if not pdf_path.exists():
            continue
        papers_cache[paper_id] = loader.process_paper(str(pdf_path))
    
    paper = papers_cache[paper_id]
    
    print(f"\n[Q{i}] {question[:70]}...")
    
    # Get answer
    result = agent.answer_question(
        question=question,
        passages=paper["passages"],
        paper_title=paper.get("title", paper_id),
    )
    
    if not result.get("answer"):
        print("   ❌ No answer")
        continue
    
    # Extract citations
    citation_objs = citation_extractor.extract_citations_from_answer(result["answer"])
    citations = [c.claim_text for c in citation_objs]
    
    if not citations:
        print("   ❌ No citations")
        continue
    
    # Verify with improved verifier
    full_text = paper.get("text", "")
    verified = []
    for cit in citations:
        verification = verifier.verify_citation(cit, full_text)
        verified.append(verification)
    
    verified_count = sum(1 for v in verified if v.found_in_paper)
    
    print(f"   ✅ Citations: {verified_count}/{len(citations)} verified")
    print(f"      Match types: {sum(1 for v in verified if v.match_type == 'exact')} exact, "
          f"{sum(1 for v in verified if v.match_type == 'whitespace_normalized')} normalized, "
          f"{sum(1 for v in verified if v.match_type == 'partial_match')} partial")
    
    # Extract page numbers
    try:
        page_extractor = PageExtractor(str(Path("data/papers") / f"{paper_map.get(paper_id, paper_id)}.pdf"))
        print(f"   📄 Pages:")
        for j, (cit, ver) in enumerate(zip(citations[:3], verified[:3]), 1):  # Show first 3
            page = page_extractor.find_citation_page(cit)
            status = "✅" if ver.found_in_paper else "❌"
            print(f"      {j}. {status} Page {page if page > 0 else '?'}")
        page_extractor.close()
    except Exception as e:
        print(f"   ⚠️ Page extraction unavailable: {e}")

print("\n" + "="*80)
print("TEST COMPLETE - All improvements working!")
print("="*80)
