import logging
import re
import os
from typing import Dict, List, Set, Any, Tuple
import spacy
from sentence_transformers import SentenceTransformer, util
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity as sklearn_cosine

logger = logging.getLogger("resume_screening.nlp")

# Load SpaCy model safely
nlp = None
try:
    nlp = spacy.load("en_core_web_sm")
    logger.info("Loaded SpaCy model 'en_core_web_sm'.")
except Exception as exc:
    nlp = None
    logger.warning("SpaCy model 'en_core_web_sm' unavailable (%s); using heuristic NER fallback.", exc)

# Load Sentence Transformer model safely
model = None
EMBEDDING_MODEL_NAME = os.environ.get("EMBEDDING_MODEL_NAME", "all-MiniLM-L6-v2")
if os.environ.get("DISABLE_TRANSFORMER_MODEL", "").lower() not in {"1", "true", "yes"}:
    try:
        model = SentenceTransformer(EMBEDDING_MODEL_NAME)
        logger.info("Loaded SentenceTransformer model '%s'.", EMBEDDING_MODEL_NAME)
    except Exception as exc:
        model = None
        logger.warning(
            "SentenceTransformer '%s' failed to load (%s); falling back to TF-IDF similarity.",
            EMBEDDING_MODEL_NAME,
            exc,
        )
else:
    logger.info("SentenceTransformer loading disabled via DISABLE_TRANSFORMER_MODEL; using TF-IDF fallback.")


def get_model_status() -> Dict[str, bool]:
    """Returns availability status of NLP and semantic embedding models."""
    return {
        "spacy_loaded": nlp is not None,
        "embedding_model_loaded": model is not None,
    }

# ============================================================================
# CANONICAL TECHNICAL SKILLS & ALIASES DICTIONARY
# ============================================================================

# Skill aliases mapping variant forms to the canonical skill identifier
SKILL_ALIASES: Dict[str, str] = {
    # Languages
    "python3": "python",
    "py": "python",
    "golang": "go",
    "javascript": "javascript",
    "js": "javascript",
    "typescript": "typescript",
    "ts": "typescript",
    # Frontend
    "react.js": "react",
    "reactjs": "react",
    "react native": "react native",
    "vue.js": "vue",
    "vuejs": "vue",
    "angular.js": "angular",
    "angularjs": "angular",
    "next.js": "next.js",
    "nextjs": "next.js",
    "nuxt.js": "nuxt.js",
    "nuxtjs": "nuxt.js",
    "tailwind": "tailwind css",
    "tailwindcss": "tailwind css",
    # Backend
    "node.js": "node.js",
    "nodejs": "node.js",
    "node": "node.js",
    "express.js": "express",
    "expressjs": "express",
    "fastapi": "fastapi",
    "flask": "flask",
    "django": "django",
    "spring boot": "spring boot",
    "springboot": "spring boot",
    ".net": ".net",
    "asp.net": "asp.net",
    "rest api": "rest api",
    "restful api": "rest api",
    "restful": "rest api",
    "rest apis": "rest api",
    "rest": "rest api",
    "graphql": "graphql",
    "microservices": "microservices",
    # Databases
    "sql": "sql",
    "mysql": "mysql",
    "postgresql": "postgresql",
    "postgres": "postgresql",
    "mongodb": "mongodb",
    "mongo": "mongodb",
    "sqlite": "sqlite",
    "redis": "redis",
    "elasticsearch": "elasticsearch",
    "cassandra": "cassandra",
    "dynamodb": "dynamodb",
    # Cloud & DevOps
    "aws": "aws",
    "amazon web services": "aws",
    "azure": "azure",
    "microsoft azure": "azure",
    "gcp": "gcp",
    "google cloud": "gcp",
    "google cloud platform": "gcp",
    "docker": "docker",
    "kubernetes": "kubernetes",
    "k8s": "kubernetes",
    "terraform": "terraform",
    "ansible": "ansible",
    "jenkins": "jenkins",
    "ci/cd": "ci/cd",
    "cicd": "ci/cd",
    "continuous integration": "ci/cd",
    "github actions": "github actions",
    "linux": "linux",
    "git": "git",
    "github": "github",
    "gitlab": "gitlab",
    # AI / ML / Data Science
    "machine learning": "machine learning",
    "ml": "machine learning",
    "deep learning": "deep learning",
    "dl": "deep learning",
    "nlp": "nlp",
    "natural language processing": "nlp",
    "computer vision": "computer vision",
    "cv": "computer vision",
    "tensorflow": "tensorflow",
    "tf": "tensorflow",
    "pytorch": "pytorch",
    "keras": "keras",
    "scikit-learn": "scikit-learn",
    "scikitlearn": "scikit-learn",
    "sklearn": "scikit-learn",
    "pandas": "pandas",
    "numpy": "numpy",
    "scipy": "scipy",
    "opencv": "opencv",
    "spacy": "spacy",
    "nltk": "nltk",
    "huggingface": "huggingface",
    "hugging face": "huggingface",
    "transformers": "transformers",
    "llm": "llms",
    "llms": "llms",
    "generative ai": "generative ai",
    "genai": "generative ai",
    "langchain": "langchain",
    # Analytics & BI
    "power bi": "power bi",
    "powerbi": "power bi",
    "tableau": "tableau",
    "excel": "excel",
    "ms excel": "excel",
    "microsoft excel": "excel",
    "data visualization": "data visualization",
    "statistics": "statistics",
    "spark": "spark",
    "apache spark": "spark",
    "hadoop": "hadoop",
    "kafka": "kafka",
    "snowflake": "snowflake",
    "bigquery": "bigquery"
}

