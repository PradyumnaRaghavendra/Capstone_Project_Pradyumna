"""Q&A agent that uses Claude to answer questions with citations."""

import subprocess
import json
import sys
from typing import Optional
from pathlib import Path


class QAAgent:
    """Claude-powered Q&A agent with explicit citation tracking."""

    def __init__(self, model: str = "claude-3-5-sonnet-20241022"):
        self.model = model

    def call_claude(self, prompt: str) -> str:
        """
        Call Claude via CLI (no API key needed, uses Northeastern account).

        Args:
            prompt: The prompt to send to Claude

        Returns:
            Claude's response text
        """
        try:
            result = subprocess.run(
                ["claude", "-p", prompt],
                capture_output=True,
                text=True,
                timeout=30,
            )
            if result.returncode != 0:
                raise RuntimeError(f"Claude CLI error: {result.stderr}")
            return result.stdout.strip()
        except FileNotFoundError:
            raise RuntimeError(
                "Claude CLI not found. Install it or ensure it's in PATH. "
                "See: https://claude.com/claude-code"
            )
        except subprocess.TimeoutExpired:
            raise RuntimeError("Claude CLI timeout (30s)")

    def answer_question(
        self,
        question: str,
        passages: list[dict],
        paper_title: str = "unknown",
        max_tokens: int = 1000,
    ) -> dict:
        """
        Answer a question using provided passages.

        Args:
            question: User's question
            passages: List of dicts with 'id' and 'text' keys
            paper_title: Name of the paper for context
            max_tokens: Max tokens for Claude response

        Returns:
            Dict with answer, citations, and metadata
        """
        passages_text = "\n\n".join([
            f"Passage {i}: {p['text']}"
            for i, p in enumerate(passages, 1)
        ])

        prompt = f"""You are a research Q&A assistant. Answer the question based on the provided passages.

Paper: {paper_title}
Question: {question}

Passages:
{passages_text}

Instructions:
1. Answer the question clearly and factually.
2. For every claim, cite the passage that supports it using [Passage N: "quoted text"] format.
3. If the passages don't contain enough information, say "GATE_FAIL: Insufficient passages."
4. At the end, provide a structured citation table in JSON format.

Answer:"""

        try:
            response = self.call_claude(prompt)
        except RuntimeError as e:
            return {
                "error": str(e),
                "question": question,
                "answer": None,
                "citations": [],
            }

        return {
            "question": question,
            "answer": response,
            "paper": paper_title,
            "num_passages": len(passages),
            "raw_response": response,
        }

    def answer_batch(
        self,
        qa_pairs: list[dict],
        papers: dict,
        output_file: Optional[str] = None,
    ) -> list[dict]:
        """
        Answer a batch of questions.

        Args:
            qa_pairs: List of dicts with 'question' and 'paper_id'
            papers: Dict mapping paper_id to loaded paper with passages
            output_file: Optional file to save results

        Returns:
            List of answer dicts
        """
        results = []

        for i, qa_pair in enumerate(qa_pairs, 1):
            question = qa_pair.get("question", "")
            paper_id = qa_pair.get("paper_id", "")
            paper = papers.get(paper_id, {})
            passages = paper.get("passages", [])

            if not passages:
                results.append({
                    "error": f"No passages for paper {paper_id}",
                    "question": question,
                })
                continue

            print(f"[{i}/{len(qa_pairs)}] Answering: {question[:60]}...")
            result = self.answer_question(
                question=question,
                passages=passages,
                paper_title=paper.get("title", paper_id),
            )
            results.append(result)

        if output_file:
            Path(output_file).parent.mkdir(parents=True, exist_ok=True)
            with open(output_file, "w") as f:
                json.dump(results, f, indent=2)

        return results


def main():
    """CLI interface for Q&A agent."""
    import argparse

    parser = argparse.ArgumentParser(description="Q&A agent for research papers")
    parser.add_argument("--question", required=True, help="Question to answer")
    parser.add_argument("--paper", required=True, help="Path to paper PDF")
    parser.add_argument("--output", help="Output file for results")

    args = parser.parse_args()

    from paper_loader import PaperLoader

    loader = PaperLoader()
    paper = loader.process_paper(args.paper)

    agent = QAAgent()
    result = agent.answer_question(
        question=args.question,
        passages=paper["passages"],
        paper_title=paper["title"],
    )

    print("\n=== Answer ===")
    print(result.get("answer", "No answer"))

    if args.output:
        with open(args.output, "w") as f:
            json.dump(result, f, indent=2)
        print(f"\nResults saved to {args.output}")


if __name__ == "__main__":
    main()
