# 0002: Store documents, chunks and vectors in PostgreSQL with pgvector

**Context.** Chunks need their text, source position (page, offsets) and an embedding, and search must return the closest chunks to a question. The data set is small (a few laws, a few thousand chunks at most).

**Decision.** One PostgreSQL database with the pgvector extension, run locally from the `pgvector/pgvector:pg18` image. Tables are defined as SQLAlchemy 2 models and created by Alembic migrations. The embedding column size (384) is preliminary until the model is chosen (ADR 0003). No vector index yet.

**Alternatives.** A dedicated vector database (Qdrant, Pinecone, Chroma): one more service and a second copy of the data to keep in sync. FAISS in memory: no persistence or SQL joins. `Base.metadata.create_all` instead of Alembic: cannot alter existing tables and leaves no history.

**Consequences.** Search is plain SQL, joins to `documents` for citations are free, and the same setup runs on Neon later. Without an index every search is a full scan, which is fine at this size; whether HNSW is worth it will be measured, not assumed. Tests use a separate `rag_test` database.
