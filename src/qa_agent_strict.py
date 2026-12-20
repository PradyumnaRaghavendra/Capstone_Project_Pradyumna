"""Strict Q&A agent that refuses to answer unless all claims are supported by citations."""

import subprocess
import json
from pathlib import Path

from src.claim_extractor import ClaimExtractor
from src.claim_verifier import ClaimVerifier
from src.citation_extractor import CitationExtractor
from src.verifier import CitationVerifier


class StrictQAAgent:
    """Q&A agent that refuses unsupported answers (claims-based approach)."""

    def __init__(self, claim_support_threshold: float = 0.5):
        """
        Args:
            claim_support_threshold: Min relevance score for claim to be considered supported.
        """
        self.claim_extractor = ClaimExtractor()
        self.claim_verifier = ClaimVerifier(min_relevance=claim_support_threshold)
        self.citation_extractor = CitationExtractor()
        self.citation_verifier = CitationVerifier()

    def answer_question(self, question: str, passages: list[dict],
                       paper_title: str = "Unknown") -> dict:
        """
        Answer a question, but REFUSE if any claims lack support.

        Returns dict with:
        - status: "ANSWERED" or "REFUSED"
        - answer: The answer (or None if refused)
        - reasoning: Why refused (if applicable)
        - claims: List of claims and their verification status
        - metrics: Support rate, etc.
        """
        # Step 1: Get initial answer from Claude
        passages_text = "\n\n".join([
            f"Passage {i}: {p['text']}"
            for i, p in enumerate(passages, 1)
        ])

        prompt = f"""You are a research Q&A assistant.

Paper: {paper_title}
Question: {question}

Passages:
{passages_text}

EXTRACTION + VALIDATION METHOD:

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
            result = subprocess.run(
                ["claude", "-p"],
                input=prompt,
                capture_output=True,
                text=True,
                timeout=30,
            )

            if result.returncode != 0:
                return {
                    "status": "ERROR",
                    "answer": None,
                    "error": result.stderr or "Claude CLI failed",
                    "claims": [],
                    "metrics": {},
                }

            answer_text = result.stdout.strip()

            # Check for gate failure
            if "GATE_FAIL" in answer_text:
                return {
                    "status": "REFUSED",
                    "answer": None,
                    "reasoning": "Insufficient passages in paper to answer question",
                    "claims": [],
                    "metrics": {},
                }

        except subprocess.TimeoutExpired:
            return {
                "status": "ERROR",
                "answer": None,
                "error": "Claude CLI timeout (30s)",
                "claims": [],
                "metrics": {},
            }

        # Step 2: Extract citations from answer
        citation_objs = self.citation_extractor.extract_citations_from_answer(answer_text)

        if not citation_objs:
            return {
                "status": "REFUSED",
                "answer": None,
                "reasoning": "No citations found in answer (all claims unsupported)",
                "claims": [],
                "metrics": {},
            }

        # Step 3: Extract claims from answer
        claims = self.claim_extractor.extract_claims_from_answer(answer_text)

        if not claims:
            return {
                "status": "REFUSED",
                "answer": None,
                "reasoning": "No verifiable claims extracted from answer",
                "claims": [],
                "metrics": {},
            }

        # Step 4: Verify each claim against its supporting quote
        claim_quote_pairs = [(c.claim_text, c.supporting_quote) for c in claims]
        claim_verification = self.claim_verifier.verify_multiple_claims(claim_quote_pairs)

        # Step 5: REFUSE if not all claims are supported
        if not claim_verification["all_supported"]:
            unsupported = [
                r for r in claim_verification["results"]
                if not r["is_supported"]
            ]

            return {
                "status": "REFUSED",
                "answer": None,
                "reasoning": f"Claims not sufficiently supported: {len(unsupported)}/{len(claims)} claims lack support",
                "claims": claim_verification["results"],
                "metrics": {
                    "support_rate": claim_verification["support_rate"],
                    "average_relevance": claim_verification["average_relevance"],
                    "total_claims": claim_verification["total_claims"],
                    "supported": claim_verification["supported_count"],
                },
            }

        # Step 6: Verify citations exist in paper
        full_text = " ".join([p["text"] for p in passages])

        verified_count = 0
        for citation_obj in citation_objs:
            verification = self.citation_verifier.verify_citation(
                citation_obj.claim_text,
                full_text
            )
            if verification.found_in_paper:
                verified_count += 1

        # All checks passed - return answer
        return {
            "status": "ANSWERED",
            "answer": answer_text,
            "reasoning": "All claims verified and supported",
            "claims": claim_verification["results"],
            "citations": [c.claim_text for c in citation_objs],
            "citations_verified": verified_count,
            "metrics": {
                "support_rate": claim_verification["support_rate"],
                "average_relevance": claim_verification["average_relevance"],
                "total_claims": claim_verification["total_claims"],
                "supported": claim_verification["supported_count"],
                "citations_total": len(citation_objs),
                "citations_verified": verified_count,
            },
        }
