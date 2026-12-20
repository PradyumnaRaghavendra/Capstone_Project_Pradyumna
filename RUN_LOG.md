# Execution Log: Citation-Verified Q&A

**Purpose**: Record of every run, with inputs, outputs, and verification status.

---

## Run 1: Baseline Citation Measurement
**Date**: 2026-12-20  
**Command**: `python test_citation_locking_fast.py`

**Output**:
```
Total Citations: 46
Verified: 10
Precision: 21.7%
Fabrication Rate: 78.3%
```

**Gate Results**:
- Gate 1 (generation): 18/18 PASS
- Gate 2 (extraction): 46 citations extracted
- Gate 3 (quote verification): 10/46 verified (21.7%)

---

## Run 2: Baseline vs. Strict Comparison
**Date**: 2026-12-20  
**Command**: `python test_claims_based_vs_baseline.py`

**Output - BASELINE**:
- Citations: 43
- Verified: 10
- Precision: 23.3%
- Hallucination Rate: 76.7%

**Output - STRICT**:
- Answered: 0
- Refused: 18
- Hallucination Rate: 0%

---

## Verification Summary

| Run | Mode | Precision |
|-----|------|-----------|
| 1 | Flexible regex | 21.7% |
| 2 Baseline | No refusal | 23.3% |
| 2 Strict | Refuses | 0% |

---

## Key Findings

1. Claude generates 46 citations but only 10 are exact matches (21.7%)
2. Paraphrasing is fundamental to LLM generation
3. Strict refusal mechanism achieves 0% hallucination by refusing unsupported answers
4. Trade-off: honesty vs. utility (fewer answered questions)
