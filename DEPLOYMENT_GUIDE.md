# Production Deployment Guide

This guide explains how to deploy **AI-Powered Resume Screening and Job Description Matching System** to a public URL safely and reliably.

---

## 1. Architecture & Hosting Platform Comparison

Your project has two parts:
1. **Frontend (`frontend/`)**: Static React 19 + Vite 8 web app.
2. **Backend (`backend/`)**: Python FastAPI + Uvicorn + SQLAlchemy + PyPDF + python-docx + SpaCy (`en_core_web_sm`) + Sentence-Transformers (`all-MiniLM-L6-v2` on PyTorch).

### Option A (Standard Split Architecture): Vercel (Frontend) + Render (Backend) + PostgreSQL

| Component | Platform | Cost | Advantages | Limitations & Important Notes |
|---|---|---|---|---|
| **Frontend** | **Vercel** | **Free** (Hobby plan) | Instant GitHub auto-deploy, global CDN, automatic HTTPS, built for React/Vite. | Hosts only the frontend UI; cannot run Python/PyTorch backend. |
| **Backend** | **Render** | **Free** (512 MB RAM) or **\$25/mo** (Standard, 2 GB RAM) | Easy GitHub integration, supports Python & Docker, automatic HTTPS. | **1) Free tier sleeps after 15 min idle** (30–60s cold start). **2) 512 MB RAM limit** on Free/Starter (\$7/mo): PyTorch + `all-MiniLM-L6-v2` + SpaCy often exceeds 512 MB and may crash with Out-Of-Memory unless you either set `DISABLE_TRANSFORMER_MODEL=true` (uses built-in TF-IDF fallback) or upgrade to **2 GB RAM**. **3) Ephemeral disk**: local SQLite resets on every restart/redeploy. |
| **Database** | **PostgreSQL** (Render PostgreSQL or **Neon** / **Supabase**) | **Free** (Neon/Supabase) or Render Free (expires after 30 days) / **\$7/mo** | Persistent across restarts and redeploys; concurrent writes safe; works out of the box via `DATABASE_URL`. | Render's own free PostgreSQL expires after 30 days; **Neon** (`neon.tech`) offers a permanent free PostgreSQL tier. |

> **Why SQLite is NOT safe on Render's Free Tier:**
> Render's free Web Services use an **ephemeral filesystem**. Any data saved to `resume_screening_v2.db` is permanently wiped whenever Render restarts, sleeps, or redeploys your app. Persistent SQLite on Render requires adding a **Render Persistent Disk** (only available on paid plans, starting at \$7/mo web service + \$0.25/GB/mo disk). Using **PostgreSQL** via `DATABASE_URL` solves this cleanly for free.

---

### Option B (Best Free Option for Full PyTorch ML): Hugging Face Spaces (Docker)

| Component | Platform | Cost | Advantages | Limitations |
|---|---|---|---|---|
| **Full App (UI + API + ML)** | **Hugging Face Spaces (Docker)** | **Free** (2 vCPU, **16 GB RAM**) | Runs the included `Dockerfile` serving **both** React UI and FastAPI backend under one URL, with **16 GB RAM** (plenty for `all-MiniLM-L6-v2` + SpaCy). | Space sleeps after ~48 hours of inactivity; local container disk still resets on rebuild unless connected to external PostgreSQL (`DATABASE_URL`). |

Both Option A (Vercel + Render + PostgreSQL) and Option B (Hugging Face Spaces) are fully supported by this codebase. Follow the steps below for your chosen option.

---

## 2. Step-by-Step: Prepare & Push to GitHub

1. **Verify sensitive/local files are ignored** (already configured in `.gitignore`):
   - `venv/`, `frontend/node_modules/`, `frontend/dist/`
   - `*.db`, `/backend/uploads/`, `/sample_resumes/`
   - `.env`, `.env.*` (only `.env.example` is tracked)
2. **Verify your repository status** in PowerShell inside `C:\Users\J.manodatta kumar\Downloads\ai_resume_screening`:
   ```powershell
   git status
   ```
   Confirm that **no** `.env`, `.db`, or personal resume files appear in the list.
