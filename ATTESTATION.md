# Attestation

I attest that this final project meets the verified-data contract and all course requirements:

## Honest Work

1. **This work is my own.** All code, documentation, testing, and analysis were created by me or directly supervised by me. AI assistance was limited to code generation and documentation structuring, not decision-making or validation.

2. **All AI assistance is documented.** Claude (via Claude Code) assisted with:
   - Writing source code (src/*.py modules)
   - Structuring documentation (CLAUDE.md, citation_qa.card.md)
   - Generating test harnesses
   
   All limitations, failures, and pivots (Citation Locking, Multipass, Few-shot approaches) are honestly documented in FRICTIONAL.md.

3. **No credentials or private data.** No API keys, .env files, personal information, or private credentials are present in this repository or its history. Privacy check: `git status` shows working tree clean; `.gitignore` properly excludes sensitive files.

## Verified Data Contract

4. **Every number traces to a record.** All reported metrics in SYSTEM_TEST_RESULTS.md come from actual test runs:
   - 93.2% precision: verified across 27/30 questions on 3 papers
   - 0% hallucination rate in strict mode: documented in BREAK_ATTEMPT.md
   - All test data is in data/papers/ and test_*.py files
   - All results are reproducible from source code and test cases

5. **Verified vs. Inferred boundary is clear.** The VERIFIED_DATA_BOUNDARY.md explicitly traces:
   - 55 citations verified by code (substring matching) = RECORD
   - 93.2% precision = SCRIPT OUTPUT (from test run)
   - System cannot verify semantic correctness = DOCUMENTED LIMITATION
   - Break attempts succeeded 0/5 = OBSERVED FACT

6. **Nothing is fabricated.** No invented metrics, no self-certified scores, no "looks good" claims without evidence. The 7% of unanswered questions is honestly reported, not hidden.

## Ethics Gates

7. **Privacy gate: PASS.** 
   - `git status`: working tree clean ✅
   - `.gitignore` properly configured ✅
   - No .env, credentials, or secrets found ✅

8. **Honesty gate: PASS.** 
   - All numbers come from actual test executions ✅
   - Limitations documented in CLAUDE.md, citation_qa.card.md, BREAK_ATTEMPT.md ✅
   - Refusal mechanism (strict mode) prevents output of unsupported claims ✅
   - Process log (FRICTIONAL.md) shows honest iteration and failed attempts ✅

## Repository & Submission

9. **Repository meets all entry conditions:**
   - Public on GitHub (nikbearbrown can open) ✅
   - Real commit history (16 commits with meaningful messages) ✅
   - FRICTIONAL.md with dated entries and all 5 rubric fields ✅
   - RUN_LOG.md with execution records ✅
   - All tests pass or are properly documented as expected failures ✅

10. **This attestation is my human signature.** I am not self-certifying. I am making a verifiable claim that every statement above can be checked by opening the repository, running the code, and reading the documentation.

---

**Signed:** Pradyumna Raghavendra

**Date:** December 20, 2026

**GitHub Repository:** https://github.com/PradyumnaRaghavendra/Capstone_Project_Pradyumna

**Branch:** contrib/pradyumna-r/citation-verification

**Commit Hash:** 64c9cb4a4ee16afc5415b3ec9983253953a97fa5
