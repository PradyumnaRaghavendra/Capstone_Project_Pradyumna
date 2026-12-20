#!/usr/bin/env python3
"""Live demo: Load paper, ask question, verify citation."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.paper_loader import PaperLoader
from src.qa_agent import QAAgent
from src.citation_extractor import CitationExtractor
from src.verifier import CitationVerifier

print("=" * 70)
print("BRUTALIST Q&A: LIVE DEMO")
print("=" * 70)
print()

# Load paper
print("📄 Loading Transformer paper...")
loader = PaperLoader()
paper = loader.process_paper("data/papers/attention_is_all_you_need.pdf")
print(f"✅ Loaded: {paper['title']}")
print(f"   Passages: {len(paper['passages'])}")
print()

# Ask question
question = "What is the main architectural innovation in this paper?"
print(f"❓ Question: {question}")
print()

# Get answer
print("🤖 Claude answering...")
agent = QAAgent()
result = agent.answer_question(
    question=question,
    passages=paper["passages"],
    paper_title=paper.get("title", "Paper"),
)
answer = result.get("answer", "")
print("Answer:")
print("-" * 70)
print(answer)
print("-" * 70)
print()

# Extract and verify citations
print("🔍 Verifying citations...")
extractor = CitationExtractor()
verifier = CitationVerifier()

citations = extractor.extract_citations_from_answer(answer)
print(f"Found {len(citations)} citations in answer:")
print()

verified_count = 0
for i, citation in enumerate(citations, 1):
    verification = verifier.verify_citation(citation.claim_text, paper.get("full_text", ""))
    status = "✅ VERIFIED" if verification.found_in_paper else "❌ FABRICATED"
    verified_count += verification.found_in_paper

    print(f"Citation {i}: {status}")
    print(f"  Text: \"{citation.claim_text[:70]}...\"")
    print()

print("=" * 70)
print(f"RESULT: {verified_count}/{len(citations)} citations verified")
precision = (verified_count / len(citations) * 100) if citations else 0
print(f"Precision: {precision:.1f}%")
print("=" * 70)
