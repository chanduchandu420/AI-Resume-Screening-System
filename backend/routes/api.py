import os
import json
import logging
from typing import List, Optional
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from sqlalchemy.orm import Session

from backend.database.database import get_db
from backend.models.models import Job, Candidate, AnalysisResult
from backend.utils.file_parser import (
    extract_text_with_details, 
    validate_file_upload,
    SUPPORTED_EXTENSIONS
)
from backend.ml.nlp_pipeline import (
    extract_skills, 
    calculate_similarity, 
    calculate_skill_match, 
    extract_entities, 
    extract_candidate_name,
    calculate_ats_score,
    format_skill_name
)
from backend.services.scoring import (
    calculate_overall_score, 
    determine_status, 
    generate_explanation, 
    generate_recommendations
)

logger = logging.getLogger("resume_screening.api")

router = APIRouter()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPLOAD_ROOT = os.environ.get("DATA_DIR", BASE_DIR)
UPLOAD_DIR = os.path.join(UPLOAD_ROOT, "uploads")
CLEANUP_UPLOADS = os.environ.get("CLEANUP_UPLOADS", "").lower() in {"1", "true", "yes"}
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("/jobs")
def create_job(job_description: str = Form(...), db: Session = Depends(get_db)):
    """
    Validates and stores a new Job Description in the database.
    """
    cleaned_jd = job_description.strip()
    if not cleaned_jd:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Job description cannot be empty."
        )
    if len(cleaned_jd) < 15:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Job description is too short. Please provide a descriptive job role."
        )

    job = Job(job_description=cleaned_jd)
    db.add(job)
    db.commit()
    db.refresh(job)
    
    extracted_skills = extract_skills(cleaned_jd)
    formatted_skills = [format_skill_name(s) for s in extracted_skills]
    
    return {
        "message": "Job Description saved successfully", 
        "job_id": job.id,
        "extracted_skills": formatted_skills
    }


