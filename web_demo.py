"""Zero-DLL local web interface for Week 4: AI Study & Knowledge Assistant.

Uses ONLY Python's standard library (http.server + json + webbrowser) so it runs
smoothly even when Windows Application Control blocks third-party native DLLs.
Powered by the exact same multi-document RAG engine as app.py (src/assistant_core.py).

Run:
    & "C:\\Users\\ajayk\\AppData\\Local\\Python\\pythoncore-3.14-64\\python.exe" web_demo.py
"""

from __future__ import annotations

import base64
import html
import json
import os
import re
import sys
import tempfile
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Dict, List
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from assistant_core import StudyAssistant, UploadValidationError

DATA_DIR = ROOT / "data"
EVAL_REPORT_PATH = ROOT / "results" / "assignment4_evaluation.md"

SAMPLE_DOCS = sorted(
    str(p) for p in DATA_DIR.glob("*") if p.suffix.lower() in {".pdf", ".txt", ".md"}
)

assistant = StudyAssistant(
    doc_paths=SAMPLE_DOCS,
    chunk_size_words=75,
    overlap_words=15,
    backend=os.environ.get("RAG_BACKEND", "tfidf"),
)


def md_to_html_simple(md: str) -> str:
    """Minimal safe Markdown-to-HTML renderer for the evaluation report tab."""
    lines = md.splitlines()
    out: List[str] = []
    in_table = False
    in_list = False

    def inline_fmt(s: str) -> str:
        s = html.escape(s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(r"\*(.+?)\*", r"<em>\1</em>", s)
        s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
        return s

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|"):
            if in_list:
                out.append("</ul>")
                in_list = False
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            if all(re.match(r"^:?-{2,}:?$", c) for c in cells):
                continue
            if not in_table:
                out.append('<div class="table-wrap"><table><thead><tr>')
                out.extend(f"<th>{inline_fmt(c)}</th>" for c in cells)
                out.append("</tr></thead><tbody>")
                in_table = True
            else:
                out.append("<tr>")
                out.extend(f"<td>{inline_fmt(c)}</td>" for c in cells)
                out.append("</tr>")
            continue

        if in_table:
            out.append("</tbody></table></div>")
            in_table = False

        if stripped.startswith("- "):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{inline_fmt(stripped[2:])}</li>")
            continue

        if in_list:
            out.append("</ul>")
            in_list = False

        if stripped.startswith("### "):
            out.append(f"<h3>{inline_fmt(stripped[4:])}</h3>")
        elif stripped.startswith("## "):
            out.append(f"<h2>{inline_fmt(stripped[3:])}</h2>")
        elif stripped.startswith("# "):
            out.append(f"<h1>{inline_fmt(stripped[2:])}</h1>")
        elif stripped.startswith("> "):
            out.append(f"<blockquote>{inline_fmt(stripped[2:])}</blockquote>")
        elif stripped:
            out.append(f"<p>{inline_fmt(stripped)}</p>")

    if in_table:
        out.append("</tbody></table></div>")
    if in_list:
        out.append("</ul>")
    return "\n".join(out)


INDEX_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>AI Study & Knowledge Assistant — Week 4</title>
<style>
  :root {
    --bg: #f4f6fa; --card: #ffffff; --ink: #162235; --muted: #5a6a80;
    --accent: #1d4e89; --accent-2: #0f766e; --border: #dce3ee;
    --user-bg: #e7f0fb; --bot-bg: #f8fafc; --danger: #b42318; --ok: #067647;
  }
  * { box-sizing: border-box; }
  body { margin: 0; font-family: "Segoe UI", system-ui, -apple-system, sans-serif; background: var(--bg); color: var(--ink); }
  header { background: linear-gradient(120deg, #102a43, #1d4e89); color: #fff; padding: 18px 28px; }
  header h1 { margin: 0; font-size: 22px; }
  header p { margin: 4px 0 0; opacity: 0.88; font-size: 13px; }
  .wrap { max-width: 1080px; margin: 20px auto; padding: 0 18px 40px; }
  .tabs { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 16px; }
  .tab-btn {
    border: 1px solid var(--border); background: #fff; color: var(--ink);
    padding: 10px 16px; border-radius: 10px; cursor: pointer; font-weight: 600; font-size: 14px;
  }
  .tab-btn.active { background: var(--accent); color: #fff; border-color: var(--accent); }
  .card { background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 20px; box-shadow: 0 4px 16px rgba(16,42,67,0.06); }
  .panel { display: none; }
  .panel.active { display: block; }
  .row { display: flex; gap: 10px; flex-wrap: wrap; align-items: center; margin-bottom: 12px; }
  select, input[type="text"], input[type="file"] {
    padding: 10px 12px; border: 1px solid var(--border); border-radius: 8px; font-size: 14px; background: #fff;
  }
  input[type="text"] { flex: 1; min-width: 240px; }
  button.primary {
    background: var(--accent); color: #fff; border: none; padding: 10px 18px;
    border-radius: 8px; font-weight: 600; cursor: pointer; font-size: 14px;
  }
  button.primary:hover { background: #163d6b; }
  button.secondary {
    background: #eef2f7; color: var(--ink); border: 1px solid var(--border);
    padding: 10px 14px; border-radius: 8px; font-weight: 600; cursor: pointer; font-size: 13px;
  }
  .chat-box {
    height: 360px; overflow-y: auto; border: 1px solid var(--border); border-radius: 10px;
    padding: 14px; background: #fbfcfe; margin-bottom: 12px;
  }
  .msg { padding: 10px 14px; border-radius: 10px; margin-bottom: 10px; line-height: 1.5; max-width: 90%; }
  .msg.user { background: var(--user-bg); margin-left: auto; }
  .msg.bot { background: var(--bot-bg); border: 1px solid var(--border); }
  .msg .role { font-size: 11px; font-weight: 700; text-transform: uppercase; color: var(--muted); margin-bottom: 4px; }
  .msg .src { margin-top: 6px; font-size: 12px; color: var(--accent-2); font-weight: 600; }
  .status { font-size: 12.5px; color: var(--muted); margin-top: 8px; }
  .chips { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }
  .chip {
    background: #eef3fa; border: 1px solid #d5e1f0; color: var(--accent); font-size: 12px;
    padding: 6px 10px; border-radius: 999px; cursor: pointer;
  }
  .chip:hover { background: #dce8f7; }
  details { border: 1px solid var(--border); border-radius: 8px; padding: 8px 12px; margin-top: 6px; background: #f9fbfe; }
  summary { cursor: pointer; font-weight: 600; color: var(--accent); }
  .pq-item { border-bottom: 1px solid #edf1f7; padding: 12px 0; }
  .pq-item:last-child { border-bottom: none; }
  .alert-ok { background: #ecfdf3; border: 1px solid #abefc6; color: var(--ok); padding: 12px; border-radius: 8px; margin-top: 12px; }
  .alert-err { background: #fef3f2; border: 1px solid #fecdca; color: var(--danger); padding: 12px; border-radius: 8px; margin-top: 12px; }
  .table-wrap { overflow-x: auto; }
  table { border-collapse: collapse; width: 100%; font-size: 12.5px; margin: 10px 0; }
  th, td { border: 1px solid var(--border); padding: 7px 9px; text-align: left; }
  th { background: #eef3f9; }
  code { background: #eef2f7; padding: 1px 5px; border-radius: 4px; font-size: 0.92em; }
  .empty-hint { color: var(--muted); font-style: italic; text-align: center; margin-top: 120px; }
</style>
</head>
<body>
<header>
  <h1>AI Study &amp; Knowledge Assistant</h1>
  <p>SKILL NEXIS · Week 4 Major Project — Multi-document RAG with citations, isolated chat history, summaries, 5 practice questions &amp; evaluation report</p>
</header>

<div class="wrap">
  <div class="tabs">
    <button class="tab-btn active" onclick="showTab('chat', this)">Chat with Notes</button>
    <button class="tab-btn" onclick="showTab('summary', this)">Summarize Document</button>
    <button class="tab-btn" onclick="showTab('practice', this)">Practice Questions (5)</button>
    <button class="tab-btn" onclick="showTab('upload', this)">Upload Documents</button>
    <button class="tab-btn" onclick="showTab('eval', this)">Evaluation Report (20 Qs)</button>
  </div>

  <div class="card">
    <!-- TAB 1: CHAT -->
    <div id="tab-chat" class="panel active">
      <div class="row">
        <label><strong>Document Scope:</strong></label>
        <select id="scope-select" onchange="loadHistory()"></select>
        <button class="secondary" onclick="clearScope()">Clear Scope History</button>
        <span id="doc-count-badge" class="status" style="margin:0 0 0 auto;"></span>
      </div>
      <div id="chat-box" class="chat-box">
        <div class="empty-hint">Ask a question about your course notes below or click an example prompt.</div>
      </div>
      <div class="row" style="margin-bottom:0;">
        <input id="question-input" type="text" placeholder="Ask a question about your course notes..." onkeydown="if(event.key==='Enter') sendQuestion();" />
        <button class="primary" onclick="sendQuestion()">Ask</button>
      </div>
      <div id="chat-status" class="status">Ready.</div>
      <div class="chips">
        <span class="chip" onclick="quickAsk('All Documents','How do token budgets and chunk sizes work together to keep RAG prompts compact?')">Multi-doc RAG prompt compactness</span>
        <span class="chip" onclick="quickAsk('02_embeddings_and_retrieval.pdf','Who introduced the Transformer architecture?')">Scope isolation test (Doc 2)</span>
        <span class="chip" onclick="quickAsk('All Documents','What is the formula for cosine similarity and what is its value range?')">Cosine similarity formula</span>
        <span class="chip" onclick="quickAsk('All Documents','What is the capital city of Brazil?')">Absent question (abstention)</span>
      </div>
    </div>

    <!-- TAB 2: SUMMARY -->
    <div id="tab-summary" class="panel">
      <div class="row">
        <label><strong>Select Document:</strong></label>
        <select id="sum-doc-select"></select>
        <button class="primary" onclick="runSummary()">Generate Summary</button>
      </div>
      <div id="summary-out" class="status">Select a document and click Generate Summary.</div>
    </div>

    <!-- TAB 3: PRACTICE QUESTIONS -->
    <div id="tab-practice" class="panel">
      <div class="row">
        <label><strong>Source Material:</strong></label>
        <select id="pq-scope-select"></select>
        <button class="primary" onclick="runPractice()">Generate 5 Practice Questions</button>
      </div>
      <div id="pq-out" class="status">Click Generate 5 Practice Questions to create a grounded quiz.</div>
    </div>

    <!-- TAB 4: UPLOAD -->
    <div id="tab-upload" class="panel">
      <p style="margin-top:0;color:var(--muted);font-size:14px;">
        Upload text-based course notes (<code>.pdf</code>, <code>.txt</code>, or <code>.md</code>, max 20 MB).
        Unsupported file types (like <code>.png</code>), empty files, corrupted PDFs, and scanned image-only PDFs are safely rejected.
      </p>
      <div class="row">
        <input id="file-input" type="file" accept=".pdf,.txt,.md,.png,.jpg,.exe" />
        <button class="primary" onclick="uploadFile()">Validate &amp; Index Upload</button>
      </div>
      <div id="upload-status"></div>
      <div id="loaded-docs-list" class="status"></div>
    </div>

    <!-- TAB 5: EVAL REPORT -->
    <div id="tab-eval" class="panel">
      <div id="eval-out">Loading evaluation report...</div>
    </div>
  </div>
</div>

<script>
async function api(path, opts={}) {
  const res = await fetch(path, opts);
  return await res.json();
}
function esc(s) {
  return String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
}
function showTab(name, btn) {
  document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.getElementById('tab-' + name).classList.add('active');
  btn.classList.add('active');
  if (name === 'eval') loadEval();
}
async function refreshMeta() {
  const data = await api('/api/docs');
  const scopes = ['All Documents', ...data.docs];
  for (const [id, opts] of [['scope-select', scopes], ['sum-doc-select', data.docs], ['pq-scope-select', scopes]]) {
    const sel = document.getElementById(id);
    const prev = sel.value;
    sel.innerHTML = opts.map(o => `<option value="${esc(o)}">${esc(o)}</option>`).join('');
    if (opts.includes(prev)) sel.value = prev;
  }
  document.getElementById('doc-count-badge').textContent =
    `${data.docs.length} docs · ${data.chunks} chunks · backend: ${data.backend}`;
  document.getElementById('loaded-docs-list').innerHTML =
    `<strong>Loaded documents (${data.docs.length}):</strong> ${data.docs.map(esc).join(', ')}`;
}
function renderChat(turns) {
  const box = document.getElementById('chat-box');
  if (!turns.length) {
    box.innerHTML = '<div class="empty-hint">No messages in this document scope yet. Ask a question below!</div>';
    return;
  }
  box.innerHTML = turns.map(t => `
    <div class="msg user"><div class="role">You</div>${esc(t.question)}</div>
    <div class="msg bot"><div class="role">Assistant</div>${esc(t.answer)}
      <div class="src">Sources: ${esc(t.sources)}</div>
    </div>`).join('');
  box.scrollTop = box.scrollHeight;
}
async function loadHistory() {
  const scope = document.getElementById('scope-select').value;
  const data = await api('/api/history?scope=' + encodeURIComponent(scope));
  renderChat(data.history);
  document.getElementById('chat-status').textContent =
    `Active scope: ${scope} (${data.history.length} turn(s); other documents isolated).`;
}
async function sendQuestion() {
  const qEl = document.getElementById('question-input');
  const q = qEl.value.trim();
  if (!q) return;
  const scope = document.getElementById('scope-select').value;
  document.getElementById('chat-status').textContent = 'Retrieving and generating...';
  const data = await api('/api/ask', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({question: q, scope})
  });
  qEl.value = '';
  if (data.error) {
    document.getElementById('chat-status').textContent = 'Error: ' + data.error;
    return;
  }
  renderChat(data.history);
  document.getElementById('chat-status').textContent =
    `Scope: ${data.scope} | Latency: ${data.total_ms.toFixed(2)} ms (retrieval ${data.retrieval_ms.toFixed(2)} ms, gen ${data.generation_ms.toFixed(2)} ms) | Top score: ${data.top_score.toFixed(3)} | ${data.backend}`;
}
async function quickAsk(scope, q) {
  document.getElementById('scope-select').value = scope;
  await loadHistory();
  document.getElementById('question-input').value = q;
  await sendQuestion();
}
async function clearScope() {
  const scope = document.getElementById('scope-select').value;
  await api('/api/clear', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({scope})
  });
  await loadHistory();
}
async function runSummary() {
  const doc = document.getElementById('sum-doc-select').value;
  const data = await api('/api/summarize', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({doc})
  });
  document.getElementById('summary-out').innerHTML = data.html || esc(data.error || 'Error');
}
async function runPractice() {
  const scope = document.getElementById('pq-scope-select').value;
  const data = await api('/api/practice', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({scope})
  });
  if (data.error) {
    document.getElementById('pq-out').textContent = data.error;
    return;
  }
  document.getElementById('pq-out').innerHTML = data.questions.map(q => `
    <div class="pq-item">
      <div><strong>Q${q.number}.</strong> ${esc(q.question)}</div>
      <details><summary>Show Answer</summary><p style="margin:6px 0 0;">${esc(q.suggested_answer)}</p></details>
    </div>`).join('');
}
async function uploadFile() {
  const input = document.getElementById('file-input');
  const statusEl = document.getElementById('upload-status');
  if (!input.files.length) {
    statusEl.innerHTML = '<div class="alert-err">Please select a file first.</div>';
    return;
  }
  const file = input.files[0];
  const reader = new FileReader();
  reader.onload = async () => {
    const b64 = reader.result.split(',')[1] || '';
    const data = await api('/api/upload', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({filename: file.name, content_b64: b64})
    });
    if (data.ok) {
      statusEl.innerHTML = `<div class="alert-ok"><strong>Upload accepted:</strong> ${esc(data.message)}</div>`;
      await refreshMeta();
    } else {
      statusEl.innerHTML = `<div class="alert-err"><strong>Upload rejected:</strong> ${esc(data.message)}</div>`;
    }
  };
  reader.readAsDataURL(file);
}
let evalLoaded = false;
async function loadEval() {
  if (evalLoaded) return;
  const data = await api('/api/eval');
  document.getElementById('eval-out').innerHTML = data.html;
  evalLoaded = true;
}
refreshMeta().then(loadHistory);
</script>
</body>
</html>
"""


class AssistantHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:
        return  # Keep terminal output tidy

    def _send_json(self, payload: Dict, status: int = HTTPStatus.OK) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> Dict:
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length > 0 else b"{}"
        return json.loads(raw.decode("utf-8"))

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/":
            body = INDEX_HTML.encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif parsed.path == "/api/docs":
            self._send_json(
                {
                    "docs": assistant.list_documents(),
                    "chunks": len(assistant.chunks),
                    "backend": assistant.embedder.name,
                }
            )
        elif parsed.path == "/api/history":
            from urllib.parse import parse_qs

            scope = parse_qs(parsed.query).get("scope", ["All Documents"])[0]
            self._send_json({"scope": scope, "history": assistant.get_history(scope)})
        elif parsed.path == "/api/eval":
            md = (
                EVAL_REPORT_PATH.read_text(encoding="utf-8")
                if EVAL_REPORT_PATH.exists()
                else "Run `python src/run_assignment4_eval.py` first."
            )
            self._send_json({"html": md_to_html_simple(md)})
        else:
            self._send_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        try:
            data = self._read_json()
        except Exception as exc:
            self._send_json({"error": f"Invalid JSON: {exc}"}, status=HTTPStatus.BAD_REQUEST)
            return

        if parsed.path == "/api/ask":
            try:
                question = str(data.get("question", "")).strip()
                scope = str(data.get("scope", "All Documents"))
                resp = assistant.ask(question, scope=scope, top_k=4, use_llm=True, record_history=True)
                self._send_json(
                    {
                        "scope": resp.scope,
                        "answer": resp.answer,
                        "sources": resp.formatted_sources(),
                        "top_score": resp.top_score,
                        "retrieval_ms": resp.retrieval_ms,
                        "generation_ms": resp.generation_ms,
                        "total_ms": resp.total_ms,
                        "backend": resp.backend,
                        "history": assistant.get_history(scope),
                    }
                )
            except Exception as exc:
                self._send_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)
        elif parsed.path == "/api/clear":
            scope = str(data.get("scope", "All Documents"))
            assistant.clear_history(scope)
            self._send_json({"ok": True})
        elif parsed.path == "/api/summarize":
            try:
                doc = str(data.get("doc", ""))
                md = assistant.summarize_document(doc, use_llm=True)
                self._send_json({"markdown": md, "html": md_to_html_simple(md)})
            except Exception as exc:
                self._send_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)
        elif parsed.path == "/api/practice":
            try:
                scope = str(data.get("scope", "All Documents"))
                pqs = assistant.generate_practice_questions(scope=scope, count=5, use_llm=True)
                self._send_json({"questions": [pq.__dict__ for pq in pqs]})
            except Exception as exc:
                self._send_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)
        elif parsed.path == "/api/upload":
            filename = Path(str(data.get("filename", "upload"))).name
            content_b64 = str(data.get("content_b64", ""))
            try:
                raw_bytes = base64.b64decode(content_b64) if content_b64 else b""
                with tempfile.TemporaryDirectory() as tmp:
                    tmp_file = Path(tmp) / filename
                    tmp_file.write_bytes(raw_bytes)
                    msg = assistant.add_document(tmp_file)
                    dest = DATA_DIR / filename
                    dest.write_bytes(raw_bytes)
                self._send_json({"ok": True, "message": msg})
            except UploadValidationError as exc:
                self._send_json({"ok": False, "message": str(exc)})
            except Exception as exc:
                self._send_json({"ok": False, "message": f"Unexpected upload error: {exc}"})
        else:
            self._send_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)


def main() -> None:
    port = int(os.environ.get("PORT", "7860"))
    server = ThreadingHTTPServer(("127.0.0.1", port), AssistantHandler)
    url = f"http://127.0.0.1:{port}"
    print(f"Loaded {len(assistant.list_documents())} documents ({len(assistant.chunks)} chunks).")
    print(f"Zero-DLL local web UI running at: {url}")
    print("Keep this window open while recording your demo. Press Ctrl+C to stop.")
    if os.environ.get("NO_BROWSER") != "1":
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
