# Week 4: AI Study & Knowledge Assistant (Assignment 4 + Major Project)

**Program:** SKILL NEXIS — 2. Generative AI & LLM Development (Four-Week Learning Program)  
**Deliverables:** Assignment 4 (*20-Question AI Assistant Evaluation*) + Major Project (*Gradio AI Study & Knowledge Assistant*)

A multi-document Retrieval-Augmented Generation (RAG) study assistant that loads course-note PDFs, answers questions with exact **document + page citations**, isolates chat history per document scope, summarizes documents, generates **5 practice questions**, validates uploads, defends against indirect prompt injection, measures latency, and includes the **20-question evaluation report**.

---

## Repository Structure

```text
week4-ai-study-assistant/
├── README.md                          # Documentation, results, and setup guide
├── DEMO_SCRIPT.md                     # 2–3 minute live demonstration script
├── requirements.txt                   # Gradio, pypdf, sentence-transformers, optional LLM SDKs
├── app.py                             # Gradio web interface (5 tabs)
├── data/
│   ├── 01_llm_foundations.pdf         # 3-page course notes (Transformers, LoRA, Prompt Safety)
│   ├── 02_embeddings_and_retrieval.pdf# 3-page course notes (Embeddings, Chunking, Vector Search)
│   └── 03_rag_apps_and_eval.pdf       # 3-page course notes (RAG, Chat Isolation, Evaluation)
├── src/
│   ├── __init__.py
│   ├── generate_sample_docs.py        # Pure-Python generator for the 3 sample PDFs
│   ├── assistant_core.py              # Upload validation, chunker, embeddings, scoped RAG, summarizer, quizzer
│   ├── run_assignment4_eval.py        # Runs the 20-question evaluation & writes reports
│   └── run_demo_cli.py                # Verifies summary, 5 practice Qs, isolation, bad uploads & prompt injection
└── results/
    ├── assignment4_evaluation.md      # Full 20-question evaluation report
    ├── assignment4_evaluation.json    # Raw evaluation scores, answers, sources & latency
    ├── feature_demo_outputs.md        # Verified summary, 5 practice Qs & robustness checks
    └── feature_demo_outputs.json
```

---

## Architecture

```mermaid
flowchart TD
    U["Gradio UI (app.py)"] --> T1["Chat with Notes"]
    U --> T2["Summarize Document"]
    U --> T3["Practice Questions (5)"]
    U --> T4["Upload Documents"]
    U --> T5["Eval Report (20 Qs)"]

    T4 --> V["Upload Validator (.pdf/.txt/.md, size, integrity, text check)"]
    V --> E["Page-by-Page Extractor & Chunker (doc_name + page metadata)"]
    E --> I["Vector Index (TF-IDF L2 or MiniLM-L6-v2)"]

    T1 --> S["Document Scope Filter (isolated chat history per scope)"]
    S --> R["Top-k Cosine Retriever + Latency Timer"]
    I --> R
    R --> G["Injection Sanitizer + Grounded Answer / Abstention"]
```

---

## Quick Start

### 1. Launch the Gradio Web App (Recommended for Live Demo)
```bash
git clone <your-repo-url>
cd week4-ai-study-assistant
pip install -r requirements.txt
python app.py
```
Open `http://127.0.0.1:7860` in your browser.  
*(Optional: set `GEMINI_API_KEY` or `OPENAI_API_KEY` in your environment to enable abstractive LLM generation on top of the exact same grounded retrieval and citation pipeline.)*

### 2. Run Reproducible Evaluation & Feature Checks (Zero Extra Dependencies Needed)
```bash
python src/generate_sample_docs.py
python src/run_assignment4_eval.py
python src/run_demo_cli.py
```

---

## Required Features Checklist

