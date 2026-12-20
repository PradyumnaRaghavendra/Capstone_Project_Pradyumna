#!/usr/bin/env python3
"""Command-line interface for Citation-Verified Q&A system with page numbers and citation chains."""

import argparse
import json
import sys
from pathlib import Path

from src.paper_loader import PaperLoader
from src.qa_agent_strict import StrictQAAgent
from src.page_extractor import PageExtractor
from src.citation_chain_qa import CitationChainQA
from src.citation_extractor import CitationExtractor
from src.verifier_improved import ImprovedCitationVerifier


def main():
    parser = argparse.ArgumentParser(
        description="Answer questions about research papers with verified citations.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Answer a question about one paper
  python src/cli.py --paper data/papers/attention_is_all_you_need.pdf \\
                    --question "What is the main architectural innovation?"

  # Answer with output to JSON
  python src/cli.py --paper data/papers/bert.pdf \\
                    --question "What are the two pre-training tasks?" \\
                    --output result.json

  # Run in strict mode (refuses unsupported claims)
  python src/cli.py --paper data/papers/gpt2.pdf \\
                    --question "What dataset was used?" \\
                    --strict
        """
    )

    parser.add_argument(
        "--paper",
        required=True,
        type=str,
        help="Path to research paper PDF",
    )

    parser.add_argument(
        "--question",
        required=True,
        type=str,
        help="Question to answer about the paper",
    )

    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Output file for JSON result (default: print to stdout)",
    )

    parser.add_argument(
        "--strict",
        action="store_true",
        default=True,
        help="Use strict mode (refuses unsupported claims). Default: enabled",
    )

    parser.add_argument(
        "--baseline",
        action="store_true",
        default=False,
        help="Use baseline mode (no refusal mechanism). Default: disabled",
    )

    parser.add_argument(
        "--threshold",
        type=float,
        default=0.5,
        help="Claim support threshold (0-1). Default: 0.5 (requires 50%% relevance)",
    )

    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Print detailed logs",
    )

    parser.add_argument(
        "--show-pages",
        action="store_true",
        default=True,
        help="Extract and show page numbers for citations. Default: enabled",
    )

    parser.add_argument(
        "--no-pages",
        action="store_true",
        help="Disable page number extraction",
    )

    parser.add_argument(
        "--follow-citations",
        action="store_true",
        help="Follow citation chains (search cited papers if primary doesn't answer)",
    )

    args = parser.parse_args()

    # Validate paper exists
    paper_path = Path(args.paper)
    if not paper_path.exists():
        print(f"❌ Error: Paper not found: {paper_path}", file=sys.stderr)
        sys.exit(1)

    if args.verbose:
        print(f"📄 Loading paper: {paper_path}")

    # Load paper
    try:
        loader = PaperLoader()
        paper = loader.process_paper(str(paper_path))
    except Exception as e:
        print(f"❌ Error loading paper: {e}", file=sys.stderr)
        sys.exit(1)

    if args.verbose:
        print(f"   Extracted {len(paper['passages'])} passages")
        print(f"   Paper title: {paper.get('title', 'Unknown')}")

    # Choose agent (strict or baseline)
    if args.baseline:
        from src.qa_agent import QAAgent
        agent = QAAgent()
        mode = "BASELINE (no refusal)"
        if args.verbose:
            print(f"🤖 Using {mode}")
    else:
        agent = StrictQAAgent(claim_support_threshold=args.threshold)
        mode = "STRICT (refuses unsupported claims)"
        if args.verbose:
            print(f"🤖 Using {mode}")
            print(f"   Support threshold: {args.threshold}")

    # Answer question
    if args.verbose:
        print(f"\n❓ Question: {args.question}\n")

    # Use citation chain QA if requested
    if args.follow_citations:
        chain_qa = CitationChainQA(str(paper_path))
        result = chain_qa.answer_question(
            question=args.question,
            search_all_papers=True
        )
        # Normalize format
        if result["status"].startswith("ANSWERED"):
            result = {
                "status": "ANSWERED",
                "answer": result["answer"],
                "citations": result.get("citations", []),
                "sources": result.get("sources", []),
            }
        else:
            result = {"status": "REFUSED", "answer": None}
    else:
        result = agent.answer_question(
            question=args.question,
            passages=paper["passages"],
            paper_title=paper.get("title", paper_path.stem),
        )

    # Format output
    if result.get("status") == "ANSWERED":
        print("✅ ANSWERED\n")
        print(result.get("answer", ""))

        if result.get("citations"):
            print(f"\n📚 Citations ({len(result['citations'])}):")

            # Try to extract page numbers if enabled
            if not args.no_pages:
                try:
                    page_extractor = PageExtractor(str(paper_path))
                    for i, cit in enumerate(result["citations"], 1):
                        page_num = page_extractor.find_citation_page(cit)
                        page_str = f" [Page {page_num}]" if page_num > 0 else ""
                        print(f"   {i}. {cit[:60]}{'...' if len(cit) > 60 else ''}{page_str}")
                    page_extractor.close()
                except Exception as e:
                    # Fallback if page extraction fails
                    if args.verbose:
                        print(f"   ⚠️ Page extraction failed: {e}")
                    for i, cit in enumerate(result["citations"], 1):
                        print(f"   {i}. {cit[:80]}{'...' if len(cit) > 80 else ''}")
            else:
                for i, cit in enumerate(result["citations"], 1):
                    print(f"   {i}. {cit[:80]}{'...' if len(cit) > 80 else ''}")

        # Show sources if from citation chains
        if result.get("sources") and len(result["sources"]) > 1:
            print(f"\n📄 Sources: {', '.join(result['sources'])}")

        if result.get("metrics"):
            print(f"\n📊 Metrics:")
            print(f"   Support rate: {result['metrics'].get('support_rate', 'N/A'):.1%}")
            print(f"   Claims verified: {result['metrics'].get('supported', 0)}/{result['metrics'].get('total_claims', 0)}")
            if result['metrics'].get('citations_verified'):
                print(f"   Citations verified: {result['metrics'].get('citations_verified', 0)}/{result['metrics'].get('citations_total', 0)}")

    elif result.get("status") == "REFUSED":
        print("❌ REFUSED\n")
        print(f"Reason: {result.get('reasoning', 'Unknown')}")

        if result.get("metrics"):
            print(f"\n📊 Why:")
            print(f"   Support rate: {result['metrics'].get('support_rate', 0):.1%}")
            print(f"   Claims supported: {result['metrics'].get('supported', 0)}/{result['metrics'].get('total_claims', 0)}")

    else:
        print(f"⚠️ ERROR\n")
        print(f"Status: {result.get('status', 'Unknown')}")
        print(f"Error: {result.get('error', 'No error message')}")

    # Save JSON if requested
    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, "w") as f:
            json.dump(result, f, indent=2, default=str)

        if args.verbose:
            print(f"\n💾 Saved to: {output_path}")

    # Exit with status
    sys.exit(0 if result.get("status") == "ANSWERED" else 1)


if __name__ == "__main__":
    main()
