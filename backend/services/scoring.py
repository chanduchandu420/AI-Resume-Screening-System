from typing import List

# Canonical scoring weights
WEIGHT_SEMANTIC = 0.60
WEIGHT_SKILL = 0.30
WEIGHT_ATS = 0.10

# Status Thresholds
THRESHOLD_SHORTLISTED = 75.0
THRESHOLD_UNDER_REVIEW = 60.0

def calculate_overall_score(similarity_score: float, skill_match_score: float, ats_score: float) -> float:
    """
    Computes the final candidate screening score using the verified formula:
    Final Score = (0.60 * Semantic Similarity) + (0.30 * Skill Match) + (0.10 * ATS Score)
    
    Ensures component scores are clamped to [0.0, 100.0] and returns a rounded float.
    """
    sim_clamped = max(0.0, min(100.0, float(similarity_score)))
    skill_clamped = max(0.0, min(100.0, float(skill_match_score)))
    ats_clamped = max(0.0, min(100.0, float(ats_score)))
    
    score = (WEIGHT_SEMANTIC * sim_clamped) + (WEIGHT_SKILL * skill_clamped) + (WEIGHT_ATS * ats_clamped)
    clamped = max(0.0, min(100.0, score))
    return round(clamped, 2)

def determine_status(overall_score: float) -> str:
    """
    Assigns candidate ranking status based on established score thresholds:
    - SHORTLISTED: Score >= 75.0
    - UNDER REVIEW: 60.0 <= Score < 75.0
    - NOT SHORTLISTED: Score < 60.0
    """
    if overall_score >= THRESHOLD_SHORTLISTED:
        return "SHORTLISTED"
    elif overall_score >= THRESHOLD_UNDER_REVIEW:
        return "UNDER REVIEW"
    else:
        return "NOT SHORTLISTED"

def generate_explanation(
    overall_score: float, 
    similarity_score: float, 
    skill_match: float, 
    ats_score: float, 
    matched_skills: list, 
    missing_skills: list, 
    status: str
) -> str:
    """
    Generates a human-interpretable, transparent explanation of the AI screening decision.
    """
    explanation_parts = []
    
    explanation_parts.append(
        f"Overall Score: {overall_score}/100 [Formula: 60% Semantic ({similarity_score}%) + "
        f"30% Skill Match ({skill_match}%) + 10% ATS ({ats_score}/100)]. "
    )
    
    if status == "SHORTLISTED":
        exp = f"Candidate is SHORTLISTED. The resume exhibits high semantic alignment with the role ({similarity_score}%) "
        if matched_skills:
            top_matched = ', '.join(matched_skills[:6])
            exp += f"and satisfies core technical requirements: {top_matched}. "
        else:
            exp += "and aligns comprehensively with the domain requirements. "
        if missing_skills:
            exp += f"Minor skill gaps to verify during interview: {', '.join(missing_skills[:3])}."
        explanation_parts.append(exp)
            
    elif status == "UNDER REVIEW":
        exp = f"Candidate is placed UNDER REVIEW. Moderate semantic alignment ({similarity_score}%) "
        if matched_skills:
            exp += f"with several key competencies confirmed: {', '.join(matched_skills[:5])}. "
        if missing_skills:
            exp += f"Noticeable skill gaps requiring recruiter assessment: {', '.join(missing_skills[:5])}."
        explanation_parts.append(exp)
            
    else:  # NOT SHORTLISTED
        exp = f"Candidate is NOT SHORTLISTED. The resume has limited semantic alignment with the role ({similarity_score}%) "
        if missing_skills:
            exp += f"and is missing critical required competencies: {', '.join(missing_skills[:6])}."
        explanation_parts.append(exp)
            
    return "".join(explanation_parts)

def generate_recommendations(missing_skills: list) -> List[str]:
    """
    Generates actionable learning and career progression recommendations based on identified skill gaps.
    """
    recommendations = []
    for skill in missing_skills[:5]:
        recommendations.append(f"Consider acquiring hands-on project experience or certification in {skill}.")
    
    if not recommendations:
        recommendations.append("Your profile is a strong match. Focus on deepening existing expertise.")
        recommendations.append("Profile demonstrates strong alignment with all listed technical requirements. Recommended for immediate technical interview.")
        
    return recommendations
