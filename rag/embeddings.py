
import numpy as np
from sentence_transformers import SentenceTransformer

from rag.document_loader import load_documents
from rag.chunking import create_chunks


MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


class EmbeddingModel:

    def __init__(self):
        print("Loading embedding model...")

        self.model = SentenceTransformer(
            MODEL_NAME,
            device="cpu"
        )

        self.dimension = self.model.get_embedding_dimension()

        print("Embedding model loaded successfully")
        print(f"Embedding dimension: {self.dimension}")

    def embed_documents(self, chunks):

        if not chunks:
            raise ValueError("No chunks available")

        texts = [chunk["text"] for chunk in chunks]

        print(f"Generating embeddings for {len(texts)} chunks...")

        embeddings = self.model.encode(
            texts,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=True
        )

        return np.ascontiguousarray(
            embeddings,
            dtype=np.float32
        )

    def embed_query(self, query):

        if not query.strip():
            raise ValueError("Query cannot be empty")

        embedding = self.model.encode(
            [query],
            convert_to_numpy=True,
            normalize_embeddings=True
        )

        return np.ascontiguousarray(
            embedding,
            dtype=np.float32
        )


if __name__ == "__main__":

    documents = load_documents()

    chunks = create_chunks(documents)

    embedding_model = EmbeddingModel()

    embeddings = embedding_model.embed_documents(chunks)

    print("\nEMBEDDING SUMMARY")
    print("-" * 50)

    print(f"Model: {MODEL_NAME}")
    print(f"Total documents: {len(documents)}")
    print(f"Total chunks: {len(chunks)}")
    print(f"Embedding shape: {embeddings.shape}")
    print(f"Data type: {embeddings.dtype}")

    print("\nFirst chunk ID:")
    print(chunks[0]["chunk_id"])

    print("\nFirst 10 embedding values:")
    print(embeddings[0][:10])

    query = "What documents are required for insurance claims?"

    query_embedding = embedding_model.embed_query(query)

    print("\nQuery:", query)
    print("Query embedding shape:", query_embedding.shape)

    assert embeddings.shape == (
        len(chunks),
        embedding_model.dimension
    )

    assert query_embedding.shape == (
        1,
        embedding_model.dimension
    )

    assert np.isfinite(embeddings).all()
    assert np.isfinite(query_embedding).all()

    assert np.allclose(
        np.linalg.norm(embeddings, axis=1),
        1.0,
        atol=1e-5
    )

    print("\nEmbedding validation successful!")
    print("Embedding generation completed successfully!")
