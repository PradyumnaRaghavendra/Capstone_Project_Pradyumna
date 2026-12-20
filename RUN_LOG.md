# RUN_LOG.md — Execution Records & Test Results

This file records every run of the Q&A system, test suite, and validation checks.

---

## Latest Run: 2026-12-20 (Initial Setup)

**Status**: Setup only; no tests run yet.  
**Date**: 2026-12-20T10:00:00Z  
**Command**:
```bash
# Project initialization
mkdir -p /Users/pradyumna/brutalist-qa-final-project
cd /Users/pradyumna/brutalist-qa-final-project
git init
```

**Output**:
```
Initialized empty Git repository in /Users/pradyumna/brutalist-qa-final-project/.git/
```

**Result**: ✅ Repository initialized, documentation in place, code not yet implemented.

**Next**: Implement core modules (paper loader, citation extractor, Q&A agent).

---

## Planned Runs (Future)

### Run 2: Paper Loader Test
**Expected**: 2026-12-21  
**Command**: `python -m pytest tests/test_paper_loader.py -v`  
**Success Criteria**:
- Loads PDF files without error
- Chunks text into passages (max 500 tokens each)
- Preserves citation formatting

### Run 3: Benchmark Test (First 10 Papers)
**Expected**: 2026-12-23  
**Command**: `python tests/test_qa_system.py --dataset data/test_cases/benchmark.json --limit 10 --output reports/benchmark_v1.json`  
**Success Criteria**:
- Processes all 10 papers × 3 questions = 30 Q&A pairs
- Produces structured output with citations
- No crashes or timeouts

### Run 4: Citation Verification
**Expected**: 2026-12-24  
**Command**: `python tests/verify_citations.py --results reports/benchmark_v1.json --papers data/papers/ --output reports/citation_audit_v1.json`  
**Success Criteria**:
- Verifies every claimed citation via substring match
- Reports precision, recall, fabrication rate
- Logs any failed verifications

### Run 5: Full Validation Audit
**Expected**: 2026-12-26  
**Command**: `python tests/full_audit.py --papers data/papers/ --dataset data/test_cases/benchmark.json --output reports/full_audit_$(date +%Y%m%d).json`  
**Success Criteria**:
- All 60 benchmark questions processed
- Precision ≥ 85%
- Fabrication rate < 10%
- Baseline comparison shows improvement

### Run 6: Break Attempts
**Expected**: 2026-12-27  
**Command**: `python tests/test_fabrication_attempts.py --papers data/papers/ --output reports/break_attempts.json`  
**Success Criteria**:
- System correctly refuses out-of-scope questions
- System detects paraphrased passages
- Multi-part claims traced correctly

---

## Command Reference

### Core System

```bash
# Single question on one paper
python src/qa_agent.py --paper data/papers/example.pdf --question "What is the main contribution?"

# Interactive mode
python src/qa_agent.py --interactive --paper data/papers/example.pdf
```

### Testing

```bash
# Run all tests (requires Claude access or fixtures)
python -m pytest tests/ -v

# Run with mocked responses (no model access needed)
python -m pytest tests/ -v --use-fixtures

# Run specific test
python -m pytest tests/test_qa_system.py::test_benchmark -v
```

### Validation

```bash
# Run full benchmark
python tests/test_qa_system.py --dataset data/test_cases/benchmark.json --output reports/results.json

# Verify citations
python tests/verify_citations.py --results reports/results.json --papers data/papers/ --output reports/citations.json

# Break attempts
python tests/test_fabrication_attempts.py --papers data/papers/ --output reports/breaks.json

# Baseline comparison
python tests/compare_baselines.py --dataset data/test_cases/benchmark.json --output reports/baseline.json

# Full audit (all of above)
python tests/full_audit.py --papers data/papers/ --dataset data/test_cases/benchmark.json --output reports/
```

### Code Quality

```bash
# Lint
python -m pylint src/ tests/

# Type check
python -m mypy src/ tests/

# Format
python -m black src/ tests/
```

---

## Metrics Tracked

For each run, we record:

```json
{
  "run_id": "run_20261220_v1",
  "timestamp": "2026-12-20T10:00:00Z",
  "command": "python tests/test_qa_system.py --dataset ... --output ...",
  "total_questions": 60,
  "total_papers": 20,
  "results": {
    "precision": 0.92,
    "recall": 0.78,
    "fabrication_rate": 0.08,
    "avg_latency_seconds": 2.3,
    "gate_1_failures": 2,
    "gate_2_failures": 1,
    "gate_3_failures": 3
  },
  "comparison_to_baseline": {
    "baseline_precision": 0.68,
    "our_precision": 0.92,
    "improvement": "+24%"
  },
  "failures": [
    {
      "question_id": "q_001",
      "failure_type": "paraphrase_citation",
      "paper": "arxiv_2306_12345",
      "claim": "...",
      "supporting_passage": "...",
      "verification_status": "FAIL: substring not found"
    }
  ],
  "status": "PASS" or "FAIL"
}
```

---

## Run History

| Run # | Date | Command | Precision | Recall | Fabrication | Status | Notes |
|-------|------|---------|-----------|--------|-------------|--------|-------|
| 1 | 2026-12-20 | setup | — | — | — | PASS | Init + docs only |
| 2 | (pending) | paper loader | — | — | — | — | |
| 3 | (pending) | benchmark v1 | — | — | — | — | |
| 4 | (pending) | citation verify | — | — | — | — | |
| 5 | (pending) | full audit | ≥0.85 | ≥0.75 | <0.10 | — | Main validation |
| 6 | (pending) | break attempts | — | — | — | — | Failure modes test |

---

## Privacy & Honesty Gate

**Last checked**: 2026-12-20  
**Status**: ✅ PASS

```bash
# Secret scan
git status  # No secrets in staging
grep -r "ANTHROPIC_API_KEY\|password\|token" src/ data/ # None found
```

**Checklist**:
- [ ] No PII in test papers
- [ ] No credentials in .env or committed files
- [ ] All metrics traced to actual runs
- [ ] No fabricated numbers in reports

---

## Notes

- RUN_LOG.md is updated with every test run.
- Each entry includes the exact command, output, metrics, and any failures.
- Failures are logged with the specific scenario (question, paper, error) so we can debug and retry.
- If a test fails, the next run documents the fix.

---

## See Also

- FRICTIONAL.md — Dated decisions during development
- README.md — Validation strategy and metrics definitions
- recipes/QA_RECIPE.md — AI instructions for Claude
- recipes/QA_SYSTEM.card.md — Failure modes and playbooks
