# Improvement Experiment Plan: Climbing from 8.3% to Higher Precision

## Baseline: V3 (Extraction-First) = 8.3% Precision

V3 achieved 8.3% precision (4 out of 48 citations verified) by forcing Claude to:
1. Extract exact text from passages first
2. Build answer using ONLY extracted text
3. Validate internally
4. Output only final answer

This prevents some paraphrasing but still leaves 91.7% fabrication rate.

---

## Option 1: Sentence-Level Chunking

**Problem it solves**: Word-count chunking (500 words) may split concepts mid-sentence, making exact-text matching harder.

**Solution**: Chunk by complete sentences instead, grouping sentences up to word limit.

**Expected improvement**: 12-15% (speculation)

**How it works**:
- Split text using regex on sentence boundaries: `(?<=[.!?])\s+(?=[A-Z])`
- Group complete sentences together (don't split mid-sentence)
- Keep semantic units intact

**Pros**:
- Simpler for exact substring matching
- Preserves sentence-level semantics
- No new dependencies

**Cons**:
- May still not fix paraphrasing problem
- Passage boundaries still artificial

---

## Option 2: Few-Shot Prompting with Examples

**Problem it solves**: Claude doesn't have clear examples of what "good" and "bad" citations look like.

**Solution**: Include 3-4 examples in the prompt showing:
- ❌ BAD: "Claude claims to cite X, but that exact text isn't in passage"
- ✅ GOOD: "Claude cites exact text that IS in passage"
- ❌ BAD: "Paraphrased text that sounds right but doesn't match exactly"
- ✅ GOOD: "Exact match, word-for-word from passage"

**Expected improvement**: 15-20%

**How it works**:
- Add 500-word "EXAMPLES" section to V3 prompt
- Show Claude what fabrication looks like
- Teach by example, not just instruction

**Pros**:
- May teach Claude to avoid paraphrasing
- Leverages in-context learning
- No code changes needed (just prompt change)

**Cons**:
- May not fundamentally fix generation problem
- Uses more tokens (longer prompts)

---

## Option 3: Multi-Pass Validation & Correction Loop

**Problem it solves**: Claude generates paraphrased answers, but we can fix them after verification.

**Solution**: 2-pass approach:
- **Pass 1**: Generate answer with V3 extraction-first (get citations)
- **Verify**: Check which citations are real vs. fabricated
- **Pass 2**: Ask Claude to revise using ONLY the verified passages (force citation fixing)
- **Return**: Whichever pass is better

**Expected improvement**: 20-30%

**How it works**:
1. Generate initial answer (Pass 1)
2. Extract and verify all citations
3. If we have verified passages + fabrications, ask Claude to revise
4. For Pass 2: "Here are the ONLY passages we verified. Revise using ONLY these."
5. Verify Pass 2 answer
6. Return best of Pass 1 or Pass 2

**Pros**:
- Leverages verification results to force correction
- Claude usually can fix mistakes when shown the error
- Incremental improvement loop

**Cons**:
- Doubles Claude calls (2x cost)
- May still not eliminate fabrication
- Revision may lose information from Pass 1

---

## Option 4: Fix & Complete Semantic Retrieval (Optional)

**Problem it solves**: Better passages = better citations. Option B had data corruption, but conceptually sound.

**Solution**:
- Clean PDFs before parsing (strip problematic characters)
- Use robust error handling in subprocess
- Retrieve top-5 most relevant passages (by embedding similarity)
- Pass only those to Claude

**Expected improvement**: 15-25% (IF it helps)

**How it works**:
1. For each question, embed it
2. Embed all passages
3. Find top-5 by cosine similarity
4. Pass ONLY top-5 to Claude

**Pros**:
- Could significantly improve retrieval quality
- Embedding-based is conceptually better than keyword search
- Reduces noise for Claude

**Cons**:
- Hit data corruption issues before
- Unclear if better passages actually help (Claude still paraphrases)
- Adds dependency on sentence-transformers
- May miss relevant passages if top-5 filtering is too aggressive

---

## Option 5: Hybrid Super-Strategy

**Combines all of the above**:

1. **Sentence-Level Chunking** (Option 1)
   - Better passage units for matching

2. **Semantic Retrieval** (Option 4)
   - Top-5 most relevant passages only

3. **Few-Shot Prompting** (Option 2)
   - Examples of good/bad citations

4. **Multi-Pass Validation** (Option 3)
   - Initial answer + correction loop

5. **Stricter Output Format**
   - Force `[Passage N: "EXACT TEXT"]` format only
   - No mixed text/citation format

**Expected improvement**: 25-35% or higher

**How it works**:
1. Load paper with sentence-level chunking
2. For each question:
   a. Use semantic retrieval to get top-5 passages
   b. Generate answer with few-shot examples (V3 extraction-first + examples)
   c. Verify all citations
   d. If fabrications exist, Pass 2: revise using verified passages
   e. Return best version

**Pros**:
- Comprehensive optimization
- Addresses problem from multiple angles
- Synergistic effects (each option might amplify the others)

**Cons**:
- Complex to debug
- Slower (semantic retrieval + multi-pass)
- If one component fails, whole pipeline affected

---

## Experiment Sequence

We're running them in order: **1 → 2 → 3 → 5 → 4**

This is strategic:
1. **Option 1 first** (simple, quick win?)
2. **Option 2 next** (pure prompt engineering)
3. **Option 3 third** (leverages verification)
4. **Option 5 fourth** (all combined)
5. **Option 4 last** (most complex, optional)

---

## Success Criteria

Each option is judged on:
- **Precision**: % of citations that actually exist in paper
- **Total citations**: How many citation claims are made
- **Improvement over V3**: Is it better than 8.3%?

**Target**: Reach 20%+ precision would be significant progress.

---

## Results Will Show

For each option, we'll know:
- Precision % 
- Citation count
- Improvement vs V3
- Which parts of papers it works best on

Then we can either:
- **Pick the best single option** and use it for final submission
- **Combine** best elements of multiple options
- **Stick with V3** if nothing improves significantly

---

## Why This Matters

The fundamental challenge is **LLM paraphrasing**:
- Claude generates text token-by-token
- It predicts statistically likely continuations
- It doesn't "copy" exact text, it paraphrases

Each option addresses this differently:
- **Option 1**: Better passage boundaries (structural)
- **Option 2**: Teaching by example (behavioral)
- **Option 3**: Fixing after generation (post-processing)
- **Option 4**: Better retrieval (input quality)
- **Option 5**: All approaches combined (kitchen sink)

If none work well, it confirms: **paraphrasing is a fundamental generation property, not a fixable bug**.

That's actually valuable knowledge for the final report.
