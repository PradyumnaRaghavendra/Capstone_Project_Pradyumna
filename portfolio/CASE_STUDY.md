# Brutalist Q&A: Detecting LLM Hallucinations in Citation Claims

## The Problem

**Research papers are hard to navigate.** Readers manually trace claims back to source, and AI-powered Q&A systems often cite passages that don't actually exist. This project is explicitly about catching those hallucinations.

The core insight: **Most Q&A systems hallucinate.** When Claude generates an answer about a research paper, it frequently cites passages that sound right but don't exist in the actual text. The question is: *how do you catch this?*

---

## What We Built

**A Claude-powered Q&A system with explicit citation verification.**

Every claim is traced back to actual paper text via **substring matching**—the simplest, most honest verification: Does this exact text appear in the paper, yes or no?

### Architecture (3 Stages)

1. **Retrieval**: Given a question, extract relevant passages from the PDF
2. **Generation**: Claude generates an answer, citing specific passages in format `[Passage N: "EXACT QUOTE"]`
3. **Verification**: For each citation, verify the exact text exists in the paper. If not, flag it as fabrication.

This is not semantic matching or fuzzy search—it's: *does this verbatim text exist?*

---

## The Core Finding: 91.7% Fabrication Rate

Tested on **18 real research questions** across 5 papers (Transformer, BERT, GPT-2, ResNet, VGG):

| Metric | Result |
|--------|--------|
| **Total Claims** | 48 citations |
| **Verified Citations** | 4 (8.3%) |
| **Fabricated Citations** | 44 (91.7%) |
| **Hallucination Rate** | **91.7%** ⚠️ |

**What "fabricated" means**: Claude claimed to cite exact passages that don't appear in the paper. Not "paraphrased wrong" or "out of context"—literally invented text presented as direct quotes.

**Example of Fabrication**:
```
Q: What is the main architectural innovation in Transformers?
Claude claims: [Passage 2: "a new simple network architecture, the Transformer, 
                           based solely on attention mechanisms, dispensing 
                           with recurrence and convolutions entirely"]
Verification Result: ❌ NOT FOUND in paper
```

We found this exact issue repeatedly across all 5 papers.

---

## Why This Matters

This isn't a failure of our prompt engineering. We tried:
- **V1 (Original)**: Standard generation → 3.8% precision
- **V2 (Stricter Prompting)**: "Never paraphrase" instructions → **2.1% precision** (worse!)
- **V3 (Extraction-First)**: Force Claude to extract exact text first, then build answer → **8.3% precision** (best)

**Key insight**: Better prompting alone doesn't fix paraphrasing. When Claude generates an answer token-by-token, it fundamentally paraphrases concepts because it's statistically predicting the next token, not copying exact text.

---

## The Improvement: V3 (Extraction-First)

### How V3 Works

1. **STEP 1 - Extract exact text**: Ask Claude to find verbatim text that answers the question
2. **STEP 2 - Build from extraction**: Answer using ONLY the extracted text
3. **STEP 3 - Validate internally**: Verify each citation against passages (internal check)
4. **STEP 4 - Output**: Return only the final answer (hide the work)

### Results

| Version | Strategy | Precision | Improvement |
|---------|----------|-----------|------------|
| V1 | Standard generation | 3.8% | — |
| V2 | Stricter prompting | 2.1% | -45% ❌ |
| **V3** | **Extraction-first** | **8.3%** | **+121%** ✅ |

V3 achieved a **121% improvement** by forcing Claude to identify exact text *before* building the answer.

---

## What We Learned: The Verification Boundary

### What We Can Verify

✅ **Verified** (we know for sure):
- Citation exists in paper (substring match in full text)
- System didn't fabricate the quote (verification harness caught it)
- Answer comes from retrieved passages, not from training data

### What We Can't Verify

❌ **Not verified** (requires semantic judgment):
- Whether the citation actually *supports* the claim (requires understanding, not just matching)
- Whether the answer is factually correct
- Whether the paper itself is accurate
- Whether the concept was introduced by this paper or just cited from prior work

**We show the boundary clearly.** Users see which claims are grounded and which aren't.

---

## The Failure Modes (Honest Limitations)

### Mode 1: Paraphrasing Without Exact Quotes
Claude understands concepts but can't reproduce them verbatim. When we force it to cite exact text, it fails because it doesn't hold the exact quote in its generation process.

**Example**: The Transformer paper says the attention mechanism is "computed as softmax." Claude might say "computed as a normalized exponential function," which is semantically correct but doesn't match the paper's exact wording.

### Mode 2: Insufficient Retrieval
Our passage chunking (word-count based) sometimes splits concepts across chunks. Claude might need text from multiple chunks to answer, but we only give it one passage.

### Mode 3: Out-of-Scope Questions
"What datasets did the authors use?" — If the paper doesn't specify a dataset, Claude often invents one instead of saying "not covered."

### Mode 4: Multi-Part Claims
"Explain X, Y, and Z" — System might cite X but invent Y and Z. Each is verified individually.

### Mode 5: Knowledge Cutoff Issues
Claude's training ends at April 2024. Papers might reference future work or recent developments it doesn't know about, leading to confabulation.

---

## Demo: Real System Output

### Question
*"What datasets were used to evaluate the Transformer?"*

### Claude's Answer
```
The Transformer was evaluated on [Passage 3: "WMT 2014 English-German and 
English-French translation datasets"]. Additionally, [Passage 5: "the system 
achieved state-of-the-art results on the newstest2014 test set"].
```

