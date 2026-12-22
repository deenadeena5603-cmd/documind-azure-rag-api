# DocuMind 3D — Azure Enterprise RAG & AI Assistant API

A standalone, production-style **AI Engineering** project implementing a **Retrieval-Augmented Generation (RAG)** service with **FastAPI**, a **3D Glassmorphism Web Chat UI**, **prompt-injection guardrails**, **automated RAG evaluations**, **Docker**, and **Azure Bicep** IaC (**Azure OpenAI**, **Azure AI Search**, **Azure Container Registry**, **Azure Container Apps**).

![DocuMind CI](https://img.shields.io/badge/CI-GitHub%20Actions-blue)
![Python](https://img.shields.io/badge/Python-3.10%2B-green)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-009688)
![Azure](https://img.shields.io/badge/Cloud-Microsoft%20Azure-0078D4)

---

## Architecture

```text
Document (.txt / .md / .csv / .json / raw text)
        │
        ▼
  [ Chunker ] ──► Overlapping chunks with [source#index] metadata
        │
        ▼
  [ Vector Store ] ──► Azure OpenAI Embeddings + Azure AI Search (or Local Cosine+Keyword)
        │
        ▼
  [ Guardrails ] ──► Prompt-injection detection & inline citation extraction
        │
        ▼
  [ FastAPI + DocuMind 3D UI ] ──► Grounded Q&A with [source#chunk] citations
```

---

## Project Structure

```text
azure-enterprise-rag-api/
├── .github/workflows/ci.yml    # GitHub Actions CI (pytest + RAG evaluation)
├── app/
│   ├── main.py                 # FastAPI app + DocuMind 3D Web Chat UI (GET /)
│   ├── static/bg-neural.jpg    # Neural network background asset
│   ├── api/routes.py           # /health, /ingest, /ingest/file, /chat
│   ├── core/
│   │   ├── config.py           # Pydantic settings (local / azure)
│   │   └── guardrails.py       # Prompt-injection shield & citation extractor
│   ├── ingestion/chunker.py    # Overlap-aware document chunker
│   ├── rag/
│   │   ├── vector_store.py     # Local cosine+keyword & Azure AI Search client
│   │   └── generator.py        # Grounded answer generator with citations
│   └── evals/evaluate.py       # Retrieval recall@2 & citation rate evaluation
├── infra/main.bicep            # Bicep IaC (Container Apps, ACR, AI Search, optional OpenAI)
├── sample_docs/                # Sample .md / .txt enterprise policies for testing
├── tests/test_rag_api.py       # API, file upload, guardrail, and eval tests
├── Dockerfile
├── pytest.ini
└── requirements.txt
```

---

## Quick Start (Local)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# Start the live server + DocuMind 3D UI
.\.venv\Scripts\uvicorn.exe app.main:app --reload
```
Open **http://127.0.0.1:8000** for the **DocuMind 3D** Web UI, or **http://127.0.0.1:8000/docs** for Swagger API docs.

```powershell
# Run automated tests & RAG evaluation
.\.venv\Scripts\pytest.exe -v
.\.venv\Scripts\python.exe -m app.evals.evaluate
```

---

## Live Demo & Verification Proof

### 1. DocuMind 3D Web UI (Grounded Q&A, Citations & Guardrails)
![DocuMind 3D UI](docs/documind-3d-ui.jpg)

### 2. FastAPI Swagger API (`/health`, `/ingest`, `/ingest/file`, `/chat`)
![DocuMind Swagger API](docs/swagger-api.png)

### 3. Automated Tests & RAG Evaluation Metrics
![DocuMind Tests and Evals](docs/tests-and-evals.jpg)
