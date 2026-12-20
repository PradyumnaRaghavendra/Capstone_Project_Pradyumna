# Improvements Experiment Status

## Current Testing Phase

**Running in parallel**:
- ✅ **Option 1 (Sentence-Level Chunking)** - RUNNING (Q3 of 18)
- ✅ **Option 2 (Few-Shot Prompting)** - RUNNING (Q3 of 18)
- ✅ **Option 3 (Multi-Pass Validation)** - RUNNING (Q1 of 18, slower due to 2-pass validation)

**To run after completion**:
- ⏳ **Option 5 (Hybrid Super-Strategy)** - Queued
- ⏳ **Option 4 (Semantic Retrieval Fix)** - Optional

---

## Baseline for Comparison

**V3 (Extraction-First Methodology)**:
- Precision: **8.3%** (4 out of 48 citations verified)
- Fabrication rate: **91.7%**
- Method: Extract exact text → Build answer → Validate → Output

---

## Key Findings So Far

### Data Quality Fix
- Initial runs hit **"embedded null byte" errors** at ResNet (Q13)
- Root cause: PDF extraction includes problematic control characters
- **Solution**: Added text cleaning to remove null bytes and control characters in `PaperLoader.load_pdf()`
- After fix: Tests can now complete all 18 questions without crashing

### Early Observations (Partial Results)
From first few questions:
- Q1: 4 citations (up from 3 in V3), 0 verified
- Q2: 5 citations (up from 5 in V3), 0 verified
- Q3: (processing)

**Observation**: Sentence-level chunking doesn't appear to be helping with verification, though it may be generating slightly different citation counts.

---

## What Each Option Tests

### Option 1: Sentence-Level Chunking
**Hypothesis**: Breaking by complete sentences instead of word count will make exact-text matching easier.

**Implementation**: Modified `PaperLoader.chunk_text()` to:
1. Split text using regex on sentence boundaries
2. Group complete sentences together (up to word limit)
3. Never split mid-sentence

**Expected**: 12-15% precision

**Risk**: Low. If it doesn't help, we learn paraphrasing isn't a chunking problem.

---

### Option 2: Few-Shot Prompting
**Hypothesis**: Teaching Claude by example what good and bad citations look like will reduce paraphrasing.

**Implementation**: Added examples section to V3 prompt showing:
- ❌ BAD: Fabricated citations that don't match passages
- ✅ GOOD: Exact matches from passages
- ❌ BAD: Paraphrased text
- ✅ GOOD: Verbatim quotes

**Expected**: 15-20% precision

**Risk**: Low. Demonstrates in-context learning effectiveness.

---

### Option 3: Multi-Pass Validation & Correction
**Hypothesis**: After Claude generates an answer, we can verify citations, then ask Claude to revise using ONLY verified passages.

**Implementation**: 2-pass loop:
1. **Pass 1**: Generate answer with V3 extraction-first
2. Verify all citations
3. **Pass 2** (if fabrications found): "Revise using ONLY these verified passages: [list]"
4. Verify Pass 2
5. Return whichever is better

**Expected**: 20-30% precision

**Risk**: Medium. Claude may lose information when revising, or revision may not improve much.

**Note**: Takes 2x Claude calls, so slower to run.

---

### Option 5: Hybrid Super-Strategy (Queued)
**Combines**: Sentence chunking + Few-shot + Multi-pass + Semantic retrieval

**Expected**: 25-35% precision (synergistic effects)

**Risk**: High complexity. If it fails, hard to debug which part is the problem.

---

## Expected Timeline

Based on 18 questions × ~30-60 seconds per question:

| Option | Approx Time | Status |
|--------|------------|--------|
| Option 1 | 9-18 min | ⏳ Running (Q3) |
| Option 2 | 9-18 min | ⏳ Running (Q3) |
| Option 3 | 18-36 min | ⏳ Running (Q1, 2x calls) |
| **Total** | **27-54 min** | All 3 in parallel |

Expected completion: **In 30-50 minutes**

---

## Decision Tree After Results

**If Option 1 or 2 shows significant improvement (>12%)**:
- Use that approach for final submission
- Skip remaining options

**If Option 3 shows improvement (>15%)**:
- Use it for final submission
- Investigate whether the improvement justifies 2x Claude calls

**If all show modest improvement (<10%)**:
- Stick with V3 (simplest, proven)
- Run Option 5 to see if combined effects help

**If all show no improvement or regression**:
- Confirms: Paraphrasing is a fundamental generation property
- Use V3 for final submission
- Document that prompting + retrieval + validation can't fix it
- This is valuable research finding for the report

---

## Commands to Monitor & Analyze

```bash
# Monitor progress (run while tests are running)
python monitor_progress.py

# Compare all results after completion
python compare_options.py

# View detailed results
cat reports/benchmark_option1_sentence_chunking.json
cat reports/benchmark_option2_fewshot.json
cat reports/benchmark_option3_multipass.json
```

---

## Next Steps After Results

1. **Analyze results** with `compare_options.py`
2. **Pick best version** for final submission
3. **Commit improvements** to git
4. **Update case study** with findings
5. **Record video** demo with final version
6. **Submit** project

---

## Notes

- All options use the same **V3 extraction-first methodology** as the base
- Each option is an **optimization attempt** on top of V3
- The goal is to find if any technique reduces the 91.7% fabrication rate
- Even small improvements (1-2%) are valuable for demonstrating systematic optimization
- The ultimate finding may be: "LLM paraphrasing can't be fixed by prompting, retrieval, or post-processing alone"
  - This is a valid and interesting research conclusion

