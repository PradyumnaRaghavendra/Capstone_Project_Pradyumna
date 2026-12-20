# DATA_SOURCES.md — Where to Get Test Papers

## Public Sources for Research Papers

### ArXiv (Free, No Registration)

ArXiv hosts preprints of research papers in computer science and related fields.

```bash
# Download a specific paper by ID (find at arxiv.org)
# Example: https://arxiv.org/abs/1706.03762 (Attention Is All You Need)

curl https://arxiv.org/pdf/1706.03762.pdf -o data/papers/attention_is_all_you_need.pdf
```

**How to find papers**:
1. Go to https://arxiv.org
2. Browse by category (cs.CL, cs.LG, cs.AI, etc.)
3. Find paper you like
4. URL format: `https://arxiv.org/abs/YYMM.NNNNN`
5. PDF URL: `https://arxiv.org/pdf/YYMM.NNNNN.pdf`

### OpenReview (Academic Conferences)

OpenReview hosts papers from major ML conferences (NeurIPS, ICLR, ACL, EMNLP, etc.)

```bash
# Papers are available at openreview.net
# Example: https://openreview.net/pdf?id=...

# Download link is usually in the PDF panel on the paper page
```

### Google Scholar

Google Scholar indexes papers from various publishers.

```bash
# Go to: https://scholar.google.com
# Search for a paper
# Click "PDF" link if available (often links to arXiv or publisher)
```

### SSRN, Papers.ssrn.com

Social Science Research Network has working papers and preprints.

---

## Recommended Test Papers (Computer Science)

### NLP / Foundation Models

1. **Attention Is All You Need** (Transformer)
   - ID: 1706.03762
   - URL: https://arxiv.org/pdf/1706.03762.pdf
   - Use: Foundational architecture paper, well-cited, clear structure

2. **BERT: Pre-training of Deep Bidirectional Transformers**
   - ID: 1810.04805
   - URL: https://arxiv.org/pdf/1810.04805.pdf

3. **Language Models are Unsupervised Multitask Learners** (GPT-2)
   - ID: 1902.08954
   - URL: https://arxiv.org/pdf/1902.08954.pdf

### Computer Vision

1. **ImageNet-21k Pretraining for the Masses** (ViT)
   - From: OpenReview / ICLR 2022

### ML Systems

1. **Federated Learning: Challenges, Methods, and Future Directions**
   - Educational survey paper

---

## How to Add Papers to Your Test Set

### Step 1: Download Paper

```bash
# Download and save with descriptive name
curl https://arxiv.org/pdf/1706.03762.pdf -o data/papers/attention_is_all_you_need.pdf

# Note: filename becomes paper_id (without .pdf)
# In this case: paper_id = "attention_is_all_you_need"
```

### Step 2: Create Test Cases

Add entries to `data/test_cases/benchmark.json`:

```json
{
  "paper_id": "attention_is_all_you_need",
  "question": "What is the main architectural innovation?",
  "expected_keywords": ["attention", "mechanism"],
  "question_type": "factual",
  "difficulty": "easy"
}
```

### Step 3: Annotate Ground Truth (Optional)

For more rigorous validation, manually annotate correct answers:

```json
{
  "paper_id": "attention_is_all_you_need",
  "question": "What is the main architectural innovation?",
  "correct_citations": [
    {
      "passage": "We propose the Transformer, a model based solely on attention mechanisms",
      "source": "Abstract",
      "confidence": 1.0
    }
  ],
  "expected_keywords": ["attention", "mechanism"],
  "question_type": "factual",
  "difficulty": "easy"
}
```

---

## Bulk Download Scripts

### Download Multiple Papers from ArXiv

```bash
#!/bin/bash
# save as: scripts/download_papers.sh

PAPERS=(
  "1706.03762:attention_is_all_you_need"
  "1810.04805:bert"
  "1902.08954:gpt2"
)

mkdir -p data/papers

for paper in "${PAPERS[@]}"; do
  IFS=':' read -r arxiv_id filename <<< "$paper"
  echo "Downloading $filename..."
  curl https://arxiv.org/pdf/${arxiv_id}.pdf -o data/papers/${filename}.pdf
done

echo "Done! Papers saved to data/papers/"
```

---

## Copyright & Usage

**ArXiv papers**: Generally free to use for research. Check individual paper licenses.

**Publisher papers**: Some are open access, others require institutional access or purchase. Many authors put preprints on ArXiv or personal websites.

**Usage for validation**: Using papers for testing a Q&A system is fair use for research. If publishing results, cite the papers appropriately.

---

## Synthetic/Test Papers

If you don't have access to real papers, you can create minimal synthetic papers for testing:

```python
# Example: Create a minimal synthetic paper
test_paper_text = """
Title: A Novel Machine Learning Approach

Abstract:
We propose a new machine learning approach called XYZ. 
Our method achieves state-of-the-art results on benchmark datasets.

Introduction:
Previous methods have limitations. Our work addresses these by...

Method:
Our approach consists of three main components:
1. Data preprocessing
2. Model training
3. Evaluation

Conclusion:
We have demonstrated that XYZ is effective. Future work includes...
"""

# Save to PDF or text file for testing
```

---

## Checklist for Adding Papers

- [ ] Paper downloaded and saved as `data/papers/{paper_id}.pdf`
- [ ] Paper is in English and PDF format
- [ ] Paper ID matches filename (no .pdf extension)
- [ ] Test cases added to `data/test_cases/benchmark.json` with matching paper_id
- [ ] At least 3 questions per paper (easy, medium, hard)
- [ ] Questions are answerable from the paper content
- [ ] Ground truth citations annotated (optional but recommended)

---

## Questions?

See README.md for validation strategy. See SETUP.md for running tests.
