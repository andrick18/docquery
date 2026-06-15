"""RAG core: PDF text extraction, chunking, embeddings, and grounded answering."""
import os
from io import BytesIO

from openai import OpenAI
from pypdf import PdfReader

from . import db

client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
EMBEDDING_MODEL = os.environ.get("EMBEDDING_MODEL", "text-embedding-3-small")
CHAT_MODEL = os.environ.get("CHAT_MODEL", "gpt-4o-mini")


def extract_text(pdf_bytes: bytes) -> str:
    reader = PdfReader(BytesIO(pdf_bytes))
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(pages)


def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 150) -> list[str]:
    """Word-based sliding window. Overlap preserves context across chunk borders."""
    words = text.split()
    if not words:
        return []
    chunks, start = [], 0
    while start < len(words):
        end = start + chunk_size
        chunks.append(" ".join(words[start:end]))
        start += chunk_size - overlap
    return chunks


def embed(texts: list[str]) -> list[list[float]]:
    resp = client.embeddings.create(model=EMBEDDING_MODEL, input=texts)
    return [d.embedding for d in resp.data]


def ingest(document: str, pdf_bytes: bytes) -> int:
    text = extract_text(pdf_bytes)
    chunks = chunk_text(text)
    if not chunks:
        return 0
    # Embed in batches to stay within request limits.
    rows = []
    for i in range(0, len(chunks), 64):
        batch = chunks[i : i + 64]
        vectors = embed(batch)
        for j, (content, vec) in enumerate(zip(batch, vectors)):
            rows.append((i + j, content, vec))
    return db.insert_chunks(document, rows)


SYSTEM_PROMPT = (
    "You are DocQuery, a precise assistant that answers strictly from the provided "
    "context. Cite the sources you use inline as [doc:chunk]. If the answer is not in "
    "the context, say you don't have enough information rather than guessing."
)


def answer(question: str, top_k: int = 5) -> dict:
    q_embedding = embed([question])[0]
    hits = db.search(q_embedding, top_k=top_k)
    if not hits:
        return {"answer": "No documents have been ingested yet.", "sources": []}

    context = "\n\n".join(
        f"[{h['document']}:{h['chunk_index']}] {h['content']}" for h in hits
    )
    completion = client.chat.completions.create(
        model=CHAT_MODEL,
        temperature=0.1,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"Context:\n{context}\n\nQuestion: {question}",
            },
        ],
    )
    return {
        "answer": completion.choices[0].message.content,
        "sources": [
            {
                "document": h["document"],
                "chunk_index": h["chunk_index"],
                "similarity": round(h["similarity"], 3),
            }
            for h in hits
        ],
    }
