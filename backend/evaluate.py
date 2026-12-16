import os
import sys
from typing import Dict, Any, List, Tuple
from sklearn.metrics import (
    confusion_matrix, 
    accuracy_score, 
    precision_score, 
    recall_score, 
    f1_score, 
    classification_report
)

# Add parent directory so backend modules can be imported
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.ml.nlp_pipeline import (
    extract_skills, 
    calculate_similarity, 
    calculate_skill_match, 
    extract_entities, 
    calculate_ats_score,
    format_skill_name
)
from backend.services.scoring import (
    calculate_overall_score, 
    determine_status, 
    THRESHOLD_SHORTLISTED, 
    THRESHOLD_UNDER_REVIEW
)

# ============================================================================
# 1. SCORING ENGINE HEURISTIC VERIFICATION (PREVIOUS FYP REVIEW DATASET)
# ============================================================================

def run_scoring_engine_verification() -> Dict[str, Any]:
    """
    Executes the exact 3-profile baseline verification dataset from previous reviews.
    Validates formula: Final Score = 0.60 * Sim + 0.30 * Skill + 0.10 * ATS
    """
    print("=" * 70)
    print("PART 1: SCORING ENGINE HEURISTIC VERIFICATION (3-CANDIDATE BASELINE)")
    print("=" * 70)

    job_description = """
    We are looking for a Software Engineer to join our cloud infrastructure team.
    Required skills: Python, React, AWS, Docker, Kubernetes, SQL.
    The ideal candidate should have a Bachelor's degree in Computer Science and prior experience as a Software Engineer.
    """

    resumes = [
        ("Resume 1 (Highly Relevant)", """
        Name: John Doe
        Email: john.doe@email.com
        Phone: +1-555-0198
        Education: Bachelor of Science in Computer Science, State University
        Experience: Software Engineer at TechCorp (2020 - Present). Built cloud-native applications.
        Skills: Python, React, AWS, Docker, Kubernetes, SQL, Git, MongoDB
        """),
        ("Resume 2 (Partially Relevant)", """
        Name: Jane Smith
        Email: jane.smith@email.com
        Education: Bachelor of Arts in Mathematics
        Experience: Data Analyst Intern (2022)
        Skills: Python, SQL, Excel, Tableau, Data Visualization
        """),
        ("Resume 3 (Poorly Relevant)", """
        Name: Bob Builder
        Experience: Construction Manager for 5 years.
        Skills: Project Management, Excel, Leadership, AutoCAD
        """)
    ]

    jd_skills = extract_skills(job_description)
    formatted_jd = [format_skill_name(s) for s in jd_skills]
    print(f"Target Role: Software Engineer / Cloud Infrastructure")
    print(f"Extracted Required Skills ({len(jd_skills)}): {formatted_jd}")
    print("-" * 70)

    results = []

    for name, text in resumes:
        entities = extract_entities(text)
        r_skills = extract_skills(text)
        formatted_r = [format_skill_name(s) for s in r_skills]

        matched = sorted(list(set(formatted_jd).intersection(set(formatted_r))))
        missing = sorted(list(set(formatted_jd) - set(formatted_r)))

        skill_match = calculate_skill_match(jd_skills, r_skills)
        ats_score = calculate_ats_score(text, entities, skill_match)
        semantic_sim = calculate_similarity(job_description, text)
        overall_score = calculate_overall_score(semantic_sim, skill_match, ats_score)
        status = determine_status(overall_score)

        print(f"\n{name}:")
        print(f"  Matched Skills ({len(matched)}): {matched if matched else ['None']}")
        print(f"  Missing Skills ({len(missing)}): {missing if missing else ['None']}")
        print(f"  Semantic Similarity: {semantic_sim:.2f}%")
        print(f"  Skill Match Score:   {skill_match:.2f}%")
        print(f"  ATS Completeness:    {ats_score:.2f}/100")
        print(f"  Final Overall Score: {overall_score:.2f}/100")
        print(f"  Assigned Status:     {status}")

        results.append({
            "name": name,
            "semantic_sim": semantic_sim,
            "skill_match": skill_match,
            "ats_score": ats_score,
            "overall_score": overall_score,
            "status": status
        })

    print("-" * 70)
    return {"baseline_results": results}