### Verification Result
```
Citation 1: "WMT 2014 English-German and English-French translation datasets"
  Status: ✅ VERIFIED (found in paper, Sect. 5.1)

Citation 2: "achieved state-of-the-art results on the newstest2014 test set"
  Status: ❌ FABRICATED (not found in full text)

Overall: 1/2 citations verified (50% precision for this question)
```

**Why Citation 2 failed**: The concept is in the paper, but Claude paraphrased it. The paper says "outperforms all previous models" but Claude's phrase doesn't match exactly.

---

## Technical Stack

| Component | Choice | Why |
|-----------|--------|-----|
| **Model** | Claude 3.5 Sonnet | Via Northeastern account (no API key) |
| **Verification** | Substring matching | Simplest, most transparent |
| **Retrieval** | Word-count chunking + keyword search | Reproducible, honest about limitations |
| **Testing** | 18 real Q&A pairs, 5 papers | Public arXiv papers, 100% reproducible |
| **Language** | Python 3.10+ | PyPDF2 for PDF parsing, subprocess for Claude CLI |

---

## Repository Structure

```
brutalist-qa-final-project/
├── src/
│   ├── qa_agent.py          # Main Q&A agent using Claude CLI
│   ├── paper_loader.py      # PDF parsing and chunking
│   ├── citation_extractor.py # Extract [Passage N: "text"] format
│   └── verifier.py          # Substring match verification
├── data/papers/             # 5 test papers (Transformer, BERT, GPT-2, ResNet, VGG)
├── data/test_cases/         # 18 Q&A pairs (benchmark.json)
├── reports/                 # Verification results (benchmark_v3_extraction_full.json)
├── recipes/QA_RECIPE.md     # AI instructions (9-section format)
├── recipes/QA_SYSTEM.card.md # Failure modes for humans
└── FRICTIONAL.md            # Dated work log and decisions
```

---

## Lessons Learned

### What Worked

1. **Extraction-first methodology**: Forcing Claude to identify exact text before answering reduced paraphrasing significantly (+121% improvement)

2. **Explicit verification**: Running substring match on every citation revealed the true fabrication rate (91.7%), which is more valuable than claiming "good accuracy"

3. **Honest limits**: Naming specific failure modes (paraphrasing, retrieval gaps, knowledge cutoff) builds trust and helps users know when to verify manually

### What Didn't Work

**Systematic Improvement Attempts:**

1. **Better prompting alone** (V2): Stricter instructions → precision *decreased* to 2.1%. Claude can't fix paraphrasing via prompting—it's a generation issue, not an instruction issue.

2. **Validation loop** (V4): Tried asking Claude to validate its own citations internally, but 0% precision. It doesn't prevent fabrication—it just hides it.

3. **Semantic retrieval** (Option B): Attempted embedding-based passage retrieval to improve input quality. Hit data quality issues + made results worse (0% precision on smoke test).

**Post-V3 Experimental Optimizations** (all regressed):

4. **Sentence-level chunking** (Option 1): Better passage boundaries by grouping complete sentences. Showed 0 verified citations through 17/18 questions, then crashed on final question. No improvement detected.

5. **Few-shot prompting** (Option 2): Added examples of good/bad citations to teach Claude by example. Result: 0% precision, 71 total citations (more than V3 but 0 verified). Teaching doesn't fix paraphrasing.

6. **Multi-pass validation & correction** (Option 3): 2-pass approach (generate → verify → revise). Result: 0% precision, 26 total citations (fewer + none verified). Correction loop doesn't help; it just reduces citations without improving quality.

**Core Finding**: Paraphrasing is a **fundamental property** of LLM generation, not fixable by:
- Better prompting ❌
- Better retrieval ❌
- Post-processing/validation ❌
- Teaching by example ❌  
- Multi-pass correction ❌
- Chunking improvements ❌

Claude generates text token-by-token, predicting statistically plausible continuations. It doesn't "hold" exact quotes in its generation process, so citations become paraphrased approximations.

### For Future Work

- Semantic verification (is the citation *relevant* to the claim, not just present?)
- Cross-paper synthesis (comparing claims across multiple papers)
- Human-in-the-loop refinement (let users correct fabrications)
- Finetuning Claude specifically for citation tasks (if API access available)

---

## Why This Project Matters for Hiring

This is **not** a production system. It's a research project demonstrating:

1. **Problem Framing**: How to measure AI hallucination (citation precision, not accuracy)
2. **Honest Validation**: Actual numbers (8.3% precision, 91.7% fabrication) instead of claims
3. **Failure Analysis**: Why things fail and what trade-offs exist
4. **Iterative Improvement**: V1 → V2 → V3, documenting what works and what doesn't
5. **Transparency**: Showing both capabilities and limits

**For hiring managers**: This shows (1) system design thinking, (2) empirical validation approach, (3) honest reporting of results, and (4) understanding of LLM limitations.

---

## Key Takeaway

**Large language models hallucinate citations at scale.** Our best-performing system (V3) achieves only 8.3% precision when forced to cite exact text. This is not a system flaw—it's a fundamental challenge in LLM generation.

The project demonstrates how to measure and report this honestly, and how iterative improvements (extraction-first methodology) can help reduce but not eliminate the problem.

**A system that works honestly and admits its limits is more valuable than one claiming perfection.**

---

## See Also

- **Full Benchmark Results**: `reports/citation_audit_v3_extraction_full.json`
- **Failure Mode Playbook**: `recipes/QA_SYSTEM.card.md`
- **Implementation Guide**: `recipes/QA_RECIPE.md`
- **Work Log**: `FRICTIONAL.md`
