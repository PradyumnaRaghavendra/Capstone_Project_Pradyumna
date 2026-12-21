#!/usr/bin/env python3
"""
Full validation script: Run questions on papers, verify citations, calculate precision.
Shows full details: answers, citations, verification status, x/y verified per question.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from src.paper_loader import PaperLoader
from src.qa_agent import QAAgent
from src.citation_extractor import CitationExtractor
from src.verifier_improved import ImprovedCitationVerifier

def run_validation(pdf_path, questions, paper_title="Paper"):
    """
    Run validation on a paper with given questions.

    Args:
        pdf_path: Path to PDF file
        questions: List of 10 questions to ask
        paper_title: Name of the paper

    Returns:
        Dictionary with results: answered_count, total_citations, verified_citations, precision
    """

    print("="*80)
    print(f"VALIDATION RUN: {paper_title}")
    print("="*80)

    # Load paper
    loader = PaperLoader()
    print(f"\n[Loading] {pdf_path}")
    paper = loader.process_paper(pdf_path)
    print(f"[Loaded] Passages: {len(paper.get('passages', []))}\n")

    agent = QAAgent()
    extractor = CitationExtractor()
    verifier = ImprovedCitationVerifier()

    total_citations = 0
    verified_citations = 0
    answered_count = 0
    full_text = paper.get("text", "")

    for i, q in enumerate(questions, 1):
        print(f"\n{'='*80}")
        print(f"Q{i}: {q[:70]}...")
        print('='*80)

        result = agent.answer_question(q, paper["passages"], paper_title)

        if not result.get("answer"):
            print("❌ NO ANSWER\n")
            continue

        answered_count += 1
        print(f"\n📝 CLAUDE'S ANSWER:")
        print(f"{result['answer'][:300]}...\n")

        # Extract citations
        citations = extractor.extract_citations_from_answer(result["answer"])

        if not citations:
            print("⚠️ No citations extracted\n")
            continue

        print(f"🔗 CITATIONS ({len(citations)} total):")

        verified_in_q = 0
        for j, cit in enumerate(citations, 1):
            total_citations += 1
            verification = verifier.verify_citation(cit.claim_text, full_text)

            if verification.found_in_paper:
                verified_citations += 1
                verified_in_q += 1
                status = "✅ VERIFIED"
            else:
                status = "❌ NOT FOUND"

            print(f"  [{j}] {status}")
            print(f"      Text: {cit.claim_text[:80]}...")

        print(f"\n  Result: {verified_in_q}/{len(citations)} verified")

    print(f"\n\n{'='*80}")
    print("FINAL RESULTS")
    print('='*80)
    print(f"Questions Answered: {answered_count}/{len(questions)}")
    print(f"Total Citations Generated: {total_citations}")
    print(f"Citations Verified: {verified_citations}")
    print(f"Citations Refused: {total_citations - verified_citations}")
    print('='*80)

    return {
        "answered_count": answered_count,
        "total_citations": total_citations,
        "verified_citations": verified_citations,
        "refused_citations": total_citations - verified_citations
    }


if __name__ == "__main__":
    # Interactive input mode

    print("\n" + "="*80)
    print("CITATION VALIDATION SCRIPT - Interactive Mode")
    print("="*80 + "\n")

    # Get PDF path from user
    pdf_path = input("Enter PDF file path: ").strip()

    if not Path(pdf_path).exists():
        print(f"❌ Error: File not found: {pdf_path}")
        sys.exit(1)

    # Get paper title
    paper_title = input("Enter paper title (for display): ").strip() or "Paper"

    # Get questions from user (any number)
    print("\nEnter questions (one per line, press Enter twice when done):\n")
    questions = []
    empty_lines = 0

    while True:
        q = input(f"Q{len(questions)+1}: ").strip()

        if q == "":
            empty_lines += 1
            if empty_lines >= 2:  # Two empty lines = done
                break
        else:
            questions.append(q)
            empty_lines = 0

    if len(questions) == 0:
        print(f"❌ Error: Need at least 1 question")
        sys.exit(1)

    # Run validation
    print("\n" + "="*80)
    results = run_validation(pdf_path, questions, paper_title)
