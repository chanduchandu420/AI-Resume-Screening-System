import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.database.database import Base
from backend.models.models import Job, Candidate, AnalysisResult

# Use an in-memory SQLite database for isolated database unit testing
TEST_DB_URL = "sqlite:///:memory:"

@pytest.fixture
def db_session():
    engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)

def test_create_job(db_session):
    job = Job(job_description="Test Job Description for Python Developer")
    db_session.add(job)
    db_session.commit()
    db_session.refresh(job)

    assert job.id is not None
    assert job.job_description == "Test Job Description for Python Developer"

def test_candidate_and_analysis_relationship(db_session):
    job = Job(job_description="Software Engineer role")
    db_session.add(job)
    db_session.commit()

    cand = Candidate(
        job_id=job.id,
        name="Alice Candidate",
        email="alice@example.com",
        phone="+1-555-0100",
        education='["B.S. in Computer Science"]',
        experience='["Software Engineer"]',
        certifications='["AWS Certified Solutions Architect"]',
        projects='["Cloud Migration Project"]',
        resume_filename="alice_resume.pdf",
        resume_text="Alice's resume text with Python and AWS."
    )
    db_session.add(cand)
    db_session.commit()
    db_session.refresh(cand)

    analysis = AnalysisResult(
        candidate_id=cand.id,
        similarity_score=75.0,
        skill_match_score=80.0,
        ats_score=90.0,
        overall_score=78.0,
        matched_skills='["Python", "AWS"]',
        missing_skills='["Docker"]',
        recommended_skills='["Learn Docker"]',
        status="SHORTLISTED",
        explanation="Candidate is shortlisted due to strong skills."
    )
    db_session.add(analysis)
    db_session.commit()

    # Query back
    fetched_cand = db_session.query(Candidate).filter(Candidate.id == cand.id).first()
    assert fetched_cand is not None
    assert fetched_cand.analysis is not None
    assert fetched_cand.analysis.overall_score == 78.0
    assert fetched_cand.analysis.status == "SHORTLISTED"

def test_cascade_deletion(db_session):
    job = Job(job_description="Test Job for Deletion")
    db_session.add(job)
    db_session.commit()

    cand = Candidate(job_id=job.id, name="Temp Candidate", resume_filename="temp.pdf", resume_text="temp")
    db_session.add(cand)
    db_session.commit()

    analysis = AnalysisResult(candidate_id=cand.id, overall_score=50.0, status="NOT SHORTLISTED")
    db_session.add(analysis)
    db_session.commit()

    cand_id = cand.id
    # Delete job -> should cascade to candidate and analysis
    db_session.delete(job)
    db_session.commit()

    assert db_session.query(Candidate).filter(Candidate.id == cand_id).first() is None
    assert db_session.query(AnalysisResult).filter(AnalysisResult.candidate_id == cand_id).first() is None

def test_empty_database_queries(db_session):
    candidates = db_session.query(Candidate).all()
    assert len(candidates) == 0
    results = db_session.query(AnalysisResult).all()
    assert len(results) == 0
    jobs = db_session.query(Job).all()
    assert len(jobs) == 0