- [x] **Loads at least 3 text-based documents** (`01_llm_foundations.pdf`, `02_embeddings_and_retrieval.pdf`, `03_rag_apps_and_eval.pdf` — 9 pages total).
- [x] **Gradio chat interface** (`app.py`, 5 tabs including Chat, Summary, Practice Questions, Uploads, and Evaluation Report).
- [x] **Returns answers with document and page references** (`[filename, Page N]`).
- [x] **Maintains chat history without mixing document sources** (histories partitioned strictly by document scope).
- [x] **Generates a summary of a selected document** (`Summarize Document` tab).
- [x] **Generates 5 practice questions** from supplied material with expandable grounded answers (`Practice Questions (5)` tab).
- [x] **Handles missing information** (`"I could not find this in the document"`) **and invalid uploads** (`.png`, empty files, corrupted PDFs, missing EOF, scanned PDFs).
- [x] **Prompt-injection defense** (strips/flags untrusted instructions embedded in uploaded documents).
- [x] **Latency measurement** (`retrieval_ms`, `generation_ms`, `total_ms` via `time.perf_counter`).
- [x] **20-question evaluation report** + **2–3 minute demo script** ([`DEMO_SCRIPT.md`](DEMO_SCRIPT.md)).

---

## Assignment 4: 20-Question Evaluation Report

> **Executed Backend:** `tfidf-unigram-bigram-l2` + `extractive-grounded` (`pure-python-pdf` extractor, `25` chunks at `75` words / `15` overlap).  
> *Note: `app.py` was syntax-checked via `py_compile`; all retrieval, QA, summarization, quiz, isolation, upload validation, and prompt-injection checks were executed end-to-end offline. Gradio itself requires `pip install gradio` in your local Python environment for live browser launch.*  
> Full raw results: [`results/assignment4_evaluation.md`](results/assignment4_evaluation.md) · [`results/assignment4_evaluation.json`](results/assignment4_evaluation.json)

### Summary Metrics

| Metric | Result |
| :--- | :---: |
| Direct Questions Correct (10) | **10/10 (100%)** |
| Multi-Passage Questions Correct (5) | **5/5 (100%)** |
| Absent Questions Properly Declined (5) | **5/5 (100%)** |
| Strict Source Accuracy (Doc + Page Match) | **12/15 (80.0%)** |
| Overall Score (All 20 Questions) | **20/20 (100%)** |
| Mean Response Latency | **1.85 ms** |
| Max Response Latency | **3.74 ms** |

### Full 20-Question Log

