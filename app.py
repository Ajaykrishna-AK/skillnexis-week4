"""Week 4 Major Project: AI Study & Knowledge Assistant (Gradio Web UI).

Launch locally:
    pip install -r requirements.txt
    python app.py

Features:
- Multi-document RAG chat (3 sample course-note PDFs preloaded)
- Document scope filter with isolated chat histories (prevents source mixing)
- Source citations formatted as [document_name, Page X] + latency readout (ms)
- Safe abstention: "I could not find this in the document"
- Document summarization tab
- 5 grounded practice questions tab
- Upload tab with validation for unsupported, empty, corrupted, or scanned files
- Embedded 20-question Assignment 4 evaluation report tab
"""

from __future__ import annotations

import inspect
import os
import shutil
import sys
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from assistant_core import StudyAssistant, UploadValidationError

DATA_DIR = ROOT / "data"
EVAL_REPORT_PATH = ROOT / "results" / "assignment4_evaluation.md"

SAMPLE_DOCS = sorted(
    str(p) for p in DATA_DIR.glob("*") if p.suffix.lower() in {".pdf", ".txt", ".md"}
)

# Default to instant offline TF-IDF backend so startup never hangs downloading weights.
# Set RAG_BACKEND=sbert to enable Sentence-Transformers (all-MiniLM-L6-v2).
DEFAULT_BACKEND = os.environ.get("RAG_BACKEND", "tfidf")
assistant = StudyAssistant(
    doc_paths=SAMPLE_DOCS,
    chunk_size_words=75,
    overlap_words=15,
    backend=DEFAULT_BACKEND,
)


def scope_choices() -> List[str]:
    return ["All Documents"] + assistant.list_documents()


def format_history_for_chatbot(scope: str) -> List[Dict[str, str]]:
    """Return Gradio messages-format chat history strictly for the active scope."""
    msgs: List[Dict[str, str]] = []
    for turn in assistant.get_history(scope):
        msgs.append({"role": "user", "content": turn["question"]})
        footer = f"\n\n**Sources:** {turn['sources']}"
        msgs.append({"role": "assistant", "content": turn["answer"] + footer})
    return msgs


def handle_chat(message: str, scope: str) -> Tuple[str, List[Dict[str, str]], str]:
    if not (message or "").strip():
        return "", format_history_for_chatbot(scope), "Please enter a question."
    try:
        resp = assistant.ask(message, scope=scope, top_k=4, use_llm=True, record_history=True)
        flag_note = " | Prompt-injection text neutralized" if resp.injection_flagged else ""
        status = (
            f"Scope: `{resp.scope}` | Latency: **{resp.total_ms:.1f} ms** "
            f"(retrieval {resp.retrieval_ms:.1f} ms, generation {resp.generation_ms:.1f} ms) | "
            f"Top score: `{resp.top_score:.3f}` | Backend: `{resp.backend}` / `{resp.generator}`{flag_note}"
        )
        return "", format_history_for_chatbot(scope), status
    except Exception as exc:
        return "", format_history_for_chatbot(scope), f"Error: {exc}"


def handle_scope_change(scope: str) -> Tuple[List[Dict[str, str]], str]:
    count = len(assistant.get_history(scope))
    return (
        format_history_for_chatbot(scope),
        f"Switched active source scope to **`{scope}`** ({count} prior turn(s) in this scope; other documents isolated).",
    )


def handle_clear(scope: str) -> Tuple[List[Dict[str, str]], str]:
    assistant.clear_history(scope)
    return [], f"Cleared chat history for scope **`{scope}`**."


def handle_summary(doc_name: str) -> str:
    if not doc_name:
        return "Please select a document."
    try:
        return assistant.summarize_document(doc_name, use_llm=True)
    except Exception as exc:
        return f"Could not summarize document: {exc}"


def handle_practice_questions(scope: str) -> str:
    try:
        questions = assistant.generate_practice_questions(scope=scope, count=5, use_llm=True)
        if not questions:
            return "No practice questions could be generated from the selected scope."
        lines = [f"### 5 Practice Questions ({scope})", ""]
        for pq in questions:
            lines.append(f"**Q{pq.number}.** {pq.question}")
            lines.append(f"<details><summary>Show Answer</summary>\n\n{pq.suggested_answer}\n\n</details>")
            lines.append("")
        return "\n".join(lines)
    except Exception as exc:
        return f"Error generating practice questions: {exc}"


def handle_upload(file_obj) -> Tuple[str, object, object, object]:
    import gradio as gr

    if file_obj is None:
        return (
            "No file selected.",
            gr.update(choices=scope_choices()),
            gr.update(choices=assistant.list_documents()),
            gr.update(choices=scope_choices()),
        )

    src_path = Path(file_obj if isinstance(file_obj, (str, Path)) else file_obj.name)
    dest_path = DATA_DIR / src_path.name
    try:
        # Validate in place BEFORE copying into data/
        msg = assistant.add_document(src_path)
        if src_path.resolve() != dest_path.resolve():
            shutil.copy2(src_path, dest_path)
        loaded = ", ".join(assistant.list_documents())
        status = f"**Upload accepted:** {msg}\n\n**Loaded documents ({len(assistant.list_documents())}):** {loaded}"
    except UploadValidationError as exc:
        status = f"**Upload rejected:** {exc}"
    except Exception as exc:
        status = f"**Unexpected upload error:** {exc}"

    return (
        status,
        gr.update(choices=scope_choices()),
        gr.update(choices=assistant.list_documents()),
        gr.update(choices=scope_choices()),
    )


