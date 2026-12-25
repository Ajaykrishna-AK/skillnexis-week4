# 2–3 Minute Live Demonstration Script

Use this script to record your required Week 4 walkthrough video (screen recording of `python app.py` running locally).

## Setup Before Recording
```bash
cd week4-ai-study-assistant
pip install -r requirements.txt
python app.py
```
Open `http://127.0.0.1:7860` in your browser.

---

## Timeline (2:45 Total)

### 0:00 – 0:25 · Introduction & Loaded Documents
- Briefly introduce the project: *AI Study & Knowledge Assistant* built for SKILL NEXIS Week 4.
- Mention the **3 preloaded course-note PDFs** (9 pages total):
  1. `01_llm_foundations.pdf`
  2. `02_embeddings_and_retrieval.pdf`
  3. `03_rag_apps_and_eval.pdf`

### 0:25 – 1:15 · Multi-Document Q&A, Citations & Chat History Isolation (`Chat with Notes` tab)
1. Leave scope on **`All Documents`**. Ask:  
   `How do token budgets and chunk sizes work together to keep RAG prompts compact?`  
   → Point out **two different document citations** (`01_llm_foundations.pdf, Page 1` and `02_embeddings_and_retrieval.pdf, Page 2`) and the **latency readout (`ms`)**.
2. Switch scope to **`02_embeddings_and_retrieval.pdf`**. Ask:  
   `Who introduced the Transformer architecture?`  
   → Point out it cleanly returns **`I could not find this in the document`** because chat history and retrieval are **isolated per document scope** (no source leakage from Doc 1).
3. Switch back to **`All Documents`** and ask an absent question:  
   `What is the capital city of Brazil?`  
   → Shows safe abstention again.

### 1:15 – 1:45 · Document Summary (`Summarize Document` tab)
- Select **`02_embeddings_and_retrieval.pdf`** and click **Generate Summary**.
- Highlight the page-by-page bulleted study guide with `[doc, Page N]` citations.

### 1:45 – 2:10 · Five Practice Questions (`Practice Questions (5)` tab)
- Select **`All Documents`** and click **Generate 5 Practice Questions**.
- Expand one `<details>Show Answer</details>` toggle to show the grounded answer and citation.

### 2:10 – 2:30 · Invalid Upload Validation (`Upload Documents` tab)
- Try uploading an unsupported file (e.g., a `.png` image) or an empty `.txt` file.
- Show that the app **safely rejects it** with a clear error message instead of crashing.

### 2:30 – 2:45 · Evaluation Report (`Evaluation Report (20 Qs)` tab)
- Open the tab and highlight: **10/10 direct**, **5/5 multi-passage**, **5/5 absent declined**, **12/15 strict source match**, and **1.85 ms avg latency** (measured offline).
- Wrap up with one sentence on next steps (`--backend sbert` + `GEMINI_API_KEY` / `OPENAI_API_KEY`).