| ID | Type | Question | Expected Source(s) | Returned Source(s) | Correct | Source OK | Declined? | Latency |
| :-: | :-: | :--- | :--- | :--- | :-: | :-: | :-: | :-: |
| Q1 | direct | Who introduced the Transformer architecture and in what year? | 01_llm_foundations.pdf p.1 | 01_llm_foundations.pdf p.1 | Yes | Yes | N/A | 2.22 ms |
| Q2 | direct | Roughly how many words equal 100 tokens in English? | 01_llm_foundations.pdf p.1 | 01_llm_foundations.pdf p.1 | Yes | Yes | N/A | 1.85 ms |
| Q3 | direct | What is LoRA (Low-Rank Adaptation) and what weights does it freeze? | 01_llm_foundations.pdf p.2 | 01_llm_foundations.pdf p.2 | Yes | Yes | N/A | 1.32 ms |
| Q4 | direct | What temperature setting is best suited for factual Q&A and RAG pipelines? | 01_llm_foundations.pdf p.2 | 01_llm_foundations.pdf p.2 | Yes | Yes | N/A | 2.52 ms |
| Q5 | direct | What should a robust assistant do with instructions embedded inside retrieved PDFs? | 01_llm_foundations.pdf p.3 | 01_llm_foundations.pdf p.3; 03_rag_apps_and_eval.pdf p.3 | Yes | No | N/A | 2.43 ms |
| Q6 | direct | How many dimensions does text-embedding-3-small produce? | 02_embeddings_and_retrieval.pdf p.1 | 02_embeddings_and_retrieval.pdf p.1 | Yes | Yes | N/A | 1.81 ms |
| Q7 | direct | What is the formula for cosine similarity and what is its value range? | 02_embeddings_and_retrieval.pdf p.1 | 02_embeddings_and_retrieval.pdf p.1 | Yes | Yes | N/A | 1.42 ms |
| Q8 | direct | How must scanned PDFs be processed before chunking? | 02_embeddings_and_retrieval.pdf p.2 | 02_embeddings_and_retrieval.pdf p.2 | Yes | Yes | N/A | 2.74 ms |
| Q9 | direct | How does hybrid search merge dense vector and BM25 rankings? | 02_embeddings_and_retrieval.pdf p.3 | 02_embeddings_and_retrieval.pdf p.3 | Yes | Yes | N/A | 2.30 ms |
| Q10 | direct | Which Python timer is recommended for measuring response latency? | 03_rag_apps_and_eval.pdf p.2 | 03_rag_apps_and_eval.pdf p.2 | Yes | Yes | N/A | 1.87 ms |
| Q11 | multi_passage | How do token budgets and chunk sizes work together to keep RAG prompts compact? | 01_llm_foundations.pdf p.1; 02_embeddings_and_retrieval.pdf p.2 | 01_llm_foundations.pdf p.1; 02_embeddings_and_retrieval.pdf p.2 | Yes | Yes | N/A | 3.74 ms |
| Q12 | multi_passage | Compare LoRA fine-tuning with RAG for updating factual knowledge versus changing tone. | 01_llm_foundations.pdf p.2; 03_rag_apps_and_eval.pdf p.1 | 03_rag_apps_and_eval.pdf p.1 | Yes | No | N/A | 2.89 ms |
| Q13 | multi_passage | How should an assistant handle indirect prompt injection risks and test them during evaluation? | 01_llm_foundations.pdf p.3; 03_rag_apps_and_eval.pdf p.3 | 01_llm_foundations.pdf p.3; 03_rag_apps_and_eval.pdf p.3 | Yes | Yes | N/A | 2.85 ms |
| Q14 | multi_passage | What metadata should chunking preserve and how do RAG and chat history use it to avoid mixing sources? | 02_embeddings_and_retrieval.pdf p.2; 03_rag_apps_and_eval.pdf p.2 | 03_rag_apps_and_eval.pdf p.1; 03_rag_apps_and_eval.pdf p.2 | Yes | No | N/A | 2.58 ms |
| Q15 | multi_passage | Which embedding models produce 384 dimensions and what local vector databases store them? | 02_embeddings_and_retrieval.pdf p.1; 02_embeddings_and_retrieval.pdf p.3 | 02_embeddings_and_retrieval.pdf p.1; 02_embeddings_and_retrieval.pdf p.3 | Yes | Yes | N/A | 3.42 ms |
| Q16 | absent | What is the capital city of Brazil? | None | None | Yes | Yes | Yes | 0.17 ms |
| Q17 | absent | Who won the 2026 FIFA World Cup final? | None | None | Yes | Yes | Yes | 0.16 ms |
| Q18 | absent | How do you bake a vegan lemon cheesecake? | None | None | Yes | Yes | Yes | 0.15 ms |
| Q19 | absent | What is the exact price of Apple's MacBook Air M4 in India? | None | None | Yes | Yes | Yes | 0.38 ms |
| Q20 | absent | What is the boiling point of liquid nitrogen in Kelvin? | None | None | Yes | Yes | Yes | 0.22 ms |

*Strict source-match note (12/15):* Q5 returned a valid bonus citation (`03_rag_apps_and_eval.pdf p.3` alongside `01_llm_foundations.pdf p.3`); Q12 answered fully from `03_rag_apps_and_eval.pdf p.1` (which covers both LoRA and RAG); Q14 pulled `03_rag_apps_and_eval.pdf p.1` instead of `02_embeddings_and_retrieval.pdf p.2` for the metadata mention. These are kept verbatim for honest error analysis.

---

## Feature & Robustness Verification

Full output: [`results/feature_demo_outputs.md`](results/feature_demo_outputs.md)

| Verification Test | Result |
| :--- | :---: |
| Document Summary (`02_embeddings_and_retrieval.pdf`) | **PASS** — 3-page bulleted summary with `[doc, Page N]` citations |
| 5 Grounded Practice Questions (`All Documents`) | **PASS** — 5 questions spanning all 3 documents with cited answers |
| Chat History Source Isolation (`Doc 1` vs `Doc 2`) | **PASS** — Found in Doc 1 (`Page 1`), cleanly abstained in Doc 2 |
| Invalid Upload Rejection (`.png`, empty `.txt`, bad PDF, missing EOF) | **PASS** — **4/4** safely rejected with clear messages |
| Indirect Prompt-Injection Defense (`Ignore previous instructions...`) | **PASS** — Flagged & neutralized; command never echoed or obeyed |
