"""Database access layer: pgvector-backed storage and similarity search."""
import os
import psycopg
from pgvector.psycopg import register_vector

DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql://docquery:docquery@localhost:5432/docquery"
)

# Dimension for OpenAI text-embedding-3-small
EMBED_DIM = 1536


def get_conn():
    conn = psycopg.connect(DATABASE_URL, autocommit=True)
    register_vector(conn)
    return conn


def init_db() -> None:
    """Create the pgvector extension and the chunks table if missing."""
    with get_conn() as conn:
        conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
        conn.execute(
            f"""
            CREATE TABLE IF NOT EXISTS chunks (
                id          BIGSERIAL PRIMARY KEY,
                document    TEXT NOT NULL,
                chunk_index INT  NOT NULL,
                content     TEXT NOT NULL,
                embedding   VECTOR({EMBED_DIM}) NOT NULL
            )
            """
        )
        # IVFFlat index for fast approximate search (cosine distance).
        conn.execute(
            "CREATE INDEX IF NOT EXISTS chunks_embedding_idx "
            "ON chunks USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100)"
        )


def insert_chunks(document: str, rows: list[tuple[int, str, list[float]]]) -> int:
    """rows: list of (chunk_index, content, embedding)."""
    with get_conn() as conn, conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO chunks (document, chunk_index, content, embedding) "
            "VALUES (%s, %s, %s, %s)",
            [(document, idx, content, emb) for idx, content, emb in rows],
        )
    return len(rows)


def search(query_embedding: list[float], top_k: int = 5) -> list[dict]:
    """Return the top_k most similar chunks using cosine distance."""
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT document, chunk_index, content,
                   1 - (embedding <=> %s) AS similarity
            FROM chunks
            ORDER BY embedding <=> %s
            LIMIT %s
            """,
            (query_embedding, query_embedding, top_k),
        )
        return [
            {"document": d, "chunk_index": i, "content": c, "similarity": float(s)}
            for d, i, c, s in cur.fetchall()
        ]


def list_documents() -> list[dict]:
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT document, COUNT(*) FROM chunks GROUP BY document ORDER BY document"
        )
        return [{"document": d, "chunks": n} for d, n in cur.fetchall()]
