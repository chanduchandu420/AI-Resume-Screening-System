from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, Text
from sqlalchemy.orm import relationship
import datetime
from backend.database.database import Base, engine

class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    job_description = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    candidates = relationship("Candidate", back_populates="job", cascade="all, delete-orphan")


class Candidate(Base):
    __tablename__ = "candidates"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id"))
    name = Column(String, index=True)
    email = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    education = Column(Text, nullable=True)
    experience = Column(Text, nullable=True)
    certifications = Column(Text, nullable=True, default="[]")
    projects = Column(Text, nullable=True, default="[]")
    resume_filename = Column(String)
    resume_text = Column(Text)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    job = relationship("Job", back_populates="candidates")
    analysis = relationship("AnalysisResult", back_populates="candidate", uselist=False, cascade="all, delete-orphan")


class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    id = Column(Integer, primary_key=True, index=True)
    candidate_id = Column(Integer, ForeignKey("candidates.id"))
    similarity_score = Column(Float)
    skill_match_score = Column(Float)
    ats_score = Column(Float, default=0.0)
    overall_score = Column(Float)
    matched_skills = Column(Text)  # Stored as JSON string
    missing_skills = Column(Text)  # Stored as JSON string
    recommended_skills = Column(Text, default="[]")  # Stored as JSON string
    status = Column(String)
    explanation = Column(Text)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    candidate = relationship("Candidate", back_populates="analysis")

def init_db():
    """
    Creates all tables and safely applies migrations if new columns are missing.
    Preserves all existing data.
    """
    Base.metadata.create_all(bind=engine)
    
    # Safe migration for newly added columns in SQLite
    if engine.dialect.name == "sqlite":
        with engine.connect() as conn:
            try:
                # Check candidate table columns
                result = conn.exec_driver_sql("PRAGMA table_info(candidates)")
                existing_cols = [row[1] for row in result.fetchall()]
                
                if "certifications" not in existing_cols:
                    conn.exec_driver_sql("ALTER TABLE candidates ADD COLUMN certifications TEXT DEFAULT '[]'")
                if "projects" not in existing_cols:
                    conn.exec_driver_sql("ALTER TABLE candidates ADD COLUMN projects TEXT DEFAULT '[]'")
                conn.commit()
            except Exception:
                # If not yet created, create_all already handled it
                pass
