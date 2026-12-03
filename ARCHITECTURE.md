# System Architecture

## High-Level Architecture

```mermaid
flowchart TD
    U[User Browser] --> UI[Streamlit Frontend]
    UI --> API[FastAPI Backend]
    UI --> DASH[Analytics Dashboard]
    API --> SUP[Supervisor Agent]
    SUP --> DEC[Query Decomposer]
    DEC --> DOC[Document Agent]
    DEC --> DB[Database Agent]
    DOC --> RAG[RAG Pipeline]
    RAG --> EMB[Sentence Transformers]
    RAG --> FAISS[FAISS Vector Store]
    RAG --> LLM[Ollama Qwen Model]
    RAG --> VAL[Grounding Validator]
    DB --> CSV[Synthetic CSV Data]
    DASH --> CSV
    DOC --> SUM[Summary Agent]
    DB --> SUM
    SUM --> SUP
    SUP --> API
    API --> UI
```

## Document Ingestion

```mermaid
flowchart LR
    A[PDF and TXT Documents] --> B[Document Loader]
    B --> C[Text Chunking]
    C --> D[Embedding Generation]
    D --> E[FAISS Index]
    E --> F[Vector Store and Metadata]
```

## Query Execution

1. User submits a healthcare question.
2. Streamlit sends the request to FastAPI.
3. Supervisor validates and classifies the question.
4. Query decomposer identifies supported subquestions.
5. Document Agent retrieves relevant knowledge.
6. Database Agent processes structured claim data.
7. Summary Agent consolidates applicable responses.
8. FastAPI returns answers, sources and metadata.
9. Streamlit displays the result.

## RAG Workflow

- Load PDF and TXT documents.
- Split text into overlapping chunks.
- Generate normalized 384-dimensional embeddings.
- Store embeddings in FAISS.
- Retrieve relevant chunks using similarity search.
- Generate a grounded answer using Qwen.
- Validate source evidence and numerical information.
- Return citations or a controlled fallback response.

## Analytics Workflow

Synthetic CSV data is processed using Pandas.
Aggregated results are visualized using Plotly.

Analytics includes claim counts, submitted amounts,
patient rankings, monthly trends and rejection reasons.

## Deployment

Local demonstration architecture:

- FastAPI: port 8000
- Streamlit: port 8501
- Ollama: port 11434

The original environment uses Ubuntu WSL2
with Ollama running on Windows.

## Data Privacy

All supplied patient, claim and insurance
records are synthetic demonstration data.
