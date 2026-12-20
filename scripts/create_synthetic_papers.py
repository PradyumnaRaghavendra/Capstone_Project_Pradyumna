"""Create synthetic test papers for validation."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

PAPERS = {
    "attention_is_all_you_need": {
        "title": "Attention Is All You Need",
        "abstract": """We propose a new simple network architecture based solely on attention mechanisms,
dispensing with recurrence and convolutions entirely. The Transformer, as we call it, consists
of an encoder-decoder structure. Experiments on two machine translation tasks show these models
to outperform other architectures.""",
        "content": """
1. Introduction

The dominant sequence transduction models are based on complex recurrent or convolutional neural networks
in an encoder-decoder configuration. The best performing models also connect the encoder and decoder through
an attention mechanism. We propose the Transformer, a model based solely on attention mechanisms, dispensing
with recurrence and convolutions entirely.

2. Background

Self-attention, sometimes called intra-attention, is an attention mechanism relating different positions of
a single sequence in order to compute a representation of the sequence. Self-attention has been used successfully
in a variety of tasks including reading comprehension, abstractive summarization, textual entailment, and
learning task-independent sentence representations.

3. Model Architecture

3.1 Encoder and Decoder Stacks

The encoder maps an input sequence of symbol representations (x1,...,xn) to a sequence of continuous
representations z = (z1,...,zn). Given z, the decoder then generates an output sequence of symbols one
element at a time.

3.2 Multi-Head Attention

MultiHead(Q, K, V) = Concat(head1,...,headh)W^O where headi = Attention(QW_i^Q, KW_i^K, VW_i^V)

This allows the model to attend to information from different representation subspaces at different positions.

3.3 Attention

We call our particular attention mechanism "Scaled Dot-Product Attention". The input consists of queries
and keys of dimension d_k, and values of dimension d_v. We compute the dot products of the query with all
keys, divide each by sqrt(d_k), and apply a softmax function to obtain the weights on the values.

Attention(Q, K, V) = softmax(QK^T / sqrt(d_k))V

4. Why Self-Attention

Self-attention could yield more interpretable models. We can inspect attention distributions from heads and
notice that the model clearly learns to perform different kinds of reasoning.

5. Training

5.1 Training Data and Batching

We trained on the standard WMT 2014 English-German dataset comprising about 4.5 million sentence pairs.
Sentences were encoded using byte-pair encoding, which has a shared vocabulary of about 37000 tokens.

5.2 Hardware and Schedule

We trained the base models on 8 NVIDIA P100 GPUs. Each training step took about 0.4 seconds. The base models
took approximately 100,000 steps, or 12 hours.

6. Results

The Transformer achieves 28.4 BLEU on the WMT 2014 English-German translation task, surpassing the best
previously reported models. On the WMT 2014 English-French translation task, our model establishes a new
single-model state-of-the-art BLEU score of 41.0, outperforming all of the previously published combined models.

7. Conclusion

In this work, we presented the Transformer, the first sequence transduction model based entirely on attention,
replacing the recurrent layers most commonly used in encoder-decoder architectures with multi-headed self-attention.
""",
    },
    "bert": {
        "title": "BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding",
        "abstract": """We introduce BERT, a new method of pre-training language representations that obtains
state-of-the-art results on a wide array of Natural Language Processing tasks. Unlike previous work, which looked
at language modeling as a single-direction task, BERT is designed to pre-train deep bidirectional representations
by jointly conditioning on both left and right context in all layers.""",
        "content": """
1. Introduction

Language model pre-training has been shown to be effective for improving many NLP tasks. These include sentence-level
tasks such as natural language inference and paraphrase detection, and token-level tasks such as named entity recognition
and question answering.

There are two existing strategies for applying pre-trained language representations to downstream tasks: feature-based and
fine-tuning. The feature-based approach uses task-specific architectures that include the pre-trained representations. The
fine-tuning approach introduces minimal task-specific parameters, and is trained on the downstream tasks by simply fine-tuning
the pre-trained parameters.

2. Related Work

2.1 Unsupervised Feature-based Approaches

Learning word embeddings has been shown to be useful across many NLP tasks. These approaches continue to improve, with methods
like word2vec, GloVe, and fastText.

2.2 Unsupervised Fine-tuning Approaches

As with feature-based methods, the first works in this direction only used left-to-right language models. The OpenAI GPT model
was trained on a large corpus and adapted for downstream tasks via minimal fine-tuning.

2.3 Transfer Learning from Supervised Data

Transfer learning has also been shown to be effective when large supervised datasets are available, particularly for tasks
requiring sentence-level classification or similarity.

3. BERT

3.1 Pre-training BERT

The BERT training procedure consists of two stages: pre-training and fine-tuning. Pre-training is performed on unlabeled data
with the objective function defined below. For fine-tuning, the BERT model is first initialized with the pre-trained parameters,
and all of the parameters are fine-tuned using labeled data from downstream tasks.

3.2 Model Architecture

BERT uses a bidirectional Transformer. The architecture is identical to the Transformer as described in Vaswani et al., except
for the use of bidirectional self-attention.

3.3 Pre-training Tasks

Task 1: Masked LM

We randomly mask 15% of the word pieces in each sequence. We then predict these masked word pieces. Unlike left-to-right language
model pre-training, our approach allows each token to indirectly "see" itself, allowing the model to predict a masked word by
using context from both the left and right.

Task 2: Next Sentence Prediction

Many important downstream tasks such as Question Answering and Natural Language Inference are based on understanding the
relationship between two sentences. To train a model that understands sentence relationships, we pre-train for a binarized
next sentence prediction task.

4. Fine-tuning Procedure

