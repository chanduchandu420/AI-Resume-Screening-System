import pytest
from backend.evaluate import (
    run_scoring_engine_verification,
    run_classification_evaluation,
    BENCHMARK_DATASET
)

def test_scoring_engine_baseline():
    res = run_scoring_engine_verification()
    assert "baseline_results" in res
    records = res["baseline_results"]
    assert len(records) == 3

    # Check order of scores matches expected ranking
    scores = [r["overall_score"] for r in records]
    assert scores[0] > scores[1] > scores[2]
    assert records[0]["status"] == "SHORTLISTED"
    assert records[2]["status"] == "NOT SHORTLISTED"

def test_classification_benchmark_metrics():
    eval_res = run_classification_evaluation(decision_threshold=60.0)
    assert eval_res["sample_size"] == len(BENCHMARK_DATASET)
    assert 0.0 <= eval_res["accuracy"] <= 1.0
    assert 0.0 <= eval_res["precision"] <= 1.0
    assert 0.0 <= eval_res["recall"] <= 1.0
    assert 0.0 <= eval_res["f1_score"] <= 1.0

    cm = eval_res["confusion_matrix"]
    total_evaluated = cm["tp"] + cm["tn"] + cm["fp"] + cm["fn"]
    assert total_evaluated == len(BENCHMARK_DATASET)
    assert cm["tp"] >= 0
    assert cm["tn"] >= 0
    assert cm["fp"] >= 0
    assert cm["fn"] >= 0

def test_classification_benchmark_threshold_variation():
    # Strict threshold (>= 80.0) -> fewer predicted positives
    strict_res = run_classification_evaluation(decision_threshold=80.0)
    # Lenient threshold (>= 40.0) -> more predicted positives
    lenient_res = run_classification_evaluation(decision_threshold=40.0)

    strict_cm = strict_res["confusion_matrix"]
    lenient_cm = lenient_res["confusion_matrix"]

    assert strict_cm["tp"] <= lenient_cm["tp"]
