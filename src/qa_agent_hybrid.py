"""Hybrid agent combining all optimizations (Option 5)."""

import subprocess
import json
import sys
from typing import Optional
from pathlib import Path

try:
    from semantic_retriever import SemanticRetriever
    HAS_SEMANTIC = True
except ImportError:
    HAS_SEMANTIC = False


class QAAgentHybrid:
    """Hybrid Q&A agent: Sentence chunking + Few-shot + Semantic retrieval + Multi-pass."""

    def __init__(self, model: str = "claude-3-5-sonnet-20241022"):
        self.model = model
        self.use_semantic = HAS_SEMANTIC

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
            raise RuntimeError("Claude CLI not found.")
        except subprocess.TimeoutExpired:
            raise RuntimeError("Claude CLI timeout (30s)")

    def select_best_passages(self, question: str, passages: list[dict], top_k: int = 5) -> list[dict]:
        """Select most relevant passages using semantic retrieval if available."""
        if not self.use_semantic or len(passages) <= top_k:
            return passages

        try:
            retriever = SemanticRetriever()
            retriever.index_passages(passages)
            return retriever.retrieve(question, top_k=top_k)
        except Exception as e:
            # Fall back to all passages if semantic retrieval fails
            return passages

    def answer_question_pass1(
        self,
        question: str,
        passages: list[dict],
        paper_title: str = "unknown",
    ) -> dict:
        """PASS 1: Hybrid answer generation with all optimizations."""

        # Step 1: Select best passages (semantic retrieval)
        best_passages = self.select_best_passages(question, passages, top_k=5)

        passages_text = "\n\n".join([
            f"Passage {i}: {p['text']}"
            for i, p in enumerate(best_passages, 1)
        ])

        # Few-shot examples
        few_shot = """
EXAMPLES - GOOD vs BAD CITATIONS:

❌ BAD (Fabricated):
Q: What is the architecture?
Bad: [Passage 2: "a revolutionary neural design"]
Issue: That EXACT text NOT in Passage 2 = FABRICATION

✅ GOOD (Verified):
Q: What is the architecture?
Good: [Passage 2: "a transformer-based architecture"]
Issue: That EXACT text IS in Passage 2 = VERIFIED

RULE: Only cite text that EXACTLY appears in passages. Word-for-word.
"""

        prompt = f"""You are a research Q&A assistant. Your ONLY job is to answer using text that EXACTLY appears in the passages.

{few_shot}

Paper: {paper_title}
Question: {question}

Passages:
{passages_text}

INSTRUCTIONS:

STEP 1 - EXTRACT EXACT TEXT:
Search passages for exact text that answers: "{question}"
For each relevant passage, quote EXACTLY (verbatim, no changes) the text that answers.
Format: Passage N: "EXACT QUOTE"
If NO passages contain exact text answering the question, output: GATE_FAIL

STEP 2 - BUILD ANSWER FROM EXTRACTION:
Answer using ONLY text extracted in Step 1.
Your answer must consist entirely of extracted passages.
Add minimal connective phrases only ("The paper", "Additionally").
All substantive claims must come directly from extracted text.

STEP 3 - VALIDATE EACH CITATION:
For EACH claim you wrote, verify the exact text exists in a passage.
Only include citations where the exact text is found word-for-word.
Remove any claims you cannot verify.

STEP 4 - OUTPUT FINAL ANSWER ONLY:
Do NOT show Steps 1-3 in your output.
Output ONLY the final answer with verified citations.
Every [Passage N: "TEXT"] citation must match the passage EXACTLY.
Never fabricate citations.

GATE CHECK:
If you found NO text in Step 1 answering the question, output:
"GATE_FAIL: Insufficient passages."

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
            "num_passages_retrieved": len(best_passages),
            "num_passages_total": len(passages),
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

        passages_text = "\n\n".join([
            f"Passage {i}: {p}"
            for i, p in enumerate(verified_passages, 1)
        ])

        prompt = f"""Your previous answer had fabricated citations.

You must revise using ONLY these verified passages:

{passages_text}

Question: {question}

IMPORTANT:
- Use ONLY the passages provided above
- Quote EXACTLY from these passages
- If you cannot answer using only these passages, say "Cannot revise - insufficient verified passages"
- Do NOT invent new citations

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
        Answer a question with full hybrid optimization.
        """
        # PASS 1: Initial answer with all optimizations
        result_pass1 = self.answer_question_pass1(question, passages, paper_title)
        answer_pass1 = result_pass1.get("answer", "")

        # If no verifier, return pass 1
        if verifier is None:
            return result_pass1

        # Extract and verify citations from pass 1
        from src.citation_extractor import CitationExtractor
        extractor = CitationExtractor()
        citations_pass1 = extractor.extract_citations_from_answer(answer_pass1)

        # Verify each citation
        full_text = " ".join([p.get("text", "") for p in passages])
        verified_passages = []
        verified_count = 0

        for citation in citations_pass1:
            verification = verifier.verify_citation(citation.claim_text, full_text)
            if verification.found_in_paper:
                verified_passages.append(citation.claim_text)
                verified_count += 1

        # If we have fabrications and some verified passages, try pass 2 correction
        if verified_passages and len(verified_passages) < len(citations_pass1):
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
            if verified_pass2 >= verified_count:
                result_pass2["verified_count_pass1"] = verified_count
                result_pass2["verified_count_pass2"] = verified_pass2
                result_pass2["total_citations_pass1"] = len(citations_pass1)
                result_pass2["total_citations_pass2"] = len(citations_pass2)
                result_pass2["improved"] = verified_pass2 > verified_count
                return result_pass2

        # Return pass 1
        result_pass1["verified_count"] = verified_count
        result_pass1["total_citations"] = len(citations_pass1)
        return result_pass1

    def answer_batch(
        self,
        qa_pairs: list[dict],
        papers: dict,
        verifier=None,
        output_file: Optional[str] = None,
    ) -> list[dict]:
        """Answer a batch of questions."""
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
