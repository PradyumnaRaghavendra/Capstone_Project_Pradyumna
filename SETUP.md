# SETUP.md — Getting Started

## Quick Start (5 minutes)

### 1. Install Dependencies

```bash
cd /Users/pradyumna/brutalist-qa-final-project
pip install -r requirements.txt
```

### 2. Ensure Claude CLI is Available

The system uses Claude via the CLI (no API key):

```bash
# Check if Claude CLI is installed
which claude

# If not installed, install Claude Desktop:
# https://www.anthropic.com/research/claude/desktop

# Then make sure you're logged in with your Northeastern account
# and have Claude Premium access through your institution
```

### 3. Set Up Test Data

You need test papers in PDF format. Here's how to add one:

```bash
# Create a symbolic link or copy your PDF
# Example: use "Attention Is All You Need"
# Download from: https://arxiv.org/pdf/1706.03762.pdf

# Save to data/papers/
mkdir -p data/papers
# Copy or download paper as: data/papers/attention_is_all_you_need.pdf
```

### 4. Test the System with a Single Question

```bash
# Test with one paper and one question (no test harness)
# python src/qa_agent.py --paper data/papers/attention_is_all_you_need.pdf \
#     --question "What is the main contribution of this paper?"

# Note: This requires Claude CLI to work. Make sure you're authenticated.
```

### 5. Run the Benchmark Test (if papers are available)

```bash
# Run benchmark on 5 test cases
python tests/test_qa_system.py \
    --dataset data/test_cases/benchmark.json \
    --papers data/papers \
    --output reports/benchmark_results.json \
    --limit 5
```

---

## Full Setup Instructions

### Step 1: Clone & Install

```bash
git clone <repo-url>
cd brutalist-qa-final-project
pip install -r requirements.txt
```

### Step 2: Set Up Claude CLI

Ensure you have Claude installed and authenticated:

```bash
# Verify installation
claude --version

# If needed, install Claude Desktop from:
# https://www.anthropic.com/research/claude/desktop

# Verify authentication (should work without API key)
claude -p "Hello, World" 2>&1 | head -5
```

### Step 3: Add Test Papers

The system expects PDF files in `data/papers/`.

**Option A: Use Public Papers**

```bash
# Download "Attention Is All You Need"
curl https://arxiv.org/pdf/1706.03762.pdf -o data/papers/attention_is_all_you_need.pdf

# Download other papers (find at arxiv.org, openreview.net, etc.)
# Save each as: data/papers/{paper_id}.pdf
```

**Option B: Create a Synthetic Test Paper**

```bash
# For testing without real papers, create a minimal synthetic PDF
# (Python script to generate would go here)
```

### Step 4: Create Benchmark Test Cases

The file `data/test_cases/benchmark.json` defines the test questions. Format:

```json
[
  {
    "paper_id": "attention_is_all_you_need",
    "question": "What is the main contribution?",
    "expected_keywords": ["attention", "mechanism"],
    "question_type": "factual",
    "difficulty": "easy"
  },
  ...
]
```

**Note**: The `paper_id` must match the PDF filename (without .pdf).

### Step 5: Run Tests

#### Single Question (Quick Test)

```bash
python src/qa_agent.py \
    --paper data/papers/attention_is_all_you_need.pdf \
    --question "What is the main contribution?" \
    --output output/single_test.json
```

#### Benchmark Suite

```bash
python tests/test_qa_system.py \
    --dataset data/test_cases/benchmark.json \
    --papers data/papers \
    --output reports/benchmark_results.json
```

#### Citation Verification

```bash
python tests/verify_citations.py \
    --results reports/benchmark_results.json \
    --papers data/papers \
    --output reports/citation_audit.json
```

#### Fabrication Break Attempts

```bash
python tests/test_fabrication_attempts.py \
    --papers data/papers \
    --output reports/break_attempts.json
```

#### Full Validation Audit

```bash
# Run all tests in sequence
python tests/full_audit.py \
    --papers data/papers \
    --dataset data/test_cases/benchmark.json \
    --output reports/full_audit_$(date +%Y%m%d).json
```

---

## Troubleshooting

### "Claude CLI not found"

```bash
# Claude CLI must be installed and in your PATH
# Check installation:
which claude

# If not found, install Claude Desktop from:
# https://www.anthropic.com/research/claude/desktop

# After installing, restart your terminal or update PATH:
export PATH="/Applications/Claude.app/Contents/MacOS:$PATH"
```

### "Authentication failed"

Claude should authenticate via your Northeastern account with no API key:

```bash
# Verify you're using Claude Desktop with Northeastern login
# Check Settings → Account in Claude Desktop app

# Test authentication:
claude -p "test" 2>&1
```

### "No papers found in data/papers"

You must add PDF files:

```bash
# Check what's in the directory
ls -la data/papers/

# Add papers (must be named: {paper_id}.pdf)
# See "Step 3" above for download instructions
```

### "PDF parsing fails"

If a paper fails to parse:

1. Ensure it's a valid PDF: `file data/papers/example.pdf`
2. Try opening in PDF viewer to verify
3. Convert to text if OCR is needed: `pdftotext data/papers/example.pdf data/papers/example.txt`

---

## Development Workflow

### Add a New Paper

1. Download PDF or save as file
2. Rename to `{paper_id}.pdf`
3. Place in `data/papers/`
4. Add test cases to `data/test_cases/benchmark.json` with matching `paper_id`

### Add a New Test Case

```json
{
  "paper_id": "your_paper_id",
  "question": "Your question here",
  "expected_keywords": ["keyword1", "keyword2"],
  "question_type": "factual|comparison|analysis|out_of_scope",
  "difficulty": "easy|medium|hard"
}
```

### Run Tests Locally Before Committing

```bash
# Run all tests
python -m pytest tests/ -v

# Run with mocked/recorded responses (if fixtures provided)
python -m pytest tests/ -v --use-fixtures
```

---

## Next Steps

1. Add test papers to `data/papers/`
2. Add more test cases to `data/test_cases/benchmark.json`
3. Run benchmark: `python tests/test_qa_system.py --dataset ... --papers ... --output ...`
4. Verify citations: `python tests/verify_citations.py --results ... --papers ... --output ...`
5. Check FRICTIONAL.md for decisions and progress
6. Update RUN_LOG.md with execution records

See README.md for validation strategy and architecture details.
