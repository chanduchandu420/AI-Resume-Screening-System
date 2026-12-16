import pytest
from backend.services.scoring import (
    calculate_overall_score,
    determine_status,
    generate_explanation,
    generate_recommendations,
    WEIGHT_SEMANTIC,
    WEIGHT_SKILL,
    WEIGHT_ATS,
    THRESHOLD_SHORTLISTED,
    THRESHOLD_UNDER_REVIEW
)

def test_weights_sum_to_one():
    total_weights = WEIGHT_SEMANTIC + WEIGHT_SKILL + WEIGHT_ATS
    assert round(total_weights, 4) == 1.0000

def test_calculate_overall_score_perfect():
    # 60% of 100 + 30% of 100 + 10% of 100 = 100
    score = calculate_overall_score(100.0, 100.0, 100.0)
    assert score == 100.0

def test_calculate_overall_score_zero():
    score = calculate_overall_score(0.0, 0.0, 0.0)
    assert score == 0.0

def test_calculate_overall_score_example():
    # Example: Sim=65.12, Skill=100.0, ATS=100.0
    # 0.60 * 65.12 = 39.072
    # 0.30 * 100.0 = 30.0
    # 0.10 * 100.0 = 10.0
    # Total = 79.072 -> 79.07
    score = calculate_overall_score(65.12, 100.0, 100.0)
    assert score == 79.07

def test_calculate_overall_score_clamping():
    # Negative values clamped to 0
    score_low = calculate_overall_score(-10.0, -20.0, -5.0)
    assert score_low == 0.0
    # Oversized values clamped to 100
    score_high = calculate_overall_score(150.0, 120.0, 110.0)
    assert score_high == 100.0

def test_determine_status_thresholds():
    assert determine_status(75.0) == "SHORTLISTED"
    assert determine_status(90.0) == "SHORTLISTED"
    assert determine_status(74.99) == "UNDER REVIEW"
    assert determine_status(60.0) == "UNDER REVIEW"
    assert determine_status(59.99) == "NOT SHORTLISTED"
    assert determine_status(20.0) == "NOT SHORTLISTED"

def test_generate_explanation():
    exp_short = generate_explanation(
        overall_score=80.0,
        similarity_score=70.0,
        skill_match=100.0,
        ats_score=90.0,
        matched_skills=["Python", "AWS"],
        missing_skills=[],
        status="SHORTLISTED"
    )
    assert "SHORTLISTED" in exp_short
    assert "80.0/100" in exp_short
    assert "Python" in exp_short

    exp_review = generate_explanation(
        overall_score=68.0,
        similarity_score=60.0,
        skill_match=60.0,
        ats_score=70.0,
        matched_skills=["Python"],
        missing_skills=["Docker"],
        status="UNDER REVIEW"
    )
    assert "UNDER REVIEW" in exp_review

    exp_not = generate_explanation(
        overall_score=30.0,
        similarity_score=25.0,
        skill_match=0.0,
        ats_score=20.0,
        matched_skills=[],
        missing_skills=["Python", "AWS"],
        status="NOT SHORTLISTED"
    )
    assert "NOT SHORTLISTED" in exp_not

def test_generate_recommendations():
    recs = generate_recommendations(["Docker", "Kubernetes"])
    assert len(recs) == 2
    assert "Docker" in recs[0]
    assert "Kubernetes" in recs[1]

    # Empty missing skills returns positive feedback
    recs_empty = generate_recommendations([])
    assert len(recs_empty) > 0
    assert "strong match" in recs_empty[0].lower()