@router.post("/screen")
async def screen_resumes(
    job_id: int = Form(...), 
    files: List[UploadFile] = File(...), 
    db: Session = Depends(get_db)
):
    """
    Processes uploaded resumes (PDF / DOCX) against the specified Job Description.
    Calculates Semantic Similarity, Skill Match, and ATS Completeness scores.
    """
    try:
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, 
                detail=f"Job description with ID {job_id} not found."
            )

        if not files or len(files) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, 
                detail="Please upload at least one resume file."
            )

        jd_text = job.job_description
        jd_skills = extract_skills(jd_text)

        results = []
        failed_files = []

        for file in files:
            # 1. Sanitize filename to prevent directory traversal
            clean_filename = os.path.basename(file.filename or "unknown_resume")
            
            # Read file content safely
            content = await file.read()
            file_size = len(content)

            # 2. File validation
            is_valid, validation_error = validate_file_upload(clean_filename, file_size)
            if not is_valid:
                failed_files.append({"filename": clean_filename, "reason": validation_error})
                continue

            # 3. Save to uploads directory (scoped by job_id to prevent filename collisions)
            disk_filename = f"job{job.id}_{clean_filename}"
            file_location = os.path.join(UPLOAD_DIR, disk_filename)
            try:
                with open(file_location, "wb") as f_out:
                    f_out.write(content)
            except Exception as io_err:
                failed_files.append({"filename": clean_filename, "reason": f"Failed to save file: {str(io_err)}"})
                continue

            # 4. Extract text
            try:
                extraction_result = extract_text_with_details(file_location)
            finally:
                if CLEANUP_UPLOADS and os.path.isfile(file_location):
                    try:
                        os.remove(file_location)
                    except OSError:
                        pass
            if not extraction_result["success"] or not extraction_result["text"].strip():
                failed_files.append({
                    "filename": clean_filename, 
                    "reason": extraction_result.get("error", "No readable text could be extracted.")
                })
                continue

            resume_text = extraction_result["text"]

            # 5. NLP Analysis & Entity Extraction
            resume_skills = extract_skills(resume_text)
            entities = extract_entities(resume_text)
            candidate_name = extract_candidate_name(resume_text, fallback_filename=clean_filename)

            # 6. Scoring Calculations
            similarity_score = calculate_similarity(jd_text, resume_text)
            skill_match_score = calculate_skill_match(jd_skills, resume_skills)
            ats_score = calculate_ats_score(resume_text, entities, skill_match_score)
            overall_score = calculate_overall_score(similarity_score, skill_match_score, ats_score)
            cand_status = determine_status(overall_score)

            # 7. Format skills for recruiter explainability
            formatted_jd_skills = [format_skill_name(s) for s in jd_skills]
            formatted_resume_skills = [format_skill_name(s) for s in resume_skills]

            matched = sorted(list(set(formatted_jd_skills).intersection(set(formatted_resume_skills))))
            missing = sorted(list(set(formatted_jd_skills) - set(formatted_resume_skills)))

            explanation = generate_explanation(
                overall_score=overall_score,
                similarity_score=similarity_score,
                skill_match=skill_match_score,
                ats_score=ats_score,
                matched_skills=matched,
                missing_skills=missing,
                status=cand_status
            )
            recommendations = generate_recommendations(missing)

            # 8. Duplicate Prevention: Check if this resume was already screened for this job
            existing_candidate = db.query(Candidate).filter(
                Candidate.job_id == job.id,
                Candidate.resume_filename == clean_filename
            ).first()

            if existing_candidate:
                # Update existing candidate record
                candidate = existing_candidate
                candidate.name = candidate_name
                candidate.email = entities.get("email")
                candidate.phone = entities.get("phone")
                candidate.education = json.dumps(entities.get("education", []))
                candidate.experience = json.dumps(entities.get("experience", []))
                candidate.certifications = json.dumps(entities.get("certifications", []))
                candidate.projects = json.dumps(entities.get("projects", []))
                candidate.resume_text = resume_text

                # Update analysis result
                analysis = db.query(AnalysisResult).filter(AnalysisResult.candidate_id == candidate.id).first()
                if analysis:
                    analysis.similarity_score = similarity_score
                    analysis.skill_match_score = skill_match_score
                    analysis.ats_score = ats_score
                    analysis.overall_score = overall_score
                    analysis.matched_skills = json.dumps(matched)
                    analysis.missing_skills = json.dumps(missing)
                    analysis.recommended_skills = json.dumps(recommendations)
                    analysis.status = cand_status
                    analysis.explanation = explanation
            else:
                candidate = Candidate(
                    job_id=job.id,
                    name=candidate_name,
                    email=entities.get("email"),
                    phone=entities.get("phone"),
                    education=json.dumps(entities.get("education", [])),
                    experience=json.dumps(entities.get("experience", [])),
                    certifications=json.dumps(entities.get("certifications", [])),
                    projects=json.dumps(entities.get("projects", [])),
                    resume_filename=clean_filename,
                    resume_text=resume_text
                )
                db.add(candidate)
                db.flush()

                analysis = AnalysisResult(
                    candidate_id=candidate.id,
                    similarity_score=similarity_score,
                    skill_match_score=skill_match_score,
                    ats_score=ats_score,
                    overall_score=overall_score,
                    matched_skills=json.dumps(matched),
                    missing_skills=json.dumps(missing),
                    recommended_skills=json.dumps(recommendations),
                    status=cand_status,
                    explanation=explanation
                )
                db.add(analysis)

            db.commit()

            results.append({
                "candidate_id": candidate.id,
                "name": candidate.name,
                "overall_score": overall_score,
                "similarity_score": similarity_score,
                "skill_match_score": skill_match_score,
                "ats_score": ats_score,
                "status": cand_status
            })

        # Check if all files failed
        if len(results) == 0 and len(failed_files) > 0:
            reasons_summary = "; ".join([f"{f['filename']}: {f['reason']}" for f in failed_files])
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, 
                detail=f"All uploaded files failed processing: {reasons_summary}"
            )

        return {
            "message": "Screening completed successfully", 
            "processed_count": len(results), 
            "results": results,
            "failed_files": failed_files
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in screen_resumes: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
            detail="An unexpected error occurred while processing resumes. Please verify file integrity."
        )