# Master list of recognized canonical technical skills
TECHNICAL_SKILLS: List[str] = sorted(list(set([
    "python", "java", "c", "c++", "c#", "javascript", "typescript", "html", "css", "react", "node.js",
    "angular", "vue", "sql", "mysql", "postgresql", "mongodb", "machine learning", "deep learning", "nlp",
    "tensorflow", "pytorch", "keras", "pandas", "numpy", "scikit-learn", "power bi",
    "tableau", "aws", "azure", "gcp", "docker", "kubernetes", "git", "github", "gitlab", "excel",
    "data visualization", "statistics", "computer vision", "rest api", "graphql", "fastapi", "flask", "django",
    "spring boot", "go", "rust", "ruby", "php", "swift", "kotlin", "r", "scala", "dart",
    "next.js", "tailwind css", "bootstrap", "express", "redis", "elasticsearch", "sqlite",
    "terraform", "ansible", "jenkins", "ci/cd", "linux", "spark", "hadoop", "kafka",
    "snowflake", "bigquery", "llms", "generative ai", "langchain", "opencv"
])))

# Certifications keywords dictionary
CERTIFICATION_PATTERNS = [
    r'aws certified [^\n,]+',
    r'azure certified [^\n,]+',
    r'google cloud certified [^\n,]+',
    r'certified kubernetes [^\n,]+',
    r'cka|ckad|ckas',
    r'pmp|project management professional',
    r'certified scrum master|csm',
    r'cisco certified [^\n,]+|ccna|ccnp',
    r'comptia (?:security\+|network\+|a\+)',
    r'tensorflow developer certificate',
    r'hashicorp certified [^\n,]+'
]

# Display formatting for skills in UI
SKILL_DISPLAY_CASING = {
    "sql": "SQL",
    "mysql": "MySQL",
    "postgresql": "PostgreSQL",
    "html": "HTML",
    "css": "CSS",
    "aws": "AWS",
    "gcp": "GCP",
    "nlp": "NLP",
    "rest api": "REST API",
    "api": "API",
    "ci/cd": "CI/CD",
    "llms": "LLMs",
    "power bi": "Power BI",
    "scikit-learn": "Scikit-Learn",
    "c++": "C++",
    "c#": "C#",
    "node.js": "Node.js",
    "next.js": "Next.js",
    "vue": "Vue.js",
    "tailwind css": "Tailwind CSS",
    "mongodb": "MongoDB",
    "sqlite": "SQLite",
    "opencv": "OpenCV",
    "php": "PHP"
}

def format_skill_name(skill: str) -> str:
    """Returns properly capitalized skill name for UI display."""
    s = skill.lower().strip()
    if s in SKILL_DISPLAY_CASING:
        return SKILL_DISPLAY_CASING[s]
    return s.title()

