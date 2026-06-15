# DocQuery — RAG-Powered Document Q&A

Upload PDFs and ask questions answered **only** from their contents, with inline
source citations. Built to demonstrate a production-shaped Retrieval-Augmented
Generation (RAG) pipeline: chunking → embeddings → vector search → grounded answer.

## What it does

- Extracts and chunks PDF text (sliding window with overlap to preserve context).
- Embeds chunks with OpenAI `text-embedding-3-small` and stores them in Postgres
  using the `pgvector` extension.
- On a question, embeds the query, runs cosine similarity search over the chunks,
  and asks the LLM to answer **only** from the retrieved context with `[doc:chunk]`
  citations.

## Stack

Next.js (TypeScript) · FastAPI (Python) · OpenAI · PostgreSQL + pgvector

## Architecture

```
PDF ─► /ingest ─► extract text ─► chunk ─► embed ─► store (pgvector)
Question ─► /query ─► embed ─► cosine search (top-k) ─► LLM (grounded) ─► answer + sources
```

## Quick start

**1. Start Postgres (with pgvector):**
```bash
docker compose up -d
```

**2. Run the backend:**
```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # then add your OPENAI_API_KEY
uvicorn app.main:app --reload --port 8000
```

**3. Run the frontend:**
```bash
cd frontend
npm install
cp .env.local.example .env.local
npm run dev                 # http://localhost:3000
```

## API

| Method | Route        | Description                          |
|--------|--------------|--------------------------------------|
| POST   | `/ingest`    | Upload a PDF (multipart `file`)      |
| POST   | `/query`     | `{ "question": "...", "top_k": 5 }`  |
| GET    | `/documents` | List ingested documents             |
| GET    | `/health`    | Health check                         |

## Notes / next steps

- Swap the IVFFlat index for HNSW as your corpus grows.
- Add re-ranking (e.g., a cross-encoder) before the generation step for higher precision.
- Measure answer accuracy on a small eval set and record the number in the README.

## License

MIT
