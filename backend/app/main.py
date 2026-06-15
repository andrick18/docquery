"""DocQuery API — upload PDFs, then ask grounded questions with citations."""
import os

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from . import db, rag

app = FastAPI(title="DocQuery", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup() -> None:
    db.init_db()


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/documents")
def documents() -> dict:
    return {"documents": db.list_documents()}


@app.post("/ingest")
async def ingest(file: UploadFile = File(...)) -> dict:
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
    data = await file.read()
    count = rag.ingest(file.filename, data)
    if count == 0:
        raise HTTPException(status_code=422, detail="No extractable text in PDF.")
    return {"document": file.filename, "chunks_ingested": count}


class QueryIn(BaseModel):
    question: str
    top_k: int = 5


@app.post("/query")
def query(body: QueryIn) -> dict:
    if not body.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")
    return rag.answer(body.question, top_k=body.top_k)