def preprocess_text(text: str) -> str:
    """Preprocesses raw text for vector embedding and token matching."""
    if not text:
        return ""
    text = text.lower()
    # Retain characters necessary for technical terms like c++, c#, .net, ci/cd
    text = re.sub(r'[^\w\s\.\+\-#/@]', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text

# ============================================================================
# ENTITY & SECTION EXTRACTION
# ============================================================================

def extract_candidate_name(text: str, fallback_filename: str = "") -> str:
    """
    Intelligently extracts the candidate's name using SpaCy PERSON NER
    and structural header heuristics. Falls back to filename if unidentifiable.
    """
    if not text:
        return _format_filename_fallback(fallback_filename)
    
    first_lines = [line.strip() for line in text.split('\n') if line.strip()][:10]
    
    # 1. Look for explicit "Name: John Doe" pattern
    for line in first_lines:
        match = re.search(r'^(?:name|candidate name|full name)\s*[:\-]\s*([A-Za-z\s\.\'-]{2,40})', line, re.IGNORECASE)
        if match:
            cand = match.group(1).strip()
            if 1 < len(cand.split()) <= 4:
                return cand.title()
    
    # 2. Try SpaCy NER on the header block
    if nlp is not None:
        header_text = "\n".join(first_lines[:5])
        doc = nlp(header_text)
        for ent in doc.ents:
            if ent.label_ == "PERSON":
                cleaned = ent.text.strip()
                words = cleaned.split()
                # Validate realistic person name (2 to 3 words, all alphabetic)
                if 2 <= len(words) <= 3 and all(w.isalpha() for w in words):
                    lower_w = [w.lower() for w in words]
                    blacklist = {"resume", "curriculum", "vitae", "summary", "profile", "contact", "education", "experience", "phone", "email"}
                    if not any(b in lower_w for b in blacklist):
                        return cleaned.title()
    
    # 3. Fallback heuristic: check the first 3 lines for a standalone 2-3 word capitalized name
    for line in first_lines[:3]:
        # Strip common punctuation
        clean_line = re.sub(r'[^A-Za-z\s]', '', line).strip()
        words = clean_line.split()
        if 2 <= len(words) <= 3:
            lower_words = [w.lower() for w in words]
            blacklist = {"resume", "curriculum", "vitae", "profile", "contact", "developer", "engineer", "scientist", "analyst", "student", "page"}
            if not any(b in lower_words for b in blacklist):
                return clean_line.title()
                
    return _format_filename_fallback(fallback_filename)

def _format_filename_fallback(filename: str) -> str:
    if not filename:
        return "Unknown Candidate"
    base = os.path.splitext(os.path.basename(filename))[0]
    base = re.sub(r'[-_]+', ' ', base)
    # Remove common tags like 'resume', 'cv'
    base = re.sub(r'\b(resume|cv|profile)\b', '', base, flags=re.IGNORECASE).strip()
    return base.title() if base else "Candidate"

def extract_entities(text: str) -> Dict[str, Any]:
    """
    Extracts structural elements: email, phone, education, experience,
    certifications, and projects.
    """
    entities: Dict[str, Any] = {
        "email": None,
        "phone": None,
        "education": [],
        "experience": [],
        "certifications": [],
        "projects": []
    }
    
    if not text:
        return entities

    # Email extraction
    email_match = re.search(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b', text)
    if email_match:
        entities["email"] = email_match.group(0).lower()

    # Phone extraction (handles labeled and standalone international formats)
    phone_match = re.search(r'(?:(?:phone|mobile|cell|tel|contact)\s*[:\-]?\s*)?(\+?\d{1,3}[-.\s]?\(?\d{2,4}\)?[-.\s]?\d{3,4}[-.\s]?\d{3,4}|\+?\d[\d\s\-\.]{7,14}\d)', text, re.IGNORECASE)
    if phone_match:
        matched_str = phone_match.group(1) if phone_match.group(1) else phone_match.group(0)
        digits_only = re.sub(r'\D', '', matched_str)
        if 8 <= len(digits_only) <= 15:
            entities["phone"] = matched_str.strip()

    lines = [line.strip() for line in text.split('\n') if line.strip()]
    
    # Education keywords & degree patterns
    edu_keywords = [
        'bachelor', 'master', 'phd', 'doctorate', 'b.sc', 'm.sc', 'b.tech', 'm.tech', 
        'b.e.', 'm.e.', 'bca', 'mca', 'degree', 'university', 'college', 'institute of technology'
    ]
    for line in lines:
        l = line.lower()
        if any(k in l for k in edu_keywords) and len(line.split()) < 20:
            if line not in entities["education"]:
                entities["education"].append(line)
                
    # Experience keywords
    exp_keywords = [
        'experience', 'internship', 'intern', 'worked as', 'developer at', 'engineer at', 
        'software engineer', 'data scientist', 'systems engineer', 'consultant at', 'full stack developer'
    ]
    for line in lines:
        l = line.lower()
        if any(k in l for k in exp_keywords) and len(line.split()) < 20:
            if line not in entities["experience"]:
                entities["experience"].append(line)

    # Certifications extraction
    for pattern in CERTIFICATION_PATTERNS:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for m in matches:
            cert_clean = m.strip().title()
            if cert_clean not in entities["certifications"]:
                entities["certifications"].append(cert_clean)

    # Projects extraction
    proj_keywords = ['project:', 'project -', 'key project', 'academic project', 'capstone project']
    for line in lines:
        l = line.lower()
        if any(k in l for k in proj_keywords) and len(line.split()) < 25:
            if line not in entities["projects"]:
                entities["projects"].append(line)

    return entities

# ============================================================================
# SKILL EXTRACTION & MATCHING
# ============================================================================

def extract_skills(text: str) -> List[str]:
    """
    Extracts canonical skills from text using multi-word scanning,
    token boundary checking, and alias normalization.
    """
    if not text:
        return []
    
    text_lower = text.lower()
    found_skills: Set[str] = set()
    
    # 1. Check aliases first (handles multiword phrases like 'machine learning', 'rest api', 'power bi')
    # Sort aliases by length descending so longer phrases match first
    sorted_aliases = sorted(SKILL_ALIASES.keys(), key=lambda x: len(x), reverse=True)
    for alias in sorted_aliases:
        # Regex boundary check
        escaped = re.escape(alias)
        # For skills with punctuation like c++, c#, .net
        pattern = r'(?<!\w)' + escaped + r'(?!\w)'
        if re.search(pattern, text_lower):
            canonical = SKILL_ALIASES[alias]
            found_skills.add(canonical)
            
    # 2. Check canonical TECHNICAL_SKILLS directly
    sorted_skills = sorted(TECHNICAL_SKILLS, key=lambda x: len(x), reverse=True)
    for skill in sorted_skills:
        escaped = re.escape(skill)
        pattern = r'(?<!\w)' + escaped + r'(?!\w)'
        if re.search(pattern, text_lower):
            found_skills.add(skill)

    # Special handling for single-character skills like 'c' or 'r' to prevent false positives
    # 'c' is only matched if explicitly listed near programming or as 'c language' or 'c/c++'
    if 'c' in found_skills:
        c_explicit = re.search(r'\b(c\s+programming|c\s+language|c/c\+\+|languages:\s*c\b)\b', text_lower)
        if not c_explicit and not re.search(r'\b(skills:.*\bc\b)', text_lower):
            found_skills.discard('c')
            
    if 'r' in found_skills:
        r_explicit = re.search(r'\b(r\s+programming|r\s+language|r\s+studio|r,\s*python|python,\s*r)\b', text_lower)
        if not r_explicit:
            found_skills.discard('r')

    return sorted(list(found_skills))

def calculate_skill_match(jd_skills: List[str], resume_skills: List[str]) -> float:
    """
    Calculates the percentage of required JD skills present in the resume.
    Formula: (Matched Skills Count / Total JD Skills Count) * 100
    """
    if not jd_skills:
        return 0.0
    
    jd_set = set(s.lower() for s in jd_skills)
    resume_set = set(s.lower() for s in resume_skills)
    
    matched = jd_set.intersection(resume_set)
    percentage = (len(matched) / len(jd_set)) * 100.0
    return round(float(percentage), 2)

# ============================================================================
# SEMANTIC SIMILARITY & ATS SCORING
# ============================================================================

def calculate_similarity(jd_text: str, resume_text: str) -> float:
    """
    Calculates semantic cosine similarity between JD and Resume.
    Uses SentenceTransformer ('all-MiniLM-L6-v2') if available;
    falls back cleanly to TF-IDF cosine similarity.
    Result is guaranteed to be in [0.0, 100.0].
    """
    if not jd_text or not resume_text:
        return 0.0
        
    jd_prep = preprocess_text(jd_text)
    resume_prep = preprocess_text(resume_text)
    if not jd_prep or not resume_prep:
        return 0.0

    # 1. Primary: SentenceTransformer
    if model is not None:
        try:
            jd_embedding = model.encode(jd_prep, convert_to_tensor=True)
            resume_embedding = model.encode(resume_prep, convert_to_tensor=True)
            cosine_score = util.cos_sim(jd_embedding, resume_embedding)
            score_float = float(cosine_score[0][0]) * 100.0
            # Clamp between 0.0 and 100.0
            return round(max(0.0, min(100.0, score_float)), 2)
        except Exception:
            pass

    # 2. Fallback: TF-IDF Cosine Similarity
    try:
        vectorizer = TfidfVectorizer(stop_words='english')
        tfidf_matrix = vectorizer.fit_transform([jd_prep, resume_prep])
        similarity = sklearn_cosine(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
        score_float = float(similarity) * 100.0
        return round(max(0.0, min(100.0, score_float)), 2)
    except Exception:
        return 0.0

def calculate_ats_score(resume_text: str, entities: Dict[str, Any], skill_match: float) -> float:
    """
    Calculates ATS score combining structural completeness (up to 50 pts)
    and skill match proportion (up to 50 pts).
    Max score is 100.0.
    """
    structure_score = 0
    if entities.get("email"):
        structure_score += 10
    if entities.get("phone"):
        structure_score += 10
    if len(entities.get("education", [])) > 0:
        structure_score += 15
    if len(entities.get("experience", [])) > 0:
        structure_score += 15
        
    total_ats = structure_score + (skill_match * 0.5)
    return round(min(100.0, max(0.0, total_ats)), 2)
