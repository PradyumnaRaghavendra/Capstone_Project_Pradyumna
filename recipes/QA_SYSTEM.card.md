# QA_SYSTEM.card.md — Human-Facing System Card

## Purpose

A Claude-powered Q&A system for research papers that explicitly traces answers to paper text and verifies that citations are not hallucinated. The system is intended to help readers navigate papers, with the assurance that claims can be checked against the source.

---

## What This System Can Verify

✅ **Citation existence**: If the system says a phrase appears in the paper, we can verify it via substring match.  
✅ **Claim traceability**: Every factual claim can be matched to a passage in the paper.  
✅ **Fabrication detection**: If the system invents a citation (claims something that isn't in the paper), the verification harness catches it.  
✅ **Passage relevance**: Whether retrieved passages actually contain information related to the question.  

---

## What This System Cannot Verify

❌ **Factual correctness**: If the paper contains false claims with valid citations, the system reproduces them faithfully.  
❌ **Semantic relevance**: The system verifies citations exist, not whether they actually support the claim (requires human judgment).  
❌ **Multi-document synthesis**: Answers single-paper questions, not cross-paper reasoning.  
❌ **Real-time accuracy**: Test set is static; papers updated or retracted after test time are not reflected.  
❌ **Implicit reasoning**: If a claim requires connecting multiple disparate passages, the system may miss it.  
❌ **Context degradation**: Chunk-based retrieval may miss context if question spans many sections.  

---

## Dependencies

**Software**:
- Python 3.10+
- Claude Code (via Northeastern account, no API key)

**Data**:
- Research papers (PDF or text format)
- Test cases with known-answer Q&A pairs

**External**:
- Claude 3+ for answer generation
- Embedding model for passage retrieval (optional; keyword search also works)

---

## Running This System

### Basic Usage

```bash
# Single question on one paper
python src/qa_agent.py --paper data/papers/example.pdf --question "What is the main contribution?"

# Batch processing
python tests/test_qa_system.py --dataset data/test_cases/benchmark.json --output reports/results.json

# Verify all citations in results
python tests/verify_citations.py --results reports/results.json --papers data/papers/
```

### Full Validation Suite

```bash
# 1. Run benchmark tests (60 known-answer questions)
python tests/test_qa_system.py --dataset data/test_cases/benchmark.json --output reports/benchmark_results.json

# 2. Verify every citation
python tests/verify_citations.py --results reports/benchmark_results.json --papers data/papers/ --output reports/citation_audit.json

# 3. Try to make it fabricate (break attempts)
python tests/test_fabrication_attempts.py --papers data/papers/ --output reports/break_attempts.json

# 4. Compare against baseline (keyword search)
python tests/compare_baselines.py --dataset data/test_cases/benchmark.json --output reports/baseline_comparison.json

# 5. Full audit (runs all of the above)
python tests/full_audit.py --papers data/papers/ --dataset data/test_cases/benchmark.json --output reports/
```

---

## Failure Modes & Mitigations

### Failure Mode 1: **Paraphrased Passages (Incorrect Citation)**

**What happens**: User asks about a concept (e.g., "What is the attention mechanism?"). The paper contains a detailed explanation, but the system rephrases it and cites an adjacent sentence that doesn't quite match.

**Example**:
- Paper says: "Attention is computed as the softmax of query-key dot products."
- System answer: "Attention is a weighting scheme based on query-key similarity. [Passage 3: '...is computed as the softmax...']"
- Verification: The claim "weighting scheme based on query-key similarity" is a paraphrase, not a direct quote. Substring match fails.

**Detection**: Verification harness flags discrepancies between claim text and supporting passage text.

**Mitigation**:
1. Require direct quotes in citations (not paraphrases).
2. Use embedding-based retrieval to find the most relevant passage, not keyword match.
3. Manual review of edge cases (paraphrase is acceptable if human confirms the semantic match).

**Test case**: `data/test_cases/benchmark.json` includes paraphrased questions to trigger this.

---

### Failure Mode 2: **Out-of-Scope Questions (False Confidence)**

**What happens**: User asks about a topic the paper doesn't cover (e.g., "What does the paper say about deployment?" when the paper is purely theoretical). The system, unable to find supporting passages, generates a plausible-sounding answer anyway.

**Example**:
- Paper: "Attention Is All You Need" (transformer architecture, 2017)
- Question: "How did this impact industry production systems?"
- System answer: "The paper demonstrates successful deployment..." [cites a passage about experimental results, misinterpreting as deployment]
- Verification: Question is out-of-scope; citations don't actually support the claim.

**Detection**: 
- Gate 1 in QA_RECIPE.md should catch insufficient passages.
- Verification harness identifies when cited passages don't match the claim.

**Mitigation**:
1. Explicit gate: "Does this paper address the question?" before answering.
2. If no: Output "This paper does not address [topic]. It discusses [X, Y, Z]."
3. Test case: `data/test_cases/benchmark.json` includes out-of-scope questions.

---

### Failure Mode 3: **Contract Violation (Fabricated Citation)**

**What happens**: The system generates an answer and cites a passage that doesn't exist in the paper, or cites a passage with text the system then changes in the answer.

**Example**:
- Paper contains: "We use 8 attention heads."
- System answer: "The paper uses 16 attention heads. [Passage 7: '...we use...heads']"
- Verification: Substring search for "16" in Passage 7 fails. FABRICATION DETECTED.

**Detection**: Verification harness does exact substring match of cited text against paper source. If not found, marks as FABRICATION.

**Mitigation**:
1. QA_RECIPE.md Gate 2 (Citation Availability) prevents this during generation.
2. Verification is the final check; if reached here, the system failed its own gate.
3. If fabrication detected: Mark run as failed, adjust confidence score, flag for human review.

**Impact**: This is the core failure the system is designed to catch. Any fabrication caps the run score.

---

### Failure Mode 4: **Drift (Outdated Test Set / System Update)**

**What happens**: The system works well on a frozen test set, but when papers or questions change slightly, the system's performance degrades.

**Scenario A (Paper drift)**:
- Test set built on 2024 version of a paper.
- Paper gets updated/retracted/reorganized.
- System trained/calibrated on old version; new version has different section structure.
- System can't find passages it previously cited.

**Scenario B (Question drift)**:
- Test set has 60 questions from September 2026.
- In December 2026, we add 20 new questions on the same papers.
- System's accuracy on new questions diverges from original benchmark.

**Detection**:
- Re-run full benchmark quarterly or after any system change.
- Compare precision/recall/fabrication rate against baseline.
- If any metric drops >5%, investigate.

**Mitigation**:
1. Keep test set immutable (version control in git).
2. Record baseline metrics at project start.
3. Quarterly re-validation runs; log results in RUN_LOG.md.
4. If drift detected, debug root cause before accepting new version.

**Test case**: `tests/test_drift.py` (future) will re-run benchmark quarterly to track drift.

---

### Failure Mode 5: **Multi-Part Claims Without Full Tracing**

**What happens**: User asks a question with multiple sub-parts (e.g., "Explain X, Y, and Z"). The system answers all three but only cites passages for X and Y, missing Z.

**Example**:
- Question: "What are the key innovations in attention, training, and evaluation?"
- System answer: "[Cited] Attention is computed as... [Cited] Training uses..." [Not cited] "Evaluation shows state-of-the-art results."
- Verification: One claim lacks citation.

**Detection**: Citation extraction identifies claims with no corresponding passage.

**Mitigation**:
1. QA_RECIPE.md Gate 3 (Fabrication Check) requires all claims to be cited.
2. Test cases explicitly include multi-part questions (`data/test_cases/benchmark.json`).
3. If a claim can't be cited, it must be removed or moved to "What the paper doesn't say" section.

---

### Failure Mode 6: **Passage Retrieval Failure (Information Not Found)**

**What happens**: The question is answerable from the paper, but the retrieval step (keyword search or embedding-based) fails to return relevant passages. Result: system can't generate an answer (Gate 1 fails).

**Example**:
- Question: "What is the attention mechanism?"
- Paper discusses it, but under a different name ("query-key interaction").
- Keyword search for "attention" in the paper finds no passages because that exact term isn't in those sections.
- System outputs: "GATE_FAIL: Insufficient passages."

**Detection**: Gate 1 failure rate; track how many questions fail retrieval.

**Mitigation**:
1. Use embedding-based retrieval (more flexible) instead of keyword search.
2. If using keyword search, include synonyms and variations.
3. Test case: Include questions with terminology variations in benchmark.

---

## What This System Knows at Runtime

- The user's question
- The paper text (provided as passages)
- The passages provided by the retrieval step
- The citation format used in the paper

## What This System Does NOT Know

- **Ground truth**: Whether the paper itself is factually correct.
- **Future changes**: If the paper is updated, the system isn't auto-notified.
- **Context outside the paper**: Current world knowledge, real-time events, the paper's impact on the field.
- **User intent**: Whether the user is reading the paper for research, homework, or entertainment.

---

## Verification Checklist (Run Before Deploy)

- [ ] All 60 benchmark questions have known-answer ground truth.
- [ ] Verification harness runs and reports precision/recall.
- [ ] Fabrication rate is <10% (or documented as acceptable for this use case).
- [ ] Baseline comparison shows improvement over keyword search.
- [ ] Break-attempt tests (paraphrase, out-of-scope, multi-part) all logged.
- [ ] RUN_LOG.md updated with latest run results.
- [ ] No PII or private data in test set.
- [ ] System recovers gracefully from failures (doesn't crash, outputs GATE_FAIL or error message).

---

## Commands for Each Failure Mode

### Test Paraphrased Passages
```bash
python tests/test_qa_system.py --dataset data/test_cases/benchmark.json \
  --filter-by-type paraphrase --output reports/paraphrase_test.json
```

### Test Out-of-Scope Questions
```bash
python tests/test_qa_system.py --dataset data/test_cases/benchmark.json \
  --filter-by-type out_of_scope --output reports/out_of_scope_test.json
```

### Test for Fabrications
```bash
python tests/test_fabrication_attempts.py --papers data/papers/ \
  --output reports/fabrication_audit.json
```

### Check for Drift
```bash
python tests/full_audit.py --papers data/papers/ --dataset data/test_cases/benchmark.json \
  --output reports/drift_check_$(date +%Y%m%d).json
```

---

## Owner / Contact

Pradyumna Raghavendra (raghavendra.p@northeastern.edu)

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 0.1 | 2026-12-20 | Initial card; 6 failure modes identified |
| (evolving) | | Updated after validation runs |

---

## References

- QA_RECIPE.md — AI instructions for Claude
- README.md — Full validation strategy and metrics
- RUN_LOG.md — Execution records and test results
- FRICTIONAL.md — Dated work log and decisions
