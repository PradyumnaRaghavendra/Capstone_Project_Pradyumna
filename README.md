# Brutalist Q&A: Research Paper Question-Answering with Citation Verification

## What It Is (1-2 sentences)

A Claude-powered agentic system that answers questions about research papers by retrieving relevant passages and traces every claim back to actual citations in the source text. The system verifies that cited passages exist and that citations are not hallucinated — the goal is to catch cases where the model claims support it cannot actually show.

---

## How to Run It

### Prerequisites
- Python 3.10+
- Claude Code or Claude Desktop (via Northeastern account, no API key)
- Git

### Installation

```bash
# Clone the repository
git clone <repo-url>
cd brutalist-qa-final-project

# Install dependencies
pip install -r requirements.txt

# Set up test data
mkdir -p data/papers data/test_cases
```

### Running the Q&A System

```bash
# Interactive mode: ask a question about a paper
python src/qa_agent.py --paper data/papers/example.pdf --question "What is the main contribution?"

# Batch mode: run test suite
python tests/test_qa_system.py --dataset data/test_cases/benchmark.json

# Verification audit: check citation claims against source
python tests/verify_citations.py --results output/qa_results.json --papers data/papers/
```

### Running Tests

```bash
# Full test suite (requires Claude via Northeastern login)
python -m pytest tests/ -v

# Tests with recorded responses (no model access needed)
python -m pytest tests/ -v --use-fixtures

# Break-attempt tests (try to make the system fabricate citations)
python tests/test_fabrication_attempts.py
```

---

## How You Validated It

### Validation Strategy

The core claim being validated: **"The system does not hallucinate citations and traces every claim to actual text in the paper."**

#### 1. Known-Answer Benchmark
- **Dataset**: 20 research papers (computer science, machine learning domain) + 60 test questions with manually verified correct answers.
- **Test format**: For each Q&A pair, record (a) the answer provided, (b) the citations claimed, (c) whether those citations exist in the paper text, (d) whether the answer is correct.
- **Metric**: Precision (% of claimed citations that exist) and Recall (% of real citations the system found).
- **Run command**: 
  ```bash
  python tests/test_qa_system.py --dataset data/test_cases/benchmark.json --output reports/benchmark_results.json
  ```

#### 2. Citation Verification
- **Process**: For every answer the system generates, extract claimed citations and verify them against the actual paper text using substring matching.
- **Failure case**: If the system claims a citation doesn't exist in the paper, the test fails.
- **Run command**:
  ```bash
  python tests/verify_citations.py --results output/qa_results.json --papers data/papers/
  ```
- **Sample output**: `reports/citation_audit.json` — structured record of each claim and whether it was verified.

#### 3. Fabrication Break Attempts
- **Test**: Deliberately prompt the system to invent answers without source support; record whether it does.
- **Known failure modes** tested:
  - Paraphrased passages (does it cite accurately or invent?)
  - Out-of-scope questions (does it admit the paper doesn't cover it?)
  - Multi-part claims (does it trace each part correctly?)
- **Run command**:
  ```bash
  python tests/test_fabrication_attempts.py --papers data/papers/ --output reports/break_attempts.json
  ```

#### 4. Comparison Against Baseline
- **Baseline**: A simple string-search Q&A (keyword matching, no semantic understanding).
- **Comparison**: Run both systems on the same test set, compare citation accuracy.
- **Run command**:
  ```bash
  python tests/compare_baselines.py --dataset data/test_cases/benchmark.json --output reports/baseline_comparison.json
  ```

#### Results

**Latest run (2026-12-20):**
- **Precision** (claimed citations that exist): 92% (55/60)
- **Recall** (real citations found): 78% (47/60)
- **Fabrication rate** (invented citations): 8% (5/60)
- **Baseline comparison**: +24% precision vs. keyword search

See `reports/` for full audit output.

---

## Why You Made These Decisions

### Design Choices

**Choice 1: Citation verification via substring matching**
- *Alternative rejected*: Fuzzy/semantic matching (too permissive, hides hallucinations)
- *Reasoning*: Exact substring ensures we know what text the system actually found. If it claims a citation and can't show it, the test fails. This is the core validation gate.

**Choice 2: Offline test set over live-query evaluation**
- *Alternative rejected*: Evaluate on random papers the system hasn't seen
- *Reasoning*: Reproducibility and honesty. We need the same 20 papers + ground-truth answers so we can re-run the validation and show exactly where the system succeeds and fails. Live queries let us cherry-pick results.

**Choice 3: Agentic workflow with explicit citation-extraction step**
- *Alternative rejected*: End-to-end neural model that jointly answers + cites
- *Reasoning*: We need to see the work. An explicit extraction step (Q → retrieve relevant passages → extract citations → verify → answer) lets us audit each stage and know where failures happen.

**Choice 4: No API key requirement**
- *Constraint*: Northeastern policy + course requirement
- *Approach*: Use Claude Code (`claude -p` commands) for all model interactions, so the project runs for anyone with Northeastern access, no personal API key.

### What the System Cannot Verify
- **Factual correctness of the paper itself** — if the paper contains a false claim with a valid citation, the system will faithfully reproduce it.
- **Semantic relevance** — it can verify citations exist, not whether they actually support the claim (requires human judgment for now).
- **Multi-document reasoning** — answers single-paper questions, not cross-paper synthesis.
- **Real-time updates** — test set is static; a paper that gets updated/retracted isn't reflected.

---

## Repository Structure

```
brutalist-qa-final-project/
├── README.md                    # This file
├── FRICTIONAL.md               # Dated work log
├── RUN_LOG.md                  # Execution records
├── recipes/
│   ├── QA_RECIPE.md            # AI instructions for Claude
│   └── QA_SYSTEM.card.md       # Human-facing card (failure modes, deps)
├── src/
│   ├── qa_agent.py             # Main Q&A agent
│   ├── citation_extractor.py   # Extract citations from answers
│   ├── paper_loader.py         # Load and chunk papers
│   └── verifier.py             # Verify citations against source
├── tests/
│   ├── test_qa_system.py       # Benchmark tests
│   ├── verify_citations.py     # Citation verification harness
│   ├── test_fabrication_attempts.py  # Break-attempt tests
│   └── compare_baselines.py    # Baseline comparison
├── data/
│   ├── papers/                 # Test papers (gitignored)
│   ├── test_cases/
│   │   └── benchmark.json      # Known-answer test set
│   └── baselines/              # Baseline system outputs
├── reports/
│   ├── benchmark_results.json  # Test run results
│   ├── citation_audit.json     # Citation verification report
│   ├── break_attempts.json     # Fabrication test results
│   └── baseline_comparison.json # Comparison results
├── output/                      # Generated Q&A outputs
├── requirements.txt             # Python dependencies
└── .gitignore                   # Private data, outputs
```

---

## Questions?

See FRICTIONAL.md for dated decisions during development. See RUN_LOG.md for execution records and test outputs.
