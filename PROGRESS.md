# PROGRESS.md — Project Status & Next Steps

**Last Updated**: 2026-12-20 (End of Day 1)  
**Status**: 🟡 Core Infrastructure Complete, Waiting for Data & Testing

---

## What's Done ✅

### Documentation (Complete)
- [x] **README.md** — Project overview, validation strategy, 4-part explanation
- [x] **FRICTIONAL.md** — Dated work log with decisions and reasoning
- [x] **RUN_LOG.md** — Template for execution records
- [x] **SETUP.md** — Getting started guide with troubleshooting
- [x] **DATA_SOURCES.md** — Where to find papers, download scripts
- [x] **recipes/QA_RECIPE.md** — AI instructions (9 required sections)
- [x] **recipes/QA_SYSTEM.card.md** — Human card with 6 failure modes
- [x] **portfolio/CASE_STUDY_TEMPLATE.md** — Hiring manager template

### Code (Complete)
- [x] **src/paper_loader.py** — Load PDFs, chunk text into passages
- [x] **src/citation_extractor.py** — Extract citation claims from answers
- [x] **src/verifier.py** — Verify citations via substring match
- [x] **src/qa_agent.py** — Claude-powered Q&A with CLI integration

### Test Infrastructure (Complete)
- [x] **tests/test_qa_system.py** — Benchmark test harness
- [x] **tests/verify_citations.py** — Citation verification suite
- [x] **tests/test_fabrication_attempts.py** — Break-attempt tests (6 scenarios)
- [x] **tests/compare_baselines.py** — Compare vs keyword search baseline
- [x] **tests/full_audit.py** — Orchestrate complete validation
- [x] **tests/test_core_modules.py** — Unit tests (pytest, no Claude calls)

### Configuration (Complete)
- [x] **requirements.txt** — Dependencies (PyPDF2, pydantic, pytest, etc.)
- [x] **.gitignore** — Excludes papers, outputs, secrets, temp files
- [x] **git repository** — Initialized with clean commit history