def load_eval_markdown() -> str:
    if EVAL_REPORT_PATH.exists():
        return EVAL_REPORT_PATH.read_text(encoding="utf-8")
    return "Run `python src/run_assignment4_eval.py` to generate the 20-question evaluation report."


def build_ui():
    import gradio as gr

    docs = assistant.list_documents()
    with gr.Blocks(title="AI Study & Knowledge Assistant — Week 4") as demo:
        gr.Markdown(
            "# AI Study & Knowledge Assistant\n"
            "**SKILL NEXIS · Week 4 Major Project** — Multi-document RAG with source citations, "
            "isolated chat histories, summarization, 5 practice questions, upload validation, and evaluation report."
        )

        with gr.Tab("Chat with Notes"):
            with gr.Row():
                scope_dd = gr.Dropdown(
                    choices=scope_choices(),
                    value="All Documents",
                    label="Document Scope (isolates chat history per source)",
                )
                clear_btn = gr.Button("Clear Scope History", variant="secondary")

            chatbot_kwargs = {"height": 420, "label": "Study Assistant"}
            if "type" in inspect.signature(gr.Chatbot.__init__).parameters:
                chatbot_kwargs["type"] = "messages"
            chatbot = gr.Chatbot(**chatbot_kwargs)
            with gr.Row():
                msg_box = gr.Textbox(
                    placeholder="Ask a question about your course notes...",
                    label="Your Question",
                    scale=4,
                )
                send_btn = gr.Button("Ask", variant="primary", scale=1)
            status_md = gr.Markdown(
                f"Loaded **{len(docs)}** documents ({len(assistant.chunks)} chunks). "
                f"Backend: `{assistant.embedder.name}`."
            )

            gr.Examples(
                examples=[
                    ["Who introduced the Transformer architecture and in what year?", "All Documents"],
                    ["What is the formula for cosine similarity?", "02_embeddings_and_retrieval.pdf"],
                    ["How do RAG and fine-tuning differ when using LoRA?", "All Documents"],
                    ["What is the capital city of Brazil?", "All Documents"],
                ],
                inputs=[msg_box, scope_dd],
            )

            send_btn.click(handle_chat, [msg_box, scope_dd], [msg_box, chatbot, status_md])
            msg_box.submit(handle_chat, [msg_box, scope_dd], [msg_box, chatbot, status_md])
            scope_dd.change(handle_scope_change, [scope_dd], [chatbot, status_md])
            clear_btn.click(handle_clear, [scope_dd], [chatbot, status_md])

        with gr.Tab("Summarize Document"):
            sum_doc = gr.Dropdown(choices=docs, value=docs[0] if docs else None, label="Select Document")
            sum_btn = gr.Button("Generate Summary", variant="primary")
            sum_out = gr.Markdown()
            sum_btn.click(handle_summary, [sum_doc], [sum_out])

        with gr.Tab("Practice Questions (5)"):
            pq_scope = gr.Dropdown(choices=scope_choices(), value="All Documents", label="Select Source Material")
            pq_btn = gr.Button("Generate 5 Practice Questions", variant="primary")
            pq_out = gr.Markdown()
            pq_btn.click(handle_practice_questions, [pq_scope], [pq_out])

        with gr.Tab("Upload Documents"):
            gr.Markdown(
                "Upload additional text-based course notes (`.pdf`, `.txt`, or `.md`, max 20 MB). "
                "Unsupported file types, empty files, corrupted PDFs, and scanned image-only PDFs are safely rejected."
            )
            uploader = gr.File(label="Upload Study Document", file_types=[".pdf", ".txt", ".md"])
            upload_btn = gr.Button("Validate & Index Upload", variant="primary")
            upload_status = gr.Markdown(f"**Currently loaded ({len(docs)}):** {', '.join(docs)}")
            upload_btn.click(handle_upload, [uploader], [upload_status, scope_dd, sum_doc, pq_scope])

        with gr.Tab("Evaluation Report (20 Qs)"):
            gr.Markdown(load_eval_markdown())

    return demo


if __name__ == "__main__":
    try:
        import gradio  # noqa: F401
    except ModuleNotFoundError as exc:
        if exc.name == "gradio":
            print(
                "Gradio is not installed in this environment.\n"
                "Install dependencies and launch the UI with:\n"
                "    pip install -r requirements.txt\n"
                "    python app.py\n"
                "Or run the offline CLI verification:\n"
                "    python src/run_assignment4_eval.py\n"
                "    python src/run_demo_cli.py"
            )
            raise SystemExit(1)
        print(f"Gradio failed to import due to a missing dependency: {exc}")
        raise SystemExit(1)
    except ImportError as exc:
        print(f"Gradio is installed, but failed to load: {exc}")
        raise SystemExit(1)

    app = build_ui()
    app.launch(server_name="127.0.0.1", server_port=7860, show_error=True, inbrowser=True)
