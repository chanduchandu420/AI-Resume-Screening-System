# AI-Powered Resume Screening and Job Description Matching System

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-009688.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61DAFB.svg)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-8-646CFF.svg)](https://vitejs.dev/)
[![Pytest](https://img.shields.io/badge/Tests-51%20Passed-brightgreen.svg)]()

## 1. Project Overview

The **AI-Powered Resume Screening and Job Description Matching System** is an advanced, transparent candidate screening platform designed to mitigate algorithmic friction and reduce recruitment overhead. Unlike legacy Applicant Tracking Systems (ATS) that depend strictly on brittle keyword matching, or generative Large Language Models (LLMs) that introduce demographic leakage and prompt injection risks, this system employs a **transparent hybrid architecture**:
1. **Semantic Vector Similarity (60% weight)**: Employs a distilled Sentence Transformer (`all-MiniLM-L6-v2`) to capture deep contextual relevance between the Job Description and candidate resumes.
2. **Deterministic Skill Matching (30% weight)**: Utilizes an expanded technical ontology (120+ canonical skills and aliases) to verify explicit core competencies.
3. **ATS Structural Completeness (10% weight)**: Evaluates structural integrity (contact information, education, work experience, certifications).
4. **Explainable AI (XAI)**: Generates human-interpretable rationales, matched vs. missing skill breakdowns, and actionable career learning recommendations.

---

## 2. Key Features

- **Document Processing Pipeline**: Robust text extraction from `.pdf` and `.docx` documents, including tables, multi-column layouts, corruption handling, and empty/scanned document detection.
- **Deep Semantic Matching**: Contextual representation via 384-dimensional dense vector embeddings (`sentence-transformers/all-MiniLM-L6-v2`) with cosine similarity.
- **Intelligent Entity Extraction**: SpaCy NER (`en_core_web_sm`) and regex extraction of candidate name, email, phone number, education, work experience, certifications, and projects.
- **Verified 60/30/10 Scoring Engine**: Clamped mathematical evaluation with standardized candidate ranking and status thresholding (`SHORTLISTED` >= 75.0, `UNDER REVIEW` >= 60.0, `NOT SHORTLISTED` < 60.0).
- **Candidate Detail Modal**: Full transparent breakdown of all component scores, matched skills, missing skills, career recommendations, and raw parsed text.
- **Search, Filtering & Sorting**: Filter candidates by status (`SHORTLISTED`, `UNDER REVIEW`, `NOT SHORTLISTED`), search by name/email, and sort by score or name.
- **Security & Privacy Safeguards**: Safe filename sanitization (path traversal protection), file size limits (10MB max), safe error responses without stack traces, and CORS protection.
- **Comprehensive Evaluation & Confusion Matrix**: Standalone evaluation module (`backend/evaluate.py`) computing Confusion Matrix (TP, TN, FP, FN), Accuracy (90%), Precision (100%), Recall (80%), and F1-Score (88.89%) using `scikit-learn`.
- **Automated Test Suite**: 51 automated unit and integration tests passing with `pytest`.

---

## 3. Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend** | React 19, Vite 8, JavaScript (ES6+), Vanilla CSS (Glassmorphism & Design System) |
| **Backend** | Python 3.10+, FastAPI, Uvicorn, Pydantic |
| **Database** | SQLite, SQLAlchemy ORM (with automatic schema migration) |
| **NLP & ML** | SpaCy (`en_core_web_sm`), Sentence Transformers (`all-MiniLM-L6-v2`), Scikit-Learn |
| **Document Parsers** | PyPDF 4+, Python-docx 1.1+, Pytesseract (optional OCR hook) |
| **Testing** | Pytest 9+, Pytest-Asyncio, HTTPX |

---

## 4. System Architecture Flow

```
[ Recruiter Web Dashboard (React + Vite) ]
                     │  (HTTP / JSON / Multipart Form-Data)
                     ▼
       [ FastAPI Asynchronous Backend ]
                     │
       ┌─────────────┴─────────────┐
       ▼                           ▼
[ SQLite Database ]      [ Processing Pipeline ]
(Candidates, Jobs,        ├── File Parser (PyPDF, python-docx, OCR hook)
 AnalysisResults)         ├── NLP Pipeline (SpaCy NER, Regex)
                          ├── Skill Matcher (120+ Skills & Aliases)
                          ├── Sentence Transformers (all-MiniLM-L6-v2)
                          ├── Scoring Service (60% Sim + 30% Skill + 10% ATS)
                          └── Explainability Engine (XAI & Recommendations)
```

---

## 5. Scoring Formula & Thresholds

$$\text{Final Score} = (0.60 \times \text{Semantic Similarity}) + (0.30 \times \text{Skill Match}) + (0.10 \times \text{ATS Score})$$

- **Semantic Similarity (0 - 100%)**: $\text{CosineSimilarity}(\vec{E}_{\text{JD}}, \vec{E}_{\text{Resume}}) \times 100$
- **Skill Match (0 - 100%)**: $\frac{\text{Matched JD Skills Count}}{\text{Total Required JD Skills Count}} \times 100$
- **ATS Completeness (0 - 100)**: $\text{Structure Points (up to 50)} + (\text{Skill Match} \times 0.5)$
  - Has Email: +10 pts
  - Has Phone: +10 pts
  - Has Education section: +15 pts
  - Has Experience section: +15 pts

### Status Thresholds:
- **`SHORTLISTED`**: Final Score $\ge 75.0$
- **`UNDER REVIEW`**: $60.0 \le \text{Final Score} < 75.0$
- **`NOT SHORTLISTED`**: Final Score $< 60.0$

---

## 6. Installation & Setup

### Prerequisites
- Python 3.10 or higher
- Node.js 18 or higher & npm

### Step 1: Clone and Set Up Python Environment
```bash
# Clone the repository and navigate into it
cd ai_resume_screening

# Create and activate virtual environment
python -m venv venv

# Windows
venv\Scripts\activate

# Linux / macOS
source venv/bin/activate

# Install required dependencies
pip install -r backend/requirements.txt

# Download required SpaCy language model
python -m spacy download en_core_web_sm
```

### Step 2: Set Up Frontend
```bash
# Navigate to frontend directory and install npm packages
cd frontend
npm install
cd ..
```

---

## 7. Running the System

### Option A: One-Click Demo Launcher (Windows)
Double-click `run_demo.bat` in the root folder, or execute:
```cmd
.\run_demo.bat
```
*This launches both the FastAPI backend and Vite frontend in separate terminal windows and opens http://localhost:5173 automatically.*

### Option B: Manual Execution

**Terminal 1 — Backend (Port 8000):**
```bash
.\venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```
- API Base URL: `http://127.0.0.1:8000`
- Interactive OpenAPI Swagger Docs: `http://127.0.0.1:8000/docs`

**Terminal 2 — Frontend (Port 5173):**
```bash
npm --prefix frontend run dev
```
- Frontend UI: `http://localhost:5173`

---

## 8. Running the Evaluation Benchmark & Confusion Matrix

To reproduce the classification evaluation metrics and view the confusion matrix:
```bash
.\venv\Scripts\python.exe backend/evaluate.py
```

### Evaluation Output Summary:
- **Sample Size ($N$)**: 10 Diverse Candidates (5 Suitable, 5 Not Suitable)
- **Decision Threshold**: Overall Score $\ge 60.0$
- **True Positives (TP)**: 4
- **True Negatives (TN)**: 5
- **False Positives (FP)**: 0
- **False Negatives (FN)**: 1
- **Accuracy**: 90.00%
- **Precision**: 100.00%
- **Recall**: 80.00%
- **F1-Score**: 88.89%

---

## 9. Running the Automated Test Suite

Run the full pytest suite (51 unit and integration tests):
```bash
.\venv\Scripts\python.exe -m pytest -v
```

Test coverage includes:
- `tests/test_file_parser.py`: PDF/DOCX text extraction, validation, corrupted/empty file handling, OCR availability.
- `tests/test_nlp_pipeline.py`: Skill extraction, alias mapping, multiword skills, candidate name recognition, ATS completeness.
- `tests/test_scoring.py`: Mathematical weight verification, clamping bounds, status thresholding, explanation generation.
- `tests/test_database.py`: SQLAlchemy schema migrations, relationships, cascading deletion, empty database resilience.
- `tests/test_api.py`: FastAPI endpoints, error handling, invalid file rejection, end-to-end resume screening.
- `tests/test_evaluation.py`: Reproducible evaluation functions, confusion matrix verification, threshold variation.

---

## 10. API Endpoints Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Backend health and service status |
| `GET` | `/health` | Health check endpoint |
| `POST` | `/api/jobs` | Save and parse a new Job Description |
| `POST` | `/api/screen` | Upload and screen candidate resumes against a Job ID |
| `GET` | `/api/dashboard` | Aggregate screening metrics and statistics |
| `GET` | `/api/candidates` | Ranked candidate list sorted descending by score |
| `GET` | `/api/candidates/{id}` | Granular candidate analysis, matched/missing skills, and XAI breakdown |
| `DELETE` | `/api/results` | Clear all database records and uploaded temporary files |

---

## 11. Troubleshooting

- **SpaCy Model Missing**: Run `python -m spacy download en_core_web_sm` inside the virtual environment.
- **Port Conflict (Port 8000 or 5173 in use)**: Terminate any existing Python or Node processes occupying those ports.
- **OCR Support**: Tesseract OCR is optional. If you wish to enable OCR for scanned images, install [Tesseract OCR for Windows](https://github.com/UB-Mannheim/tesseract/wiki) and ensure `tesseract.exe` is added to your system `PATH`.

---

## 12. Production Deployment

This project is deployment-ready for split hosting (**Vercel** for the React frontend + **Render** with **PostgreSQL** for the FastAPI backend) as well as single-container Docker hosting (**Hugging Face Spaces** via [Dockerfile](Dockerfile)).

Key production environment variables:
- **Frontend (`frontend/`)**: `VITE_API_BASE_URL` (set to your deployed backend URL, e.g., `https://your-backend.onrender.com/api`).
- **Backend (`backend/`)**: `CORS_ORIGINS` (your deployed frontend domain), `DATABASE_URL` (PostgreSQL connection string for persistent storage), `CLEANUP_UPLOADS=true`.

See **[DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md)** for full platform comparisons, cost/memory notes, and step-by-step hosting dashboard instructions.


##
cd ~/Desktop/UST_Interview/ai_resume_screening-main
git add README.md
git commit -m "Add local execution instructions for macOS"
git push origin main