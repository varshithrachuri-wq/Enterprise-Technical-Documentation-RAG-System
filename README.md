# Enterprise Technical Documentation RAG System

An advanced, production-ready Retrieval-Augmented Generation (RAG) system built in Python to upload, index, and query enterprise technical manuals, API guides, SOPs, and system manuals.

## Project Architecture & Design

The system implements a modular architecture using the **Streamlit** front-end, a **FAISS** vector store (with a robust **NumPy-based cosine similarity fallback**), local **SentenceTransformers** for embeddings, and the **Groq API** for sub-second LLM inference.

```mermaid
graph TD
    User([User Client]) <--> Streamlit[Streamlit Web UI]
    Streamlit <--> Auth[SQLite Auth Service]
    Streamlit <--> DocumentProcessor[Document Extractor & Chunker]
    Streamlit <--> Pipeline[RAG Pipeline]
    
    DocumentProcessor --> Embedder[Sentence Transformer Embeddings]
    Embedder --> VectorStore[FAISS / NumPy Vector Store]
    
    Pipeline --> VectorStore
    Pipeline --> Groq[Groq API: Llama 3.1/3.3]
    Pipeline --> Memory[Chat Memory Window]
    Pipeline --> Analytics[SQLite Log Service]
    
    Streamlit --> Exporter[ReportLab PDF Exporter]
    DocumentProcessor --> S3[AWS S3 Cloud Storage]
```

### Key Technical Implementations
1. **User Authentication:** Multi-user secure session management using a local SQLite database and password hashing with unique salt key iterations.
2. **Robust Vector Storage:** Employs a dual-mode Vector Store. Primarily runs Facebook AI Similarity Search (`faiss-cpu`) normalized for Cosine Similarity. If `faiss` fails to load, it transparently switches to a vector-optimized NumPy dot-product engine.
3. **Advanced Hybrid Retrieval:** Combines semantic vector similarity search with local term-frequency keyword matching. It ranks results dynamically based on a custom `alpha` tuning coefficient.
4. **Context-Grounded LLM Prompting:** System messages enforce strict boundaries preventing hallucinations (e.g. *"Answer only based on the context provided. If not found, say so"*).
5. **Analytics & Feedback Auditing:** Logs latencies, total characters indexed, storage footprint, and queries. Supports thumbs up/down user feedback for model monitoring.

---

## Features

- **Document Uploader:** Supports PDF, DOCX, TXT, and Markdown files. Automatic chunking, embedding, and database updates.
- **ChatGPT-like Chat:** Maintains sliding conversation context, streams responses, and renders inline file citations (name, score, page number).
- **PDF Exporter:** Dynamically compiles the chat history into a downloadable, beautifully designed PDF transcript.
- **System Dashboard:** Showcases metrics: total files, indexed chunks, answered queries, latencies, and storage usage.
- **Database Utilities:** Rebuild the vector database from disk or clear database logs.
- **AWS S3 Integration:** Optional sync uploads directly to Amazon S3 bucket storage.

---

## Folder Structure

```text
Enterprise Technical Documentation RAG System/
├── app.py                      # Main Streamlit web application & routing
├── requirements.txt            # Python dependencies
├── .env.example                # Template for environment settings
├── .env                        # Local configuration file
├── Dockerfile                  # Application Docker container recipe
├── docker-compose.yml          # Local container orchestration file
├── config/
│   └── config.py               # Path configurations & env variable loader
├── authentication/
│   └── auth.py                 # SQLite secure user logins & signup
├── embeddings/
│   └── embedder.py             # Sentence Transformers model loader
├── vector_store/
│   └── store.py                # Dual FAISS & NumPy vector search indexer
├── rag/
│   ├── pipeline.py             # Query retriever, prompt builder, & Groq caller
│   └── memory.py               # Slide-window chat history storage
├── utils/
│   ├── document_processor.py   # Text parsers & recursive character chunker
│   ├── analytics.py            # SQLite KPI logger & metric summaries
│   └── exporter.py             # ReportLab PDF generator
├── components/
│   └── ui.py                   # Custom CSS theme overlays, glassmorphic cards
├── sample_docs/                # Mock documents for immediate testing
└── data/                       # Local directory for SQLite, uploads, and indexes
```

---

## Setup & Local Installation