3. **Commit and push** to your GitHub repository (`https://github.com/Manodatta274/ai_resume_screening.git`):
   ```powershell
   git add .gitignore .env.example Dockerfile .dockerignore DEPLOYMENT_GUIDE.md README.md backend/ frontend/
   git commit -m "Prepare project for production deployment"
   git push origin main
   ```
   *(If you do not have a GitHub repository yet: go to [github.com/new](https://github.com/new), name it `ai_resume_screening`, click **Create repository**, then run `git remote set-url origin https://github.com/<your-username>/ai_resume_screening.git` and `git push -u origin main`.)*

---

## 3. Step-by-Step (Option A): Deploy PostgreSQL + Render Backend + Vercel Frontend

### Part 1: Create a Free Persistent PostgreSQL Database (Neon)
*(You can skip Neon and use Render PostgreSQL if you prefer, keeping in mind Render's free DB expires after 30 days.)*
1. Go to [neon.tech](https://neon.tech) and sign in with GitHub.
2. Click **Create Project** → enter name `ai-resume-screening` → click **Create**.
3. On the Dashboard, copy the **Connection String** (looks like `postgresql://neondb_owner:...@ep-xxx.aws.neon.tech/neondb?sslmode=require`).
4. Keep this URL private — **never commit it to GitHub**.

### Part 2: Deploy the FastAPI Backend on Render
1. Go to [dashboard.render.com](https://dashboard.render.com) and sign in with GitHub.
2. Click **New +** → **Web Service**.
3. Select **Build and deploy from a Git repository** → click **Next**.
4. Find `ai_resume_screening` and click **Connect**.
5. Fill in the service settings:
   - **Name:** `ai-resume-screening-api`
   - **Region:** Choose nearest region (e.g., Singapore or Oregon)
   - **Branch:** `main`
   - **Root Directory:** *(leave blank)*
   - **Language / Runtime:** `Python 3`
   - **Build Command:**
     ```bash
     pip install --upgrade pip && pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch && pip install --no-cache-dir -r backend/requirements.txt && python -m spacy download en_core_web_sm
     ```
   - **Start Command:**
     ```bash
     uvicorn backend.main:app --host 0.0.0.0 --port $PORT
     ```
   - **Instance Type:** Select **Free** (or **Standard 2 GB** if you want full Sentence-Transformers embeddings without memory limits).
6. Scroll to **Advanced** → **Health Check Path** → enter:
   ```text
   /health
   ```
7. Under **Environment Variables**, click **Add Environment Variable** for each:
   - `DATABASE_URL` = *(paste your Neon/Render PostgreSQL connection string)*
   - `CORS_ORIGINS` = `*` *(we will lock this down to your exact Vercel URL right after Part 3)*
   - `CLEANUP_UPLOADS` = `true`
   - `LOG_LEVEL` = `INFO`
   - **Only if using Render Free (512 MB RAM)** and the deploy hits an Out-Of-Memory error: add `DISABLE_TRANSFORMER_MODEL` = `true` (switches similarity scoring cleanly to the built-in TF-IDF fallback).
8. Click **Create Web Service** and wait 3–6 minutes for the build to finish.
9. Once **Live**, copy your backend URL from the top-left (e.g., `https://ai-resume-screening-api.onrender.com`) and test `https://ai-resume-screening-api.onrender.com/health` in your browser. You should see JSON containing `"status": "healthy"` and `"database": "connected"`.

### Part 3: Deploy the React Frontend on Vercel
1. Go to [vercel.com](https://vercel.com) and sign in with GitHub.
2. Click **Add New...** → **Project**.
3. Find `ai_resume_screening` and click **Import**.
4. Configure the project:
   - **Project Name:** `ai-resume-screening`
   - **Framework Preset:** `Vite` (auto-detected)
   - **Root Directory:** Click **Edit** → select `frontend` → click **Continue**
   - **Build Command:** `npm run build`
   - **Output Directory:** `dist`
5. Expand **Environment Variables** and add:
   - **Name:** `VITE_API_BASE_URL`
   - **Value:** `https://ai-resume-screening-api.onrender.com/api` *(replace with your exact Render URL from Part 2)*
6. Click **Deploy** and wait ~1 minute.
7. Copy your live Vercel URL (e.g., `https://ai-resume-screening.vercel.app`).

### Part 4: Lock Down Production CORS on Render
1. Go back to your Render dashboard → `ai-resume-screening-api` → **Environment**.
2. Update `CORS_ORIGINS` from `*` to your exact Vercel URL (no trailing slash):
   ```text
   https://ai-resume-screening.vercel.app
   ```
3. Click **Save Changes** (Render will automatically restart with strict CORS enabled).

---

## 4. Alternative (Option B): Single-URL Free Deployment on Hugging Face Spaces (16 GB RAM)

Use this option if you want **full `all-MiniLM-L6-v2` Sentence-Transformers embeddings for free** without 512 MB RAM limits:

1. Create a free account at [huggingface.co](https://huggingface.co).
2. Go to [huggingface.co/new-space](https://huggingface.co/new-space):
   - **Space name:** `ai-resume-screening`
   - **License:** `mit`
   - **Select the Space SDK:** **Docker** → **Blank**
   - **Space hardware:** **CPU basic · 2 vCPU · 16 GB · Free**
   - **Visibility:** `Public`
3. Click **Create Space**.
4. In PowerShell inside your project folder, add the Space remote and push:
   ```powershell
   git remote add space https://huggingface.co/spaces/<your-hf-username>/ai-resume-screening
   git push space main
   ```
   *(If prompted for a password, create a Write Access Token at `huggingface.co/settings/tokens` and paste it as the password.)*
5. In your Space's **Settings** → **Variables and secrets**, optionally add:
   - Secret `DATABASE_URL` = *(your Neon PostgreSQL connection string so data persists across rebuilds)*
   - Variable `CLEANUP_UPLOADS` = `true`
6. Wait ~5–8 minutes for the Docker build on the **Logs** tab. Your live public URL will be:
   `https://<your-hf-username>-ai-resume-screening.hf.space`

---

## 5. Final Live Verification Checklist

Once your frontend and backend are live, test every item below before sharing the URL:

1. **Frontend loads:** Open your public frontend URL (`https://...vercel.app` or `https://...hf.space`) and confirm the dashboard renders cleanly.
2. **Backend health check:** Open `<backend-url>/health` and verify `"status": "healthy"` and `"database": "connected"`.
3. **No localhost calls in browser:** Open browser **DevTools (`F12`) → Network tab** → refresh the page → verify every API call goes to your live backend domain (zero requests to `127.0.0.1` or `localhost`).
4. **Job description creation:** Click a sample JD (or enter your own) → click **Save & Parse Job Description** → verify `Job ID #... Active` and extracted skills appear.
5. **PDF & DOCX upload + AI scoring:** Upload one `.pdf` resume and one `.docx` resume → click **Screen & Rank Resumes** → confirm scores, statuses (`SHORTLISTED` / `UNDER REVIEW` / `NOT SHORTLISTED`), and rankings populate.
6. **Candidate details modal:** Click **View Details** on a candidate → verify semantic similarity, skill match, ATS score, matched/missing skills, recommendations, and explanation render properly.
7. **Database persistence:** Refresh the browser page (and restart/redeploy backend if testing persistence) → confirm saved candidates remain in the rankings table.