# ============================================================================
# 2. REPRODUCIBLE CLASSIFICATION BENCHMARK & CONFUSION MATRIX
# ============================================================================

# Target Job Description for the Classification Benchmark
BENCHMARK_JOB_DESCRIPTION = """
Senior Cloud & Full-Stack Engineer.
Required skills and experience: Python, React, AWS, Docker, Kubernetes, SQL, CI/CD, Git.
Qualifications: Bachelor's degree in Computer Science, Software Engineering, or related field.
Responsibilities: Design, containerize, and deploy scalable cloud microservices, automate CI/CD pipelines,
and build responsive web interfaces.
"""

# Ground-truth labeled benchmark dataset (10 diverse candidate profiles)
# Note: Ground-truth relevance is established by human domain experts
# Label 1 = Suitable / Relevant (meets core technical domain & prerequisites)
# Label 0 = Not Suitable / Irrelevant (unrelated domain or missing primary qualifications)
BENCHMARK_DATASET = [
    {
        "id": "CAND-01",
        "name": "Senior DevOps Engineer",
        "ground_truth": 1,
        "notes": "Full stack & cloud specialist with all required tools",
        "resume": """
        Name: Rajesh Sharma
        Email: rajesh.devops@email.com
        Phone: +91-9876543210
        Education: Bachelor of Technology in Computer Science, NIT Trichy
        Experience: Senior DevOps Engineer at CloudTech (2021 - Present). Automated CI/CD pipelines using Docker and Kubernetes.
        Skills: Python, React, AWS, Docker, Kubernetes, SQL, CI/CD, Git, Terraform, Linux
        """
    },
    {
        "id": "CAND-02",
        "name": "Full Stack Cloud Developer",
        "ground_truth": 1,
        "notes": "Strong Python and React skills with AWS experience",
        "resume": """
        Name: Anita Desai
        Email: anita.desai@gmail.com
        Phone: +1-555-0144
        Education: Master of Science in Software Engineering, Carnegie Mellon
        Experience: Full Stack Developer at WebWorks (2022 - Present). Built RESTful APIs in Python and UIs in React.
        Skills: Python, React, AWS, Docker, SQL, Git, REST API, JavaScript
        """
    },
    {
        "id": "CAND-03",
        "name": "Kubernetes Infrastructure Specialist",
        "ground_truth": 1,
        "notes": "Deep containerization and deployment experience",
        "resume": """
        Name: Marcus Vance
        Email: marcus.v@cloudnet.org
        Phone: +44-20-7946-0912
        Education: B.S. in Computer Science, University of Manchester
        Experience: Cloud Systems Engineer (2020 - Present). Managed AWS EKS Kubernetes clusters and Docker containers.
        Skills: Kubernetes, Docker, AWS, Python, CI/CD, Linux, Git, Microservices
        """
    },
    {
        "id": "CAND-04",
        "name": "Backend Python Developer",
        "ground_truth": 1,
        "notes": "Solid Python, SQL, and Docker backend engineer",
        "resume": """
        Name: Vikram Patel
        Email: vpatel@devhub.io
        Phone: +91-9811223344
        Education: Bachelor of Engineering in Information Technology
        Experience: Backend Developer at SaaS Corp (2021 - 2024). Developed backend microservices and databases.
        Skills: Python, SQL, Docker, PostgreSQL, REST API, Git, Linux, FastAPI
        """
    },
    {
        "id": "CAND-05",
        "name": "Cloud Native Software Engineer",
        "ground_truth": 1,
        "notes": "Meets core stack with AWS, Python, React, and SQL",
        "resume": """
        Name: Sarah Jenkins
        Email: s.jenkins@techstart.io
        Phone: +1-555-0899
        Education: B.Tech in Computer Engineering
        Experience: Software Engineer at DataStream (2022 - Present). Full-stack web application development.
        Skills: Python, React, AWS, SQL, Git, HTML, CSS, JavaScript, Docker
        """
    },
    {
        "id": "CAND-06",
        "name": "Retail Store Operations Manager",
        "ground_truth": 0,
        "notes": "Non-technical retail management background",
        "resume": """
        Name: David Miller
        Email: dmiller.retail@storeops.com
        Phone: +1-555-4321
        Education: Bachelor of Business Administration in Retail Management
        Experience: Store General Manager for 6 years. Handled inventory, customer service, and staff scheduling.
        Skills: Customer Service, Inventory Management, Staff Training, POS Systems, Leadership, Sales
        """
    },
    {
        "id": "CAND-07",
        "name": "Financial Accountant",
        "ground_truth": 0,
        "notes": "Accounting professional with spreadsheet tools only",
        "resume": """
        Name: Preeti Singhania
        Email: preeti.accounts@finserve.in
        Phone: +91-9123456780
        Education: Master of Commerce, Delhi University
        Experience: Senior Accountant at Global Tax Partners. Prepared tax returns, audits, and balance sheets.
        Skills: Accounting, Tax Auditing, Tally, Excel, Financial Analysis, Bookkeeping
        """
    },
    {
        "id": "CAND-08",
        "name": "Civil Construction Project Lead",
        "ground_truth": 0,
        "notes": "Civil engineering background unrelated to software",
        "resume": """
        Name: Thomas Wright
        Email: twright@buildsite.co.uk
        Phone: +44-161-496-0123
        Education: Bachelor of Civil Engineering
        Experience: Construction Site Manager for 7 years. Supervised high-rise commercial building projects.
        Skills: AutoCAD, Structural Analysis, Site Inspection, Safety Compliance, Vendor Negotiation
        """
    },
    {
        "id": "CAND-09",
        "name": "Graphic & Print Designer",
        "ground_truth": 0,
        "notes": "Creative print design with no software engineering experience",
        "resume": """
        Name: Chloe Moreau
        Email: chloe.design@creativestudio.fr
        Phone: +33-1-42-68-55-00
        Education: Diploma in Fine Arts & Graphic Design
        Experience: Senior Graphic Designer at BrandWorks. Designed logos, brochures, and magazine layouts.
        Skills: Photoshop, Illustrator, InDesign, Typography, Branding, Print Production
        """
    },
    {
        "id": "CAND-10",
        "name": "Unskilled / Incomplete Candidate",
        "ground_truth": 0,
        "notes": "Sparse profile with no demonstrable engineering skills",
        "resume": """
        Name: Alex Green
        Education: High School Diploma
        Experience: General assistant (2023)
        Skills: Typing, Filing, Communication
        """
    }
]

