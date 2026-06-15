"use client";

import { useState } from "react";
import "./globals.css";

type Source = { document: string; chunk_index: number; similarity: number };

export default function Home() {
  const [uploading, setUploading] = useState(false);
  const [status, setStatus] = useState("");
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [answer, setAnswer] = useState("");
  const [sources, setSources] = useState<Source[]>([]);

  async function upload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setStatus("");
    try {
      const form = new FormData();
      form.append("file", file);
      const res = await fetch("/api/ingest", { method: "POST", body: form });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Upload failed");
      setStatus(`Ingested "${data.document}" (${data.chunks_ingested} chunks).`);
    } catch (err: any) {
      setStatus(`Error: ${err.message}`);
    } finally {
      setUploading(false);
    }
  }

  async function ask() {
    if (!question.trim()) return;
    setLoading(true);
    setAnswer("");
    setSources([]);
    try {
      const res = await fetch("/api/query", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Query failed");
      setAnswer(data.answer);
      setSources(data.sources || []);
    } catch (err: any) {
      setAnswer(`Error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  }

  return (
    <main>
      <h1>DocQuery</h1>
      <p className="sub">Upload a PDF, then ask questions answered only from its contents.</p>

      <div className="card">
        <label className="muted">Upload a PDF</label>
        <div style={{ marginTop: 10 }}>
          <input type="file" accept="application/pdf" onChange={upload} disabled={uploading} />
        </div>
        {status && <p className="muted" style={{ marginTop: 12 }}>{status}</p>}
      </div>

      <div className="card">
        <div className="row">
          <input
            type="text"
            placeholder="Ask a question about your documents…"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && ask()}
          />
          <button onClick={ask} disabled={loading}>
            {loading ? "Thinking…" : "Ask"}
          </button>
        </div>
      </div>

      {answer && (
        <div className="card">
          <div className="answer">{answer}</div>
          {sources.length > 0 && (
            <div style={{ marginTop: 14 }}>
              {sources.map((s, i) => (
                <span className="source" key={i}>
                  {s.document}:{s.chunk_index} · {s.similarity}
                </span>
              ))}
            </div>
          )}
        </div>
      )}
    </main>
  );
}
