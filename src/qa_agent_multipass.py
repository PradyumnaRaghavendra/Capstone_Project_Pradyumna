"""Q&A agent with multi-pass validation & correction (Option 3)."""

import subprocess
import json
import sys
from typing import Optional
from pathlib import Path


class QAAgentMultiPass:
    """Claude-powered Q&A agent with multi-pass validation and correction."""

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

    def answer_question_pass1(
        self,
        question: str,
        passages: list[dict],
        paper_title: str = "unknown",
    ) -> dict:
        """PASS 1: Initial answer generation (V3 extraction-first method)."""
        passages_text = "\n\n".join([
            f"Passage {i}: {p['text']}"
            for i, p in enumerate(passages, 1)
        ])

        prompt = f"""You are a research Q&A assistant.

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
            "pass": 1,
        }

    def answer_question_pass2(
        self,
        question: str,
        passages: list[dict],
        paper_title: str,
        verified_passages: list[str],
    ) -> dict:
        """PASS 2: Correction pass using ONLY verified passages."""

        # Build passages text with ONLY verified passages
        passages_text = "\n\n".join([
            f"Passage {i}: {p}"
            for i, p in enumerate(verified_passages, 1)
        ])

        prompt = f"""You are a research Q&A assistant.

CRITICAL: Your previous answer had fabricated citations (citations to text that doesn't actually appear in passages).

You must now revise using ONLY these verified passages (the only citations we could confirm exist):

{passages_text}

Question: {question}

IMPORTANT:
- Use ONLY the passages provided above
- Quote EXACTLY from these passages
- If you cannot answer using only these passages, say "Cannot revise - insufficient verified passages"
- Do NOT invent new citations
- Do NOT use information not in the passages above

Revised Answer:"""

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
            "num_passages": len(verified_passages),
            "pass": 2,
        }

    def answer_question(
        self,
        question: str,
        passages: list[dict],
        paper_title: str = "unknown",
        verifier=None,
    ) -> dict:
        """
        Answer a question with multi-pass validation and correction.

        Args:
            question: User's question
            passages: List of dicts with 'id' and 'text' keys
            paper_title: Name of the paper for context
            verifier: CitationVerifier instance for checking citations

        Returns:
            Dict with answer, citations, and verification results
        """
        # PASS 1: Initial answer
        result_pass1 = self.answer_question_pass1(question, passages, paper_title)
        answer_pass1 = result_pass1.get("answer", "")

        # If we don't have a verifier, just return pass 1
        if verifier is None:
            return result_pass1

        # Extract citations from pass 1
        from src.citation_extractor import CitationExtractor
        extractor = CitationExtractor()
        citations_pass1 = extractor.extract_citations_from_answer(answer_pass1)

        # Verify each citation
        full_text = " ".join([p.get("text", "") for p in passages])
        verified_passages = []

        for citation in citations_pass1:
            verification = verifier.verify_citation(citation.claim_text, full_text)
            if verification.found_in_paper:
                verified_passages.append(citation.claim_text)

        # If we verified some citations, try pass 2 correction
        if verified_passages and len(verified_passages) < len(citations_pass1):
            # We have some fabrications and some verified passages - try to fix
            result_pass2 = self.answer_question_pass2(
                question,
                passages,
                paper_title,
                verified_passages,
            )
            answer_pass2 = result_pass2.get("answer", "")

            # Verify pass 2
            citations_pass2 = extractor.extract_citations_from_answer(answer_pass2)
            verified_pass2 = sum(
                1 for c in citations_pass2
                if verifier.verify_citation(c.claim_text, full_text).found_in_paper
            )

            # Return whichever pass is better
            if verified_pass2 >= len([c for c in citations_pass1 if verifier.verify_citation(c.claim_text, full_text).found_in_paper]):
                # Pass 2 is better or equal
                result_pass2["verified_count_pass1"] = len([c for c in citations_pass1 if verifier.verify_citation(c.claim_text, full_text).found_in_paper])
                result_pass2["verified_count_pass2"] = verified_pass2
                result_pass2["total_citations_pass1"] = len(citations_pass1)
                result_pass2["total_citations_pass2"] = len(citations_pass2)
                return result_pass2

        # Return pass 1 (either because all were correct or no verified passages to correct with)
        result_pass1["verified_count"] = len([c for c in citations_pass1 if verifier.verify_citation(c.claim_text, full_text).found_in_paper])
        result_pass1["total_citations"] = len(citations_pass1)
        return result_pass1

    def answer_batch(
        self,
        qa_pairs: list[dict],
        papers: dict,
        verifier=None,
        output_file: Optional[str] = None,
    ) -> list[dict]:
        """
        Answer a batch of questions with multi-pass validation.

        Args:
            qa_pairs: List of dicts with 'question' and 'paper_id'
            papers: Dict mapping paper_id to loaded paper with passages
            verifier: CitationVerifier instance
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
                verifier=verifier,
            )
            results.append(result)

        if output_file:
            Path(output_file).parent.mkdir(parents=True, exist_ok=True)
            with open(output_file, "w") as f:
                json.dump(results, f, indent=2)

        return results