### Prerequisites
- **Python**: Version 3.11 or higher
- **Groq API Key**: Needed for LLM reasoning. Obtain it from [Groq Console](https://console.groq.com/).

### 1. Clone & Initialize Environment
In a terminal, run:

```powershell
# Create Virtual Environment
python -m venv venv

# Activate Virtual Environment (Windows)
.\venv\Scripts\activate

# Install required dependencies
pip install -r requirements.txt
```

### 2. Configure Environment Variables
Copy `.env.example` to `.env` and fill in your Groq API Key:

```text
GROQ_API_KEY=your_groq_api_key_here
EMBEDDING_MODEL_NAME=all-MiniLM-L6-v2
SQLITE_DB_PATH=data/db/enterprise_rag.db
UPLOAD_DIR=data/uploads
VECTOR_DB_DIR=data/vector_db
USE_S3_STORAGE=False
```

### 3. Start the Web App
Run the Streamlit server locally:

```powershell
streamlit run app.py
```
Open [http://localhost:8501](http://localhost:8501) in your browser.

---

## Running with Docker

### 1. Build and Run Container
Ensure Docker is installed and running:

```bash
# Build & start container
docker-compose up --build
```
Access the application at `http://localhost:8501`.

---

## AWS Deployment Guide

### 1. AWS S3 Storage Integration
To store raw uploaded files in an AWS S3 bucket instead of the local filesystem:
1. Update `.env` to set `USE_S3_STORAGE=True`.
2. Provide your S3 keys and bucket configuration:
   ```text
   AWS_ACCESS_KEY_ID=AKIA...
   AWS_SECRET_ACCESS_KEY=wJalr...
   AWS_DEFAULT_REGION=us-east-1
   AWS_S3_BUCKET_NAME=my-rag-manuals-bucket
   ```
3. The app will write files locally and upload them to S3.

### 2. AWS EC2 Virtual Machine Deployment
Deploy using EC2 (Ubuntu instance):
1. **Launch EC2 Instance:** Select an Ubuntu Server AMI (minimum size `t3.medium` to run sentence-transformers comfortably on CPU).
2. **Configure Security Group:** Open ports `22` (SSH) and `8501` (Streamlit web port).
3. **Provision EC2 Host:**
   ```bash
   sudo apt-get update && sudo apt-get upgrade -y
   sudo apt-get install -y git docker.io docker-compose
   sudo systemctl enable --now docker
   ```
4. **Deploy Application:**
   - Clone this project.
   - Setup `.env` config.
   - Run `sudo docker-compose up --build -d` to launch the application in detached mode.

---

## Verification & Testing Guide

We have preloaded three test documents inside `sample_docs/`:
1. `SOP_Data_Center_Security.txt` (Data center access rules, visitor escort ratios, alert levels)
2. `API_Payment_Gateway.md` (Credit card processing API endpoints, headers, JSON samples)
3. `Manual_AC_Unit_XZ500.txt` (Air conditioning specs, troubleshooting codes, maintenance)

### Manual Verification Checklist
1. **Sign Up & Login:** Go to the application login screen. Create a user (e.g. `testadmin`) and sign in.
2. **Upload & Indexing:** Navigate to **Document Manager**. Drag and drop all three files from `sample_docs/`. Click **Index Uploaded Documents**. Verify progress bar runs and files display under "Indexed Documents".
3. **Check Dashboard:** Go to **Dashboard** and verify "Indexed Documents" reads `3`, and "Vector Chunks" is populated.
4. **RAG Testing (AI Chat):** Enter **AI Chat** and test the following queries:

#### Test Query 1: Data Center Security
- **Question:** `What is the visitor escort ratio for critical core enclosures and what happens at Alert Level Red?`
- **Expected Output:**
  - *Escort Ratio:* Level 2 Escort ratio is 1 employee to 1 visitor.
  - *Alert Level Red:* Automatic lockdown, electromagnetic locks engage, vault seals (Vault 101, 102) active cutting aux power, and CISO is contacted.
  - *Citations:* Explicitly cites `SOP_Data_Center_Security.txt` with a high similarity score.

#### Test Query 2: API Gateway Payloads
- **Question:** `What parameters are required to create a payment intent and give an example of a request payload.`
- **Expected Output:**
  - *Required params:* `amount`, `currency`, and `payment_method`.
  - *JSON Example:* Renders the code block from the API guide.
  - *Citations:* Cites `API_Payment_Gateway.md`.

#### Test Query 3: Cooling Unit Errors
- **Question:** `My cooling unit shows error code E-11. What does it mean and how do I troubleshoot it?`
- **Expected Output:**
  - *Meaning:* High Head Pressure. Condenser coil temperature exceeded 65°C, compressor shuts down.
  - *Troubleshooting:* Check external coolant fluid loop.
  - *Citations:* Cites `Manual_AC_Unit_XZ500.txt`.

#### Test Query 4: Hallucination Prevention
- **Question:** `Who is the emergency contact for the Payment Gateway API and what is their phone number?`
- **Expected Output:**
  - The model should state that it cannot find the information in the provided context (since the payment API document has no emergency contact listed, only the Data Center security manual has contacts). It must not invent a phone number.