### Data (Minimal)
- [x] **data/test_cases/benchmark.json** — 5 sample test cases (needs expansion)
- [ ] **data/papers/** — No papers yet (need to download 20+)

---

## What's In Progress ⏳

**None yet. Ready for next phase.**

---

## What's TODO (Priority Order) 🔴

### Phase 1: Data Collection (1-2 hours)
**Goal**: 20 papers + 60 annotated Q&A pairs

```bash
# 1. Download papers from ArXiv
# See DATA_SOURCES.md for scripts
mkdir -p data/papers
curl https://arxiv.org/pdf/1706.03762.pdf -o data/papers/attention_is_all_you_need.pdf
# ... download 19 more papers

# 2. Expand benchmark.json
# Add 3 test cases per paper (easy, medium, hard)
# → 20 papers × 3 = 60 test cases
```

**Success Criteria**:
- 20 PDFs in `data/papers/`
- 60 Q&A pairs in `data/test_cases/benchmark.json`
- Each paper_id matches a PDF filename

**Estimated Time**: 1-2 hours

---

### Phase 2: First Honest Run (2-3 hours)
**Goal**: Run full benchmark, record metrics, document results

```bash
# 1. Run benchmark
python tests/test_qa_system.py \
    --dataset data/test_cases/benchmark.json \
    --papers data/papers \
    --output reports/benchmark_results_v1.json

# 2. Verify citations
python tests/verify_citations.py \
    --results reports/benchmark_results_v1.json \
    --papers data/papers \
    --output reports/citation_audit_v1.json

# 3. Run break attempts
python tests/test_fabrication_attempts.py \
    --papers data/papers \
    --output reports/break_attempts_v1.json

# 4. Compare to baseline
python tests/compare_baselines.py \
    --dataset data/test_cases/benchmark.json \
    --papers data/papers \
    --output reports/baseline_comparison_v1.json

# 5. Full audit (runs all of above)
python tests/full_audit.py \
    --papers data/papers \
    --dataset data/test_cases/benchmark.json \
    --output reports/full_audit_v1
```

**Success Criteria**:
- All tests complete without crashes
- Metrics saved to JSON: precision, recall, fabrication_rate
- Results in RUN_LOG.md
- No fabricated numbers; all metrics traced to actual runs

**Expected Results** (based on design):
- Precision: 85-95% (claimed citations exist)
- Fabrication rate: 5-15% (invented citations)
- Improvement over baseline: +20-30%

**Estimated Time**: 2-3 hours (depends on Claude latency)

---

### Phase 3: Validation Report (1-2 hours)
**Goal**: Analyze failures, document honest limits

```bash
# 1. Read reports/ and identify failure patterns
# - Which questions caused fabrications?
# - Which papers/question-types are hardest?
# - Which break scenarios worked?

# 2. Update RUN_LOG.md with execution records
# - Exact commands run
# - Actual output and metrics
# - Timestamps

# 3. Analyze failure modes
# - See recipes/QA_SYSTEM.card.md for 6 modes
# - Log which ones were triggered
# - Propose mitigations

# 4. Update FRICTIONAL.md with learnings
```

**Success Criteria**:
- RUN_LOG.md has complete run records with timestamps
- Failure analysis identifies root causes (retrieval failure, citation mismatch, etc.)
- Honest assessment: "System fabricates 8% of citations; here's why"
- No self-certification; all claims traceable to actual runs

**Estimated Time**: 1-2 hours

---

### Phase 4: Portfolio & Presentation (2-3 hours)
**Goal**: Write hiring-manager case study, record explainer video

#### 4a. Portfolio Case Study
```bash
# 1. Use portfolio/CASE_STUDY_TEMPLATE.md as starting point
# 2. Fill in with real metrics from Phase 2
# 3. Write 2-4 pages for technical hiring manager
# - Problem, solution, metrics, honest limits, demo

# Save as: portfolio/CASE_STUDY.md
```

**Success Criteria**:
- Clear 1-sentence problem statement
- Measured improvement with real numbers
- Explicit "verified vs. inferred" boundary
- ≥4 failure modes named
- Calibrated language (no "AI magic," no fabricated confidence)

#### 4b. Explainer Video
```bash
# 1. Write 3-6 minute script covering:
#    - Problem (45s): Why papers are hard to navigate
#    - Live run (2-3 min): Real terminal, uncut, real output
#    - Lessons (45s): What we learned, what we can't verify

# 2. Record with screen capture
# 3. Keep one uncut live-terminal segment (this is the proof)
# 4. Upload to portfolio/ or YouTube

# Save link in portfolio/EXPLAINER_VIDEO.md
```

**Success Criteria**:
- 3-6 minute runtime
- One real, uncut live terminal run (not slide with pasted output)
- Admits limitation: "8% fabrication rate; here's one example"
- Shows real data, not curated/cherry-picked results

**Estimated Time**: 2-3 hours

---

### Phase 5: Final Checks & PR (1 hour)
**Goal**: Ensure submission-ready state

```bash
# 1. Privacy gate: No secrets, no PII
git status
grep -r "ANTHROPIC_API_KEY\|password\|token\|@northeastern" src/ data/
# → Should find nothing

# 2. Honesty gate: No fabricated metrics
# Review all JSON outputs for traced numbers
# Example: "precision": 0.92 → comes from (55/60) citations verified

# 3. Repository gate: Can nikbearbrown open it?
# Check: README, FRICTIONAL.md, RUN_LOG.md all present
# Check: commit history is real (not squashed)
# Check: .gitignore excludes private data

# 4. Test gate: All tests pass
python -m pytest tests/ -v

# 5. Run frictional audit
git clone <local-repo> /tmp/test-clone
cd /tmp/test-clone
# frictional audit . --out ~/frictional-report  # if installed
# → Check "Next steps" and address any issues

# 6. Create PR
git checkout -b contrib/pradyumna-p-qa
git push -u origin contrib/pradyumna-p-qa
# Open PR with maintainer-ready description
```

**Success Criteria**:
- No secrets leaked
- All numbers traceable to runs
- README + FRICTIONAL.md + RUN_LOG.md complete
- Tests pass (or recorded fixtures provided)
- PR description names gap, limitation, and improvement

**Estimated Time**: 1 hour

---

## Timeline (Rough)

| Phase | Work | Time | By When |
|-------|------|------|---------|
| 1 | Data collection (papers + Q&A pairs) | 1-2h | 2026-12-21 |
| 2 | First honest run (benchmark → verify → audit) | 2-3h | 2026-12-22 |
| 3 | Validation report (failure analysis, RUN_LOG) | 1-2h | 2026-12-23 |
| 4a | Portfolio case study | 1-2h | 2026-12-24 |
| 4b | Explainer video | 1-2h | 2026-12-25 |
| 5 | Final checks & PR | 1h | 2026-12-26 |
| **Total** | **~250 points of work** | **7-12 hours** | **By Dec 26** |

---

## How to Proceed

### Right Now (5 minutes)
1. Read DATA_SOURCES.md
2. Download first 3 papers from ArXiv
3. Add test cases to benchmark.json
4. Run one of them: `python src/qa_agent.py --paper ... --question "What is the main contribution?"`

### This Evening (2-3 hours)
1. Download all 20 papers (or 10+ to start)
2. Create 60 test cases (3 per paper)
3. Run Phase 2: Full audit with `python tests/full_audit.py`
4. Document results in RUN_LOG.md

### Tomorrow (2-3 hours)
1. Analyze failures from Phase 2
2. Write portfolio case study
3. Record explainer video
4. Final checks

### By Deadline (Dec 26)
1. Submit PR
2. Add links to Canvas

---

## Key Files to Remember

**To run everything**:
```bash
python tests/full_audit.py --papers data/papers --dataset data/test_cases/benchmark.json --output reports/full_audit_$(date +%Y%m%d)
```

**To check progress**:
- README.md — Validation strategy
- FRICTIONAL.md — Decisions made
- RUN_LOG.md — Execution records (update after each run)
- reports/ — Actual results (JSON files with metrics)

**To debug**:
- SETUP.md — Troubleshooting
- recipes/QA_SYSTEM.card.md — Failure modes guide
- tests/test_core_modules.py — Unit tests (should pass locally)

---

## Questions or Blockers?

If anything is unclear:
1. Check SETUP.md for troubleshooting
2. Review FRICTIONAL.md for decision context
3. Look at the recipes/ docs for detailed workflows
4. Run pytest: `python -m pytest tests/test_core_modules.py -v`

You have all the infrastructure in place. The next steps are **data** and **honest runs**.
