# Architecture of the AI Questionnaire Assistant

## 1. Overview

The AI Questionnaire Assistant is a full-stack, containerized application designed to leverage a local Large Language Model (LLM) for answering questions based on a user-provided knowledge base. The system follows a **microservices architecture** pattern, orchestrated by Docker Compose, and implements a **Retrieval-Augmented Generation (RAG)** pipeline for accurate, context-aware responses.

The primary goal of the architecture is to provide a secure, scalable, and self-contained environment for RAG-based question answering, particularly suited for deployment on a single, powerful machine (e.g., an AWS EC2 instance with GPU).

## 2. System Components and Technology Stack

The application is composed of three main services, each running in its own Docker container: `frontend`, `backend`, and `ollama`.

| Component | Technology | Role | Key Files/Dependencies |
| :--- | :--- | :--- | :--- |
| **Frontend** | React (JavaScript) | User Interface and interaction. Serves static assets via Nginx. | `frontend/Dockerfile`, `frontend/nginx.conf`, `frontend/src/App.js` |
| **Backend (API)** | FastAPI (Python) | Core business logic, API endpoints, RAG pipeline orchestration, and security. | `backend/requirements.txt`, `backend/app/main.py`, `backend/app/services/` |
| **LLM Service** | Ollama | Hosts and serves the Large Language Model (default: `llama3.1:8b-instruct-fp16`). | `ollama/Dockerfile`, `docker-compose.yml` |
| **Vector Store** | ChromaDB | Stores document embeddings for efficient retrieval in the RAG process. | `chromadb` (dependency), `backend/app/services/vector_store.py` |

## 3. Deployment and Containerization

The entire system is defined and managed using **Docker Compose** (`docker-compose.yml`), which sets up the services, networks, and volumes.

### Service Definitions

1.  **`ollama`**:
    *   **Image**: Custom Docker image built from `ollama/Dockerfile`.
    *   **Purpose**: Runs the Ollama server, which manages the LLM. It is configured with GPU resources (`devices: [driver: nvidia]`) and a health check to ensure the model is ready.
    *   **Data Persistence**: Uses a named volume (`ollama_data`) to persist downloaded models.
2.  **`backend`**:
    *   **Image**: Custom Python/FastAPI image.
    *   **Purpose**: The application server. It communicates with the `ollama` service via an internal network.
    *   **Environment Variables**: Configured with `OLLAMA_BASE_URL=http://ollama:11434` and the specific model to use (`OLLAMA_MODEL`).
    *   **Data Persistence**: Uses a named volume (`backend_data`) to store uploaded documents, processed outputs, and the ChromaDB vector store.
3.  **`frontend`**:
    *   **Image**: Custom Nginx/React image.
    *   **Purpose**: Serves the user interface and acts as the public entry point to the application.
    *   **Exposure**: The only service exposed to the host machine (port `3000` mapped to container port `8080`).

### Network Architecture

The services are isolated using two dedicated Docker networks to enforce security and control traffic flow:

| Network Name | Services Connected | Purpose |
| :--- | :--- | :--- |
| **`backend-network`** | `ollama`, `backend` | Internal communication between the API and the LLM. The `ollama` service is only accessible through this network. |
| **`frontend-network`** | `frontend`, `backend` | Communication between the Nginx-served frontend and the FastAPI backend API. |

## 4. Backend (FastAPI) Architecture

The backend is the central hub for the application, implementing the core RAG logic and exposing three main API routes:

| Route Module | Purpose | Key Services Used |
| :--- | :--- | :--- |
| `knowledge_base.py` | Manages the knowledge base: document upload, processing, and embedding into the vector store. | `document_processor.py`, `vector_store.py` |
| `question_answer.py` | Handles direct question-answering requests against the knowledge base using the RAG pipeline. | `vector_store.py`, `llm_service.py` |
| `questionnaire.py` | Handles the generation of answers for a structured questionnaire. | `questionnaire_processor.py`, `llm_service.py` |

### Retrieval-Augmented Generation (RAG) Pipeline

The RAG process is managed by the backend and relies on the following internal services:

1.  **`document_processor.py`**: Responsible for handling various document types (PDF, DOCX, XLSX) using libraries like `PyPDF2`, `pdfplumber`, and `python-docx`. It extracts text and prepares it for chunking and embedding.
2.  **`vector_store.py`**: Manages the interaction with **ChromaDB**. It handles:
    *   Creating embeddings for document chunks using `sentence-transformers`.
    *   Storing the embeddings and metadata in the ChromaDB collection.
    *   Performing similarity searches to retrieve relevant context chunks for a given question.
3.  **`llm_service.py`**: Communicates with the local **Ollama** service. It takes the user's question and the retrieved context chunks, formats them into a structured prompt (including strict instructions to answer *only* from the context), and sends the request to the LLM for final answer generation.

### Security and Utility

*   **Rate Limiting**: The `slowapi` library is integrated into `app/main.py` to protect the API from abuse by limiting requests per remote address.
*   **CORS**: `CORSMiddleware` is configured to allow cross-origin requests from the frontend.
*   **Data Management**: Dedicated directories (`UPLOAD_DIR`, `OUTPUT_DIR`, `CHROMA_DIR`) are used for persistent storage, mapped to the `backend_data` volume.
*   **Configuration**: Application settings are managed via `app/config.py`, which loads values from environment variables defined in `docker-compose.yml`.