def run_classification_evaluation(decision_threshold: float = 60.0) -> Dict[str, Any]:
    """
    Executes binary classification evaluation on the labeled benchmark dataset.
    Decision Rule: If candidate's overall screening score >= decision_threshold -> Predicted 1 (Suitable)
                   Else -> Predicted 0 (Not Suitable)
    
    Calculates Confusion Matrix, Accuracy, Precision, Recall, and F1-score using scikit-learn.
    """
    print("\n" + "=" * 70)
    print("PART 2: BENCHMARK CLASSIFICATION EVALUATION & CONFUSION MATRIX")
    print("=" * 70)
    print(f"Target Decision Threshold: Score >= {decision_threshold:.1f} --> Suitable (1)")
    print(f"Ground-Truth Source: Labeled by human reviewers based on role prerequisites.")
    print(f"Sample Size (N): {len(BENCHMARK_DATASET)} candidates (5 Suitable, 5 Not Suitable)")
    print("-" * 70)

    jd_skills = extract_skills(BENCHMARK_JOB_DESCRIPTION)
    
    y_true: List[int] = []
    y_pred: List[int] = []
    records: List[Dict[str, Any]] = []

    print(f"{'ID':<8} {'Candidate Name':<28} {'Score':<8} {'Predicted':<12} {'Actual':<10} {'Outcome':<10}")
    print("-" * 78)

    for item in BENCHMARK_DATASET:
        text = item["resume"]
        gt = item["ground_truth"]
        
        entities = extract_entities(text)
        r_skills = extract_skills(text)
        
        skill_match = calculate_skill_match(jd_skills, r_skills)
        ats_score = calculate_ats_score(text, entities, skill_match)
        semantic_sim = calculate_similarity(BENCHMARK_JOB_DESCRIPTION, text)
        overall_score = calculate_overall_score(semantic_sim, skill_match, ats_score)
        
        pred = 1 if overall_score >= decision_threshold else 0
        
        y_true.append(gt)
        y_pred.append(pred)

        # Classification outcome
        if gt == 1 and pred == 1:
            outcome = "TP"
        elif gt == 0 and pred == 0:
            outcome = "TN"
        elif gt == 0 and pred == 1:
            outcome = "FP"
        else:
            outcome = "FN"

        pred_label = "Suitable" if pred == 1 else "Not Suitable"
        actual_label = "Suitable" if gt == 1 else "Not Suitable"

        print(f"{item['id']:<8} {item['name']:<28} {overall_score:<8.2f} {pred_label:<12} {actual_label:<10} {outcome:<10}")

        records.append({
            "id": item["id"],
            "name": item["name"],
            "overall_score": overall_score,
            "semantic_sim": semantic_sim,
            "skill_match": skill_match,
            "ats_score": ats_score,
            "pred": pred,
            "ground_truth": gt,
            "outcome": outcome
        })

    print("-" * 78)

    # Compute Confusion Matrix using scikit-learn
    # labels=[1, 0] ensures matrix format is:
    # [[TP, FN],
    #  [FP, TN]]
    cm = confusion_matrix(y_true, y_pred, labels=[1, 0])
    tp = int(cm[0][0])
    fn = int(cm[0][1])
    fp = int(cm[1][0])
    tn = int(cm[1][1])

    acc = float(accuracy_score(y_true, y_pred))
    prec = float(precision_score(y_true, y_pred, zero_division=0))
    rec = float(recall_score(y_true, y_pred, zero_division=0))
    f1 = float(f1_score(y_true, y_pred, zero_division=0))

    print("\n" + "=" * 70)
    print("EVALUATION METRICS & CONFUSION MATRIX SUMMARY")
    print("=" * 70)
    print(f"Decision Threshold:          Overall Score >= {decision_threshold:.1f}")
    print(f"Total Evaluated Resumes:     {len(y_true)}")
    print(f"True Positives  (TP):        {tp}  (Correctly Shortlisted/Suitable)")
    print(f"True Negatives  (TN):        {tn}  (Correctly Screened Out/Not Suitable)")
    print(f"False Positives (FP):        {fp}  (Incorrectly Screened In - Type I Error)")
    print(f"False Negatives (FN):        {fn}  (Incorrectly Screened Out - Type II Error)")
    print("-" * 70)
    print(f"Accuracy:                    {acc * 100:.2f}%  ((TP + TN) / Total)")
    print(f"Precision:                   {prec * 100:.2f}%  (TP / (TP + FP))")
    print(f"Recall (Sensitivity):        {rec * 100:.2f}%  (TP / (TP + FN))")
    print(f"F1-Score:                    {f1 * 100:.2f}%  (2 * (Prec * Rec) / (Prec + Rec))")
    print("-" * 70)
    print("\nConfusion Matrix Table:")
    print("                     PREDICTED: Suitable   PREDICTED: Not Suitable")
    print(f"  ACTUAL: Suitable          TP = {tp:<18} FN = {fn}")
    print(f"  ACTUAL: Not Suitable      FP = {fp:<18} TN = {tn}")
    print("=" * 70)

    return {
        "decision_threshold": decision_threshold,
        "sample_size": len(y_true),
        "confusion_matrix": {
            "tp": tp,
            "tn": tn,
            "fp": fp,
            "fn": fn,
            "matrix": cm.tolist()
        },
        "accuracy": acc,
        "precision": prec,
        "recall": rec,
        "f1_score": f1,
        "records": records
    }

def run_all():
    """Runs the full evaluation suite."""
    p1 = run_scoring_engine_verification()
    p2 = run_classification_evaluation(decision_threshold=60.0)
    return {"scoring_engine": p1, "classification": p2}

if __name__ == "__main__":
    run_all()
