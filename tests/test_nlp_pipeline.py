import pytest
from backend.ml.nlp_pipeline import (
    extract_skills,
    calculate_skill_match,
    calculate_similarity,
    extract_entities,
    extract_candidate_name,
    calculate_ats_score,
    format_skill_name,
    TECHNICAL_SKILLS,
    SKILL_ALIASES
)

def test_extract_skills_canonical():
    text = "Proficient in Python, SQL, Docker, AWS, React and Kubernetes."
    skills = extract_skills(text)
    assert "python" in skills
    assert "sql" in skills
    assert "docker" in skills
    assert "aws" in skills
    assert "react" in skills
    assert "kubernetes" in skills

def test_extract_skills_aliases():
    text = "Experienced in React.js, K8s, Golang, Scikit-learn, and Node.js."
    skills = extract_skills(text)
    assert "react" in skills
    assert "kubernetes" in skills
    assert "go" in skills
    assert "scikit-learn" in skills
    assert "node.js" in skills

def test_extract_skills_multiword():
    text = "Strong background in Machine Learning, Deep Learning, Computer Vision and Power BI."
    skills = extract_skills(text)
    assert "machine learning" in skills
    assert "deep learning" in skills
    assert "computer vision" in skills
    assert "power bi" in skills

def test_extract_skills_empty():
    assert extract_skills("") == []
    assert extract_skills("No technical skills mentioned here.") == []

def test_calculate_skill_match_perfect():
    jd = ["python", "react", "docker"]
    resume = ["python", "docker", "react", "git"]
    score = calculate_skill_match(jd, resume)
    assert score == 100.0

def test_calculate_skill_match_partial():
    jd = ["python", "react", "docker", "aws"]
    resume = ["python", "aws"]
    score = calculate_skill_match(jd, resume)
    assert score == 50.0

def test_calculate_skill_match_zero():
    jd = ["python", "react"]
    resume = ["java", "sql"]
    score = calculate_skill_match(jd, resume)
    assert score == 0.0

def test_calculate_skill_match_empty_jd():
    assert calculate_skill_match([], ["python"]) == 0.0

def test_extract_candidate_name_explicit():
    text = "Name: Rajesh Kumar\nEmail: rajesh@example.com\nSoftware Engineer"
    name = extract_candidate_name(text)
    assert "Rajesh" in name and "Kumar" in name

def test_extract_candidate_name_fallback_filename():
    name = extract_candidate_name("", fallback_filename="Arjun_Resume.pdf")
    assert "Arjun" in name

def test_extract_entities_contact_info():
    text = "Contact: john.doe@email.com, Phone: +1-555-0199\nBachelor of Science in Computer Science\nSoftware Engineer at TechCorp"
    entities = extract_entities(text)
    assert entities["email"] == "john.doe@email.com"
    assert "555-0199" in entities["phone"]
    assert len(entities["education"]) > 0
    assert len(entities["experience"]) > 0

def test_ats_score_calculation():
    entities = {
        "email": "test@example.com",
        "phone": "+1-555-1234",
        "education": ["B.Tech Computer Science"],
        "experience": ["Software Engineer"]
    }
    # 10 (email) + 10 (phone) + 15 (edu) + 15 (exp) = 50 structure
    # plus 100 * 0.5 = 50 skill
    # Total = 100
    ats = calculate_ats_score("resume text", entities, skill_match=100.0)
    assert ats == 100.0

    # Half skill match
    ats_half = calculate_ats_score("resume text", entities, skill_match=50.0)
    assert ats_half == 75.0

def test_calculate_similarity_range():
    jd = "Software engineer with Python and AWS experience."
    resume = "Python developer with extensive AWS cloud experience."
    sim = calculate_similarity(jd, resume)
    assert 0.0 <= sim <= 100.0
    assert sim > 40.0  # Should have high similarity

def test_calculate_similarity_empty():
    assert calculate_similarity("", "Some resume text") == 0.0
    assert calculate_similarity("Some JD", "") == 0.0

def test_format_skill_name():
    assert format_skill_name("sql") == "SQL"
    assert format_skill_name("aws") == "AWS"
    assert format_skill_name("python") == "Python"
    assert format_skill_name("react") == "React"