@router.get("/dashboard")
def get_dashboard_stats(db: Session = Depends(get_db)):
    """
    Returns aggregate screening statistics for the frontend dashboard.
    """
    candidates = db.query(Candidate).all()
    total_resumes = len(candidates)
    
    results = db.query(AnalysisResult).all()
    shortlisted = sum(1 for r in results if r.status == "SHORTLISTED")
    under_review = sum(1 for r in results if r.status == "UNDER REVIEW")
    not_shortlisted = sum(1 for r in results if r.status == "NOT SHORTLISTED")
    
    avg_score = round(sum(r.overall_score for r in results) / len(results), 2) if results else 0.0
    
    top_candidate = ""
    top_score = 0.0
    if results:
        top_res = max(results, key=lambda x: x.overall_score)
        top_score = top_res.overall_score
        top_cand = db.query(Candidate).filter(Candidate.id == top_res.candidate_id).first()
        if top_cand:
            top_candidate = top_cand.name

    return {
        "total_resumes": total_resumes,
        "shortlisted": shortlisted,
        "under_review": under_review,
        "not_shortlisted": not_shortlisted,
        "avg_match_score": avg_score,
        "top_candidate": top_candidate,
        "top_score": top_score
    }


@router.get("/candidates")
def get_candidates(db: Session = Depends(get_db)):
    """
    Returns candidate list sorted descending by overall screening score.
    """
    candidates = db.query(Candidate).all()
    output = []
    for c in candidates:
        ans = db.query(AnalysisResult).filter(AnalysisResult.candidate_id == c.id).first()
        if ans:
            output.append({
                "id": c.id,
                "name": c.name,
                "score": ans.overall_score,
                "status": ans.status,
                "similarity_score": ans.similarity_score,
                "skill_match_score": ans.skill_match_score,
                "ats_score": ans.ats_score,
                "email": c.email,
                "resume_filename": c.resume_filename
            })
    output.sort(key=lambda x: x['score'], reverse=True)
    return output


@router.get("/candidates/{candidate_id}")
def get_candidate_details(candidate_id: int, db: Session = Depends(get_db)):
    """
    Returns granular candidate screening breakdown, scores, matched/missing skills,
    entities, and explainable AI insights.
    """
    candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if not candidate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail=f"Candidate with ID {candidate_id} not found."
        )
        
    ans = db.query(AnalysisResult).filter(AnalysisResult.candidate_id == candidate.id).first()
    
    education = []
    experience = []
    certifications = []
    projects = []
    
    try:
        education = json.loads(candidate.education) if candidate.education else []
    except Exception:
        pass
    try:
        experience = json.loads(candidate.experience) if candidate.experience else []
    except Exception:
        pass
    try:
        certifications = json.loads(candidate.certifications) if candidate.certifications else []
    except Exception:
        pass
    try:
        projects = json.loads(candidate.projects) if candidate.projects else []
    except Exception:
        pass

    matched_skills = []
    missing_skills = []
    recommended_skills = []
    
    if ans:
        try:
            matched_skills = json.loads(ans.matched_skills) if ans.matched_skills else []
        except Exception:
            pass
        try:
            missing_skills = json.loads(ans.missing_skills) if ans.missing_skills else []
        except Exception:
            pass
        try:
            recommended_skills = json.loads(ans.recommended_skills) if ans.recommended_skills else []
        except Exception:
            pass

    return {
        "id": candidate.id,
        "name": candidate.name,
        "email": candidate.email,
        "phone": candidate.phone,
        "education": education,
        "experience": experience,
        "certifications": certifications,
        "projects": projects,
        "resume_filename": candidate.resume_filename,
        "resume_text": candidate.resume_text,
        "overall_score": ans.overall_score if ans else 0.0,
        "ats_score": ans.ats_score if ans else 0.0,
        "jd_similarity": ans.similarity_score if ans else 0.0,
        "skill_match": ans.skill_match_score if ans else 0.0,
        "status": ans.status if ans else "N/A",
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "recommended_skills": recommended_skills,
        "explanation": ans.explanation if ans else "No analysis available for this candidate."
    }


@router.delete("/results")
def clear_all_results(db: Session = Depends(get_db)):
    """
    Clears all saved jobs, candidates, analysis results, and uploaded files.
    """
    try:
        db.query(AnalysisResult).delete()
        db.query(Candidate).delete()
        db.query(Job).delete()
        db.commit()
        
        if os.path.exists(UPLOAD_DIR):
            for file in os.listdir(UPLOAD_DIR):
                file_path = os.path.join(UPLOAD_DIR, file)
                if os.path.isfile(file_path):
                    try:
                        os.remove(file_path)
                    except Exception:
                        pass
                
        return {"message": "All data and temporary resume files cleared successfully."}
    except Exception as e:
        db.rollback()
        logger.error(f"Error in clear_all_results: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to clear application data."
        )