The fine-tuning procedure is straightforward. For most tasks, we simply plug in the task-specific inputs and outputs into BERT
and fine-tune all the parameters end-to-end. At the input, sentence A and sentence B from pre-training are analogous to sentence
pairs in classification tasks, paraphrase pairs, and question-answer pairs, respectively.

5. Experiments

5.1 GLUE Results

BERT achieves new state-of-the-art results on 11 downstream tasks. For the small set of GLUE tasks where test set annotations
were available, we also report those numbers.

5.2 SQuAD 1.1 Results

The Stanford Question Answering Dataset (SQuAD) is a 100,000 question-answer pair dataset. We fine-tune BERT on the SQuAD 1.1
task, and achieve a new state-of-the-art result.

6. Ablation Studies

6.1 Effect of Pre-training Tasks

We demonstrate the importance of both pre-training tasks. We used a bidirectional model and trained for 1M steps. We trained
multiple BERT models on a subset of the Wikipedia corpus for 1M steps.

6.2 Effect of Model Size

We trained a number of BERT models on the same data with different numbers of layers, hidden units, and attention heads. We
chose these architectures to be close to the size of BERT-large.

7. Conclusion

We have shown that large-scale pre-trained language representations eliminate the acute need for many heavily-engineered
task-specific architectures. BERT is the first fine-tuning based representation model that achieves state-of-the-art performance
on a large suite of sentence-level and token-level tasks.
""",
    },
    "gpt2": {
        "title": "Language Models are Unsupervised Multitask Learners",
        "abstract": """The ability of language models to perform down-stream tasks in a zero-shot setting
has been limited and to be able to even achieve this, they have required task-specific fine-tuning on many examples.
In this paper, we show that language models begin to learn these tasks without any explicit supervision when trained
on a new dataset of Internet text which is an order of magnitude larger than previously utilized.""",
        "content": """
1. Introduction

Language models have been shown to be useful for many downstream NLP tasks. By modeling a task as a sequence
prediction problem, we can use the conditional independence assumptions of language models to cast the supervised
task as an unsupervised language modeling problem.

A single language model can be used to accomplish many different tasks when conditioned on suitable instructions.
This multitask capacity could be leveraged in a few different ways.

2. Related Work

Work on language models dates back decades, but recent advances in scale have led to breakthroughs in performance
across many downstream tasks. Architectures like the Transformer have enabled training much larger models than
previously possible.

3. Approach

3.1 Data

We collected a new dataset, WebText, by scraping all outbound links from Reddit which received at least 3 upvotes.
This dataset contains the text of 45 million web pages totaling 40GB of text.

3.2 Input Representation

We use the byte pair encoding (BPE) tokenizer. BPE is a compression algorithm which finds the most common pair of
bytes in a text corpus and merges them into a new byte. This process is repeated until a fixed vocabulary size is
reached.

3.3 Model

We trained a 1.5B parameter transformer language model on our WebText dataset. The model uses a multi-layer
transformer architecture with 48 layers, 1600 hidden units per layer, and 25 attention heads per layer.

4. Experiments and Results

4.1 Language Modeling

We evaluate our model on standard language modeling benchmarks. We achieve state-of-the-art results on several
benchmarks including WikiText-103 and LAMBADA.

4.2 Machine Translation

Despite machine translation being a supervised task, our language model achieves reasonable results when asked
to translate between languages. For English to French, it achieves approximately 25 BLEU on the newstest2014 test set.

4.3 Question Answering

We ask our model questions in a natural way and measure how often it answers correctly. On the RACE reading comprehension
dataset, our model achieves reasonable performance despite not being trained on this task.

4.4 Summarization

We ask our model to summarize articles by conditioning on "TL;DR:" (a common internet shorthand for "Too Long; Didn't Read").
The model generates reasonable summaries despite having no explicit supervision.

5. Zero-Shot Transfer

GPT-2 demonstrates strong zero-shot transfer capabilities. The model can perform many downstream tasks when simply given the
appropriate context, without any task-specific fine-tuning.

6. Limitations and Future Work

While the results are promising, there are still many limitations. For some tasks, our model's performance still lags behind
task-specific fine-tuned models. Future work includes scaling to even larger models and datasets.

7. Conclusion

We have shown that language models trained on a diverse, large-scale corpus of internet text can perform many downstream tasks
in a zero-shot fashion. This suggests that large-scale language models may be a promising path forward for natural language processing.
""",
    },
}


def create_pdf_with_text(filename: str, title: str, abstract: str, content: str):
    """Create a simple PDF from text."""
    c = canvas.Canvas(filename, pagesize=letter)
    width, height = letter

    y = height - 50
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, y, title)

    y -= 30
    c.setFont("Helvetica-Oblique", 10)
    c.drawString(50, y, "Abstract")
    y -= 15
    c.setFont("Helvetica", 9)
    for line in abstract.split("\n"):
        if y < 50:
            c.showPage()
            y = height - 50
        c.drawString(60, y, line.strip())
        y -= 12

    y -= 20
    c.setFont("Helvetica", 9)
    for line in content.split("\n"):
        if y < 50:
            c.showPage()
            y = height - 50
        c.drawString(50, y, line.strip()[:80])
        y -= 10

    c.save()


if __name__ == "__main__":
    papers_dir = Path(__file__).parent.parent / "data" / "papers"
    papers_dir.mkdir(parents=True, exist_ok=True)

    for paper_id, paper_data in PAPERS.items():
        pdf_path = papers_dir / f"{paper_id}.pdf"
        create_pdf_with_text(
            str(pdf_path),
            paper_data["title"],
            paper_data["abstract"],
            paper_data["content"],
        )
        print(f"✓ Created {paper_id}.pdf")

    print(f"\nAll papers created in {papers_dir}")
