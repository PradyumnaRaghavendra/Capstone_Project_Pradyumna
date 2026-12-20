# AI Instructions: Citation-Verified Q&A System

**Purpose:** Answer questions about research papers by extracting exact quotes and verifying them against source text. Refuse answers that lack support.

---

## Executive Summary

This system answers factual questions about research papers using a two-stage verification pipeline:
1. **Generation**: Claude generates an answer with citations in format `Passage N: "EXACT QUOTE"`
2. **Verification**: Code verifies each citation exists in the paper AND semantically supports the claim
3. **Refusal**: If verification fails, the system refuses to answer rather than output hallucinated claims

**Goal**: Measure and eliminate hallucinated citations in AI-generated answers to research questions.

---

## Required Reads

Before running this system:
- `src/citation_extractor.py` - How citations are parsed from Claude's response
- `src/claim_verifier.py` - How claims are verified against supporting quotes
- `src/verifier.py` - How exact substring matching works
- `README.md` - Validation strategy and measurement results

---

## Phase Gates

Each phase has success/failure criteria:

### Gate 1: Answer Generation
- **Input**: Question + paper passages
- **Process**: Claude generates answer with citations
- **Success**: Answer contains at least one citation in format `Passage N: "text"`
- **Failure**: No citations found → GATE_FAIL (insufficient passages)
- **Action if fail**: Stop; return "Cannot answer this question from provided passages"

### Gate 2: Citation Extraction
- **Input**: Claude's answer text
- **Process**: Extract all citations using regex pattern
- **Success**: ≥1 citation extracted
- **Failure**: No citations extracted → GATE_FAIL (answer has no verifiable claims)
- **Action if fail**: Refuse answer; return "No verifiable citations found"

### Gate 3: Quote Verification
- **Input**: Each extracted citation
- **Process**: Search for exact substring match (with whitespace normalization) in paper text
- **Success**: Citation found in paper (exact or near-exact match)
- **Failure**: Citation not found → Mark as hallucinated
- **Action if fail**: Count as fabrication; don't include in final answer

### Gate 4: Claim Support Verification
- **Input**: Claim + supporting quote
- **Process**: Calculate semantic relevance between claim and quote (0-1 score)
- **Success**: Relevance score ≥ 0.5
- **Failure**: Relevance < 0.5 → Claim not sufficiently supported
- **Action if fail**: REFUSE answer; return "Claims not supported by provided passages"

### Gate 5: Final Answer Validation
- **Input**: All verified claims
- **Process**: Check if ALL claims passed Gates 3 & 4
- **Success**: 100% of claims verified AND supported
- **Failure**: Any claim failed verification or support check
- **Action if fail**: REFUSE entire answer; don't output partial answer with hallucinations

---

## Primary Stored Tools

**Stored scripts** (read before running):
1. `src/qa_agent.py` - Baseline Q&A (no refusal)
2. `src/qa_agent_strict.py` - Strict Q&A (refuses unsupported claims)
3. `src/citation_extractor.py` - Citation parsing
4. `src/claim_verifier.py` - Semantic relevance checking
5. `src/verifier.py` - Exact-match quote verification

**External tools:**
- Claude (via `claude -p` CLI, no API key)
- PyMuPDF (for PDF text extraction)
- Python difflib (for whitespace-normalized matching)

---

## Workflow

**Standard Q&A Flow:**

```
Question + Papers
    ↓
[Gate 1] Claude generates answer + cites passages
    ↓
[Gate 2] Extract citations from answer
    ↓
[Gate 3] Verify each citation exists in paper (exact match)
    ↓
[Gate 4] Verify each claim is supported by its quote (relevance ≥ 0.5)
    ↓
[Gate 5] Check ALL claims passed verification
    ├─ YES → Output answer with verified citations
    └─ NO → REFUSE answer entirely
```

**Code entry point:**
```python
from src.qa_agent_strict import StrictQAAgent
agent = StrictQAAgent(claim_support_threshold=0.5)
result = agent.answer_question(
    question="Your question here",
    passages=loaded_passages,
    paper_title="Paper Name"
)
# result["status"] = "ANSWERED" or "REFUSED"
# result["answer"] = answer text (or None if refused)
# result["metrics"] = verification scores
```

---

## Output Contract

**On Success (status = "ANSWERED"):**
```json
{
  "status": "ANSWERED",
  "answer": "The main innovation is the Transformer...",
  "citations": ["We propose a new simple network architecture...", "..."],
  "metrics": {
    "support_rate": 1.0,
    "average_relevance": 0.87,
    "total_claims": 3,
    "supported": 3,
    "citations_verified": 3
  }
}
```

**On Refusal (status = "REFUSED"):**
```json
{
  "status": "REFUSED",
  "answer": null,
  "reasoning": "Claims not sufficiently supported by passages",
  "metrics": {
    "support_rate": 0.33,
    "total_claims": 3,
    "supported": 1
  }
}
```

---

## Verification Checks

Before accepting output, verify:

1. **Gate completeness**: All 5 gates executed? Check result["metrics"]
2. **Citation existence**: Does each citation appear in paper? Use `verifier.py`
3. **Claim support**: Does quote support claim? Use `claim_verifier.py`
4. **Refusal reason**: If refused, is reason documented? Check result["reasoning"]
5. **No hallucinations**: Does output contain ONLY verified citations? Check result["status"]

**Command to verify a run:**
```bash
python test_claims_based_vs_baseline.py 2>&1 | grep "Precision\|Hallucination"
```

Expected: Strict system shows 0% hallucination (refuses unsupported answers).

---

## Logging Rules

**Log every run** to `RUN_LOG.md`:

```markdown
## Run [timestamp]

**Input:**
- Question: [Q]
- Paper: [title]
- Passages: [N]

**Output:**
- Status: ANSWERED / REFUSED
- Citations: [N verified] / [N total]
- Support rate: [%]

**Gate results:**
- Gate 1 (generation): PASS / FAIL
- Gate 2 (extraction): PASS / FAIL
- Gate 3 (quote verification): [N/N verified]
- Gate 4 (claim support): [relevance scores]
- Gate 5 (final validation): PASS / FAIL

**Notable:** [anything unusual]
```

---

## Stop Conditions

**Stop processing** (return error) if:

1. Question is unanswerable from provided passages → GATE_FAIL
2. Claude generates answer but provides no citations → Return empty citations
3. Any citation cannot be found in paper → Mark as hallucination (don't output)
4. Any claim has relevance score < 0.5 → Refuse entire answer
5. Claude times out (>30s) → Return timeout error
6. PDF parsing fails (corrupted text) → Return parsing error

**In all cases**: Prefer "REFUSED" to fabricating an answer.

---

## Success Criteria

A successful run demonstrates:
- ✅ Questions answered ONLY when fully supported
- ✅ Citations verified against actual paper text
- ✅ Claims semantically supported by quotes
- ✅ Refusals recorded with reason
- ✅ No hallucinated citations in output
- ✅ Metrics showing 0% hallucination in answered questions
