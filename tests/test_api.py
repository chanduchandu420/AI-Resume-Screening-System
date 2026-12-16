import os
import io
import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

SAMPLE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sample_resumes")

def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "online"
    assert "docs_url" in data

def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_create_job_empty_fails():
    response = client.post("/api/jobs", data={"job_description": "   "})
    assert response.status_code == 400
    assert "empty" in response.json()["detail"].lower()

def test_create_job_too_short_fails():
    response = client.post("/api/jobs", data={"job_description": "short"})
    assert response.status_code == 400
    assert "too short" in response.json()["detail"].lower()

def test_create_job_success():
    jd_text = "Looking for a Cloud Engineer with Python, React, AWS, Docker, Kubernetes, and SQL."
    response = client.post("/api/jobs", data={"job_description": jd_text})
    assert response.status_code == 200
    data = response.json()
    assert "job_id" in data
    assert "extracted_skills" in data
    assert "Python" in data["extracted_skills"]
    assert "AWS" in data["extracted_skills"]

def test_get_dashboard_stats():
    response = client.get("/api/dashboard")
    assert response.status_code == 200
    data = response.json()
    assert "total_resumes" in data
    assert "shortlisted" in data
    assert "avg_match_score" in data

def test_get_candidates():
    response = client.get("/api/candidates")
    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_get_candidate_details_not_found():
    response = client.get("/api/candidates/999999")
    assert response.status_code == 404

def test_screen_resumes_invalid_job_id():
    fake_file = io.BytesIO(b"%PDF-1.4 dummy content")
    files = [("files", ("test.pdf", fake_file, "application/pdf"))]
    response = client.post("/api/screen", data={"job_id": 999999}, files=files)
    assert response.status_code == 404

def test_screen_resumes_invalid_file_extension():
    # Create valid job first
    jd_res = client.post("/api/jobs", data={"job_description": "Software engineer with Python and Docker."})
    job_id = jd_res.json()["job_id"]

    fake_file = io.BytesIO(b"some text")
    files = [("files", ("test.txt", fake_file, "text/plain"))]
    response = client.post("/api/screen", data={"job_id": job_id}, files=files)
    assert response.status_code == 400
    assert "Unsupported file extension" in response.json()["detail"]

def test_screen_real_resume():
    pdf_path = os.path.join(SAMPLE_DIR, "Rahul_Resume.pdf")
    if os.path.exists(pdf_path):
        jd_res = client.post("/api/jobs", data={
            "job_description": "We need a Senior Data Scientist skilled in Python, SQL, Machine Learning, Pandas, Scikit-learn, and NLP."
        })
        job_id = jd_res.json()["job_id"]

        with open(pdf_path, "rb") as f:
            files = [("files", ("Rahul_Resume.pdf", f, "application/pdf"))]
            response = client.post("/api/screen", data={"job_id": job_id}, files=files)
        
        assert response.status_code == 200
        data = response.json()
        assert data["processed_count"] >= 1
        cand = data["results"][0]
        assert cand["overall_score"] > 50.0
        assert cand["status"] in ["SHORTLISTED", "UNDER REVIEW", "NOT SHORTLISTED"]
