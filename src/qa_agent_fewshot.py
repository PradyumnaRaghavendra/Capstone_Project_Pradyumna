"""Q&A agent with few-shot prompting examples (Option 2)."""

import subprocess
import json
import sys
from typing import Optional
from pathlib import Path


class QAAgentFewShot:
    """Claude-powered Q&A agent with few-shot examples."""

    def __init__(self, model: str = "claude-3-5-sonnet-20241022"):
        self.model = model

    def call_claude(self, prompt: str) -> str:
        """Call Claude via CLI."""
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
        Answer a question using provided passages with few-shot examples.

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

        # Few-shot examples showing good and bad citations
        few_shot_examples = """
EXAMPLES OF GOOD vs BAD CITATIONS:

❌ BAD (Fabricated - text NOT in passages):
Q: What architecture does the paper propose?
Bad Answer: The paper proposes [Passage 2: "a revolutionary neural design that transforms how we think about deep learning"]
Issue: That exact text does NOT appear in Passage 2. This is FABRICATION.

✅ GOOD (Verified - text IS in passages):
Q: What architecture does the paper propose?
Good Answer: The paper proposes [Passage 2: "a transformer-based architecture"]
Issue: That exact text DOES appear in Passage 2. This is VERIFIED.

❌ BAD (Paraphrased - sounds right but doesn't match):
Q: What is attention?
Bad Answer: [Passage 5: "a mechanism for focusing on important information"]
Issue: Passage 5 says "focusing on relevant parts" not "important information". Similar meaning, but NOT the exact text.

✅ GOOD (Exact match):
Q: What is attention?
Good Answer: [Passage 5: "focusing on relevant parts of the input"]
Issue: This matches Passage 5 EXACTLY. This is VERIFIED.

KEY RULE: Only cite text that EXACTLY appears in the passage, word-for-word.
If you must paraphrase, do NOT put it in quotes or cite a passage.
If you're unsure the exact text exists, don't cite it.
"""

        prompt = f"""You are a research Q&A assistant for citation extraction.

{few_shot_examples}

Paper: {paper_title}
Question: {question}

Passages:
{passages_text}

EXTRACTION + VERIFICATION METHOD:

STEP 1 - EXTRACT EXACT TEXT:
Search passages for exact text that answers: "{question}"
For each relevant passage, quote EXACTLY (verbatim, no paraphrasing) the text that answers.
Format: Passage N: "EXACT QUOTE"
Only include passages where you find exact text answering the question.
If NO passages contain text answering the question, skip to GATE_FAIL.

STEP 2 - BUILD ANSWER FROM EXTRACTION:
Answer using ONLY text extracted in Step 1.
Your answer must consist entirely of extracted passages.
Add minimal connective phrases only (like "The paper", "Additionally").
All substantive claims must come directly from extracted text.

STEP 3 - VALIDATE EACH CITATION (INTERNAL ONLY):
For EACH claim you wrote, verify the exact text exists in a passage.
Only include citations where the exact text is found.
Remove any claims you cannot verify with exact passage text.

STEP 4 - OUTPUT FINAL ANSWER ONLY:
Do NOT show Steps 1-3 in your output.
Output ONLY the final answer with verified citations.
Every [Passage N: "TEXT"] citation must be verified against actual passage text.
Never include citations for text not in the passages.

GATE CHECK:
If you found NO text in Step 1 answering the question, output:
"GATE_FAIL: Insufficient passages. The provided passages do not contain text directly answering this question."
Do not attempt to answer if you cannot extract relevant passages.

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
