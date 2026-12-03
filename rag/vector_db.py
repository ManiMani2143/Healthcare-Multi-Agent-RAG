
import json
from pathlib import Path

import faiss
import numpy as np

from rag.document_loader import load_documents
from rag.chunking import create_chunks
from rag.embeddings import EmbeddingModel, MODEL_NAME


BASE_DIR = Path(__file__).resolve().parent.parent

VECTOR_STORE_DIR = BASE_DIR / "vector_store"

INDEX_PATH = VECTOR_STORE_DIR / "healthcare.index"

METADATA_PATH = VECTOR_STORE_DIR / "metadata.json"


class VectorDatabase:

    def __init__(self, embedding_model=None):

        self.embedding_model = (
            embedding_model
            if embedding_model is not None
            else EmbeddingModel()
        )

        self.index = None
        self.metadata = []

    def build_index(self, chunks):

        if not chunks:
            raise ValueError("No chunks available for indexing")

        embeddings = self.embedding_model.embed_documents(
            chunks
        )

        embeddings = np.ascontiguousarray(
            embeddings,
            dtype=np.float32
        )

        dimension = embeddings.shape[1]

        print("\nCreating FAISS index...")

        self.index = faiss.IndexFlatIP(dimension)

        self.index.add(embeddings)

        self.metadata = chunks.copy()

        print("FAISS index created successfully")
        print(f"Vector dimension: {dimension}")
        print(f"Total indexed vectors: {self.index.ntotal}")

    def save_index(self):

        if self.index is None:
            raise ValueError("FAISS index is not available")

        VECTOR_STORE_DIR.mkdir(
            parents=True,
            exist_ok=True
        )

        faiss.write_index(
            self.index,
            str(INDEX_PATH)
        )

        metadata_payload = {
            "embedding_model": MODEL_NAME,
            "dimension": self.index.d,
            "chunks": self.metadata
        }

        with open(
            METADATA_PATH,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                metadata_payload,
                file,
                indent=4,
                ensure_ascii=False
            )

        print("\nVector database saved successfully")
        print(f"Index file: {INDEX_PATH}")
        print(f"Metadata file: {METADATA_PATH}")

    def load_index(self):

        if not INDEX_PATH.exists():
            raise FileNotFoundError(
                "FAISS index file not found"
            )

        if not METADATA_PATH.exists():
            raise FileNotFoundError(
                "Metadata file not found"
            )

        with open(
            METADATA_PATH,
            "r",
            encoding="utf-8"
        ) as file:

            payload = json.load(file)

        if payload["embedding_model"] != MODEL_NAME:
            raise ValueError(
                "Embedding model mismatch"
            )

        self.index = faiss.read_index(
            str(INDEX_PATH)
        )

        self.metadata = payload["chunks"]

        if self.index.ntotal != len(self.metadata):
            raise ValueError(
                "Index and metadata count mismatch"
            )

        if self.index.d != self.embedding_model.dimension:
            raise ValueError(
                "Embedding dimension mismatch"
            )

        if self.index.d != payload["dimension"]:
            raise ValueError(
                "Metadata dimension mismatch"
            )

        print("\nFAISS index loaded successfully")
        print(f"Total vectors: {self.index.ntotal}")
        print(f"Vector dimension: {self.index.d}")

    def search(self, query, top_k=3):

        if self.index is None:
            raise ValueError("FAISS index is not loaded")

        if not query.strip():
            raise ValueError("Query cannot be empty")

        if top_k <= 0:
            raise ValueError("top_k must be greater than zero")

        if self.index.ntotal == 0:
            return []

        query_embedding = (
            self.embedding_model.embed_query(query)
        )

        top_k = min(
            top_k,
            self.index.ntotal
        )

        scores, indices = self.index.search(
            query_embedding,
            top_k
        )

        results = []

        for score, index_id in zip(
            scores[0],
            indices[0]
        ):

            if index_id < 0:
                continue

            chunk = self.metadata[int(index_id)]

            result = {
                "chunk_id": chunk["chunk_id"],
                "text": chunk["text"],
                "source": chunk["source"],
                "page": chunk["page"],
                "file_type": chunk["file_type"],
                "chunk_number": chunk["chunk_number"],
                "similarity_score": float(score)
            }

            results.append(result)

        return results


def display_results(query, results):

    print("\n" + "=" * 60)
    print(f"USER QUERY: {query}")
    print("=" * 60)

    for rank, result in enumerate(results, start=1):

        print(f"\nRank: {rank}")

        print(f"Chunk ID: {result['chunk_id']}")

        print(f"Source: {result['source']}")

        print(f"Page: {result['page']}")

        print(
            "Similarity Score: "
            f"{result['similarity_score']:.4f}"
        )

        print("\nRetrieved Content:")

        print(result["text"])

        print("-" * 60)


if __name__ == "__main__":

    documents = load_documents()

    chunks = create_chunks(documents)

    embedding_model = EmbeddingModel()

    vector_db = VectorDatabase(embedding_model)

    vector_db.build_index(chunks)

    vector_db.save_index()

    # Create a separate database instance
    # to verify persistent storage.

    loaded_db = VectorDatabase(embedding_model)

    loaded_db.load_index()

    test_queries = [
        "What documents are required for insurance claims?",
        "Why are healthcare claims rejected?",
        "What is the waiting period for pre-existing conditions?",
        "How long does claim processing take?"
    ]

    for query in test_queries:

        results = loaded_db.search(
            query,
            top_k=3
        )

        display_results(query, results)

        assert len(results) == 3

        assert all(
            np.isfinite(result["similarity_score"])
            for result in results
        )

        assert all(
            results[i]["similarity_score"]
            >= results[i + 1]["similarity_score"]
            for i in range(len(results) - 1)
        )

    assert loaded_db.index.ntotal == len(chunks)

    assert loaded_db.index.d == embedding_model.dimension

    assert INDEX_PATH.exists()

    assert METADATA_PATH.exists()

    print("\n" + "=" * 60)
    print("FAISS VECTOR DATABASE SUMMARY")
    print("=" * 60)

    print(f"Total documents: {len(documents)}")

    print(f"Total chunks: {len(chunks)}")

    print(f"Total indexed vectors: {loaded_db.index.ntotal}")

    print(f"Vector dimension: {loaded_db.index.d}")

    print("Index type: IndexFlatIP")

    print("Similarity method: Cosine similarity")

    print(f"Test queries executed: {len(test_queries)}")

    print("\nFAISS validation successful!")

    print("Vector database creation completed successfully!")

    print("Semantic similarity search completed successfully!")
