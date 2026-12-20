# Demo Video Guide: Brutalist Q&A Live Terminal Run

## What to Show

A live, uncut terminal session demonstrating the Brutalist Q&A system working end-to-end:

1. Load a research paper (PDF)
2. Ask a question
3. Get an answer with citations
4. Run the verifier to check if citations exist
5. Display the results

## How to Record

```bash
# Terminal setup (run BEFORE recording)
cd /Users/pradyumna/brutalist-qa-final-project
clear

# Record yourself running the demo
python demo.py
```

## Expected Output

The demo will show:

```
======================================================================
BRUTALIST Q&A: LIVE DEMO
======================================================================

📄 Loading Transformer paper...
✅ Loaded: attention_is_all_you_need
   Passages: [number of passages extracted]

❓ Question: What is the main architectural innovation in this paper?

🤖 Claude answering...
Answer:
----------------------------------------------------------------------
[Claude's answer with citations like [Passage 2: "exact quote"]]
----------------------------------------------------------------------

🔍 Verifying citations...
Found [N] citations in answer:

Citation 1: ✅ VERIFIED
  Text: "..."

Citation 2: ❌ FABRICATED
  Text: "..."

...

======================================================================
RESULT: [X]/[N] citations verified
Precision: X.X%
======================================================================
```

## Key Points to Narrate

**While the demo runs:**

1. **Initial Load**: "We're loading the Transformer paper PDF, extracting passages, and chunking them for retrieval."

2. **Question**: "Now we ask a question about the paper's main contribution."

3. **Claude's Answer**: "Claude generates an answer citing specific passages in the format [Passage N: \"EXACT QUOTE\"]."

4. **Verification**: "Here's the critical part - we verify EVERY citation by checking if that exact text actually exists in the paper."

5. **Results**: "Some citations are verified (they exist), others are fabricated (Claude invented them). This precision percentage is our key metric."

6. **Conclusion**: "This system exposes hallucination by tracking what actually exists in the source material. At 8.3% precision, it shows LLMs hallucinate citations at scale - but we can at least measure and report it honestly."

## Demo Script Example

**What you can say** (adjust based on actual results):

> "This is Brutalist Q&A, a system that answers questions about research papers and explicitly verifies every citation. 
> 
> We load the Transformer paper - over 50,000 words describing the attention mechanism. We ask Claude a simple question: 'What is the main architectural innovation?'
> 
> Claude generates an answer citing specific passages. But here's what most Q&A systems don't do - we actually CHECK if those citations exist.
> 
> [pointing to results] Out of 10 citations Claude made, only 1 is real. The others are paraphrased or invented. This 8.3% precision might sound low, but it's honest reporting. Most systems hide this by not verifying.
> 
> This is what computational skepticism looks like: measure what actually works, report what fails, and trust the data over claims."

## Tips

- **Don't edit**: Show it uncut. Let viewers see the system actually working (or struggling).
- **Go slow**: Pause at key moments (when Claude outputs, when verifier runs).
- **Narrate clearly**: Explain what's happening as it happens.
- **Be honest**: If citations fail, don't skip it. That's the point.
- **Show the precision metric**: The final precision % is the story.

## File Output

The demo saves results to `reports/demo_run.json` (or similar) for reference.

## Alternative: If You Want To Add Context

You could also show:

```bash
# Show the benchmark data
head -20 data/test_cases/benchmark.json

# Show verification results  
tail -50 reports/benchmark_v3_extraction_full.json

# Show the prompting strategy
head -30 recipes/QA_RECIPE.md
```

But the main demo (just running `python demo.py`) is the strongest way to show it working.

---

## Recording Setup Recommendations

1. **Terminal**: Use a readable terminal font (increase text size)
2. **Screen**: Full screen, no tabs/distractions visible
3. **Audio**: Speak clearly, not too fast
4. **Length**: 3-5 minutes is good
5. **Format**: MP4 or similar (what your school accepts)

---

## Good Luck!

This system demonstrates honest LLM evaluation. Show it working, explain what it found, and let the results speak for themselves.

Remember: **A system that works and admits its limits is more valuable than one that claims perfection.**
