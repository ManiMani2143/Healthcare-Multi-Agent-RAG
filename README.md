# Healthcare Multi-Agent RAG Chatbot

## Project Overview

A healthcare insurance chatbot that combines
Retrieval-Augmented Generation, structured data
analysis and multi-agent orchestration.

The application answers questions about healthcare
insurance policies, patient claims, rejection reasons
and claim processing guidelines.

All patient and insurance data is synthetic.
This application is a demonstration project,
not a production healthcare system.

## Business Use Case

Healthcare insurance teams need to retrieve policy
information and analyze claims without manually
searching multiple documents and datasets.

This application provides a unified interface
for document questions, claims analysis and
interactive business dashboards.

## Features

- Synthetic patient, policy and claim datasets
- PDF and TXT document ingestion
- Document chunking and embedding generation
- FAISS vector similarity search
- Local Qwen language model through Ollama
- Source citations and evidence validation
- Rule-based multi-agent routing
- Multi-question decomposition
- Structured claims analysis using Pandas
- FastAPI REST endpoints
- Streamlit chatbot interface
- Claims Explorer with filtering and pagination
- Knowledge base document listing
- Interactive Plotly analytics dashboard
- CSV and chat history export
- Automated tests and error handling

## Technology Stack

| Component | Technology |
|---|---|
| Programming | Python 3.12 |
| Data processing | Pandas, NumPy |
| Document processing | PyPDF |
| Embedding model | all-MiniLM-L6-v2 |
| Vector database | FAISS |
| Language model | Qwen2.5:3b |
| LLM runtime | Ollama |
| Agent orchestration | Custom Python |
| Backend | FastAPI |
| Frontend | Streamlit |
| Visualization | Plotly |
| Testing | unittest, HTTPX, Streamlit AppTest |

## Multi-Agent Architecture

### Supervisor Agent

Identifies user intent, decomposes supported
compound questions and routes requests to the
appropriate specialist agents.

### Document Agent

Retrieves relevant document chunks using FAISS
and generates grounded answers through Ollama.

### Database Agent

Analyzes structured healthcare claim and patient
datasets using deterministic Pandas operations.

### Summary Agent

Combines specialist agent responses, consolidates
sources and handles partial results.

See ARCHITECTURE.md for the detailed workflow.

## Project Structure

```text
Healthcare_Multi_Agent_RAG/
    agents/
    backend/
    data/
    documents/
    frontend/
        components/
    processed/
    rag/
    reports/
        screenshots/
    vector_store/
    generate_data.py
    generate_documents.py
    task1_analysis.py
    multi_agent_chatbot.py
    test_dashboard.py
    test_frontend.py
    requirements.txt
    README.md
    ARCHITECTURE.md
```

## Prerequisites

- Python 3.12
- Linux or Ubuntu WSL2
- Ollama installed and running
- Qwen2.5:3b model
- Internet access for initial dependency and model downloads

## Installation

Create a Python virtual environment:

```bash
python3 -m venv healthcare_venv
source healthcare_venv/bin/activate
python -m pip install --upgrade pip
```

Install the CPU version of PyTorch if required:

```bash
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
```

Install application dependencies:

```bash
python -m pip install -r requirements.txt
python -m pip check
```

Install the Ollama model using the terminal
where Ollama is installed:

```bash
ollama pull qwen2.5:3b
ollama list
```

## Ollama Configuration

For the original Windows Ollama and Ubuntu WSL2 setup:

```bash
export OLLAMA_MODEL=qwen2.5:3b
export OLLAMA_URL=http://localhost:11434
export OLLAMA_TRANSPORT=windows_curl
```

This configuration requires Windows curl.exe
to be accessible from WSL.

For a native Linux Ollama installation:

```bash
export OLLAMA_MODEL=qwen2.5:3b
export OLLAMA_URL=http://localhost:11434
export OLLAMA_TRANSPORT=http
```

Start Ollama separately if it is not already running.

## Run the Application

### Terminal 1 - FastAPI Backend

```bash
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Swagger documentation:

http://localhost:8000/docs

### Terminal 2 - Streamlit Frontend

Activate the same virtual environment.

```bash
python -m streamlit run frontend/app.py --server.address 127.0.0.1 --server.port 8501
```

Open:

http://localhost:8501

### Optional Command-Line Chatbot

```bash
python multi_agent_chatbot.py
```

## REST API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | / | Application information |
| POST | /ask | Ask healthcare questions |
| GET | /claims | Retrieve and filter claims |
| GET | /documents | List knowledge base documents |
| GET | /health | Check component availability |

Example request:

```bash
curl -X POST http://localhost:8000/ask -H "Content-Type: application/json" -d '{"question":"Show approved claims"}'
```

## Sample Questions

- Show approved claims.
- Show claims for patient P101.
- Which patients have multiple claims?
- Which patients have not submitted claims?
- What is the waiting period for pre-existing conditions?
- What documents are required to submit a claim?
- Show rejected claims and explain the appeal deadline.

## Analytics Dashboard

The dashboard includes:

- Patient and claim KPI metrics
- Claim status distribution
- Claim amount by status
- Top five patients by submitted claim amount
- Monthly claim amount trends
- Monthly claim volume
- Rejection reason analysis
- Rejected claim amount by reason
- Deterministic business insights
- Filterable claims table and CSV export

## Synthetic Dataset Results

| Metric | Expected Value |
|---|---:|
| Total patients | 10 |
| Total policies | 10 |
| Total claims | 12 |
| Total submitted claim amount | INR 557,000 |
| Approved claims | 6 |
| Pending claims | 3 |
| Rejected claims | 3 |
| Approval rate | 50% |
| Rejection rate | 25% |
| Patients without claims | 2 |

These values describe the supplied synthetic dataset,
not model accuracy or real healthcare statistics.

## Testing

Keep the FastAPI backend running before executing
frontend and live integration tests.

```bash
python test_multi_agent_chatbot.py
python test_api_validation.py
python test_api_integration.py
python test_api_resilience.py
python test_frontend.py
python test_dashboard.py
```

Test results should be verified from the actual
execution logs under reports/.

## Screenshots

Application screenshots should be saved in:

reports/screenshots/

## Security and Limitations

- Uses synthetic healthcare data only.
- No production authentication or authorization.
- Intended for local demonstration.
- Natural-language database queries support
  predefined intents rather than arbitrary SQL.
- Unsupported filters may require explicit handling.
- Source and numeric validation reduce hallucinations
  but cannot guarantee complete factual correctness.
- CPU-based local model inference can be slow.
- Chat history is session-based and is not
  persistent conversational LLM memory.
- The analytics dashboard reads local synthetic data.
- No production scalability or compliance
  certification is claimed.

## Future Enhancements

- Authentication and role-based access control
- PostgreSQL integration
- Persistent conversation memory
- Expanded query understanding
- Containerized deployment
- Production monitoring and load testing
- Stronger retrieval and semantic answer evaluation
