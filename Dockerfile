# Stage 1: Build React + Vite frontend
FROM node:20-slim AS frontend-builder
WORKDIR /app/frontend

COPY frontend/package*.json ./
RUN npm ci

COPY frontend/ ./
ENV VITE_API_BASE_URL=/api
RUN npm run build

# Stage 2: Python FastAPI + ML backend serving API and built frontend
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    SERVE_FRONTEND=true \
    HF_HOME=/app/.cache/huggingface \
    PORT=7860

WORKDIR /app

# Install CPU-only PyTorch first to keep the image compact, then remaining Python deps
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch && \
    pip install --no-cache-dir -r backend/requirements.txt && \
    python -m spacy download en_core_web_sm

# Pre-download the SentenceTransformer model into HF_HOME for fast cold starts
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"

# Copy backend code and built frontend assets
COPY backend/ backend/
COPY --from=frontend-builder /app/frontend/dist frontend/dist

# Ensure non-root container users (e.g., Hugging Face Spaces UID 1000) can write SQLite DB & uploads
RUN mkdir -p /app/backend/uploads /app/.cache/huggingface && \
    chmod -R 777 /app

EXPOSE 7860

CMD ["sh", "-c", "uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-7860}"]

