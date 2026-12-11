
import re
import html


# ==========================================
# 1. SKILL DATABASE
# ==========================================

SKILLS = [
    "Python", "Java", "C", "C++", "C#", "JavaScript",
    "TypeScript", "HTML", "CSS", "React", "Angular",
    "Node.js", "Flask", "Django", "SQL", "MySQL",
    "PostgreSQL", "MongoDB", "Oracle", "Power BI",
    "Tableau", "Excel", "Pandas", "NumPy",
    "scikit-learn", "TensorFlow", "PyTorch", "Keras",
    "Machine Learning", "Deep Learning", "Artificial Intelligence",
    "NLP", "Computer Vision", "Data Science", "Statistics",
    "AWS", "Azure", "GCP", "Docker", "Kubernetes",
    "Git", "GitHub", "Linux", "Spark", "Hadoop",
    "ETL", "REST API", "Spring", "Spring Boot"
]


# Match longer skill names before shorter ones.
SKILL_PATTERN = re.compile(
    r"(?<![a-z0-9])(?:"
    + "|".join(
        re.escape(skill)
        for skill in sorted(SKILLS, key=len, reverse=True)
    )
    + r")(?![a-z0-9])",
    re.IGNORECASE
)


# ==========================================
# 2. TEXT CLEANING
# ==========================================

def clean_text(text):

    if not text:
        return ""

    text = html.unescape(str(text))

    # Remove HTML tags
    text = re.sub(r"<[^>]+>", " ", text)

    # Normalize whitespace
    text = re.sub(r"\s+", " ", text)

    return text.strip().lower()


# ==========================================
# 3. SKILL EXTRACTION
# ==========================================

def extract_skills(text):

    if not text:
        return []

    text = str(text)

    matches = SKILL_PATTERN.findall(text)

    detected = {
        match.lower()
        for match in matches
    }

    # Return original skill names in dictionary order
    return [
        skill for skill in SKILLS
        if skill.lower() in detected
    ]


# ==========================================
# 4. EXPERIENCE EXTRACTION
# ==========================================

def extract_years_experience(text):

    if not text:
        return 0.0

    text = str(text).lower()

    patterns = [
        r"(\d+(?:\.\d+)?)\s*\+?\s*years?\s+of\s+experience",
        r"(\d+(?:\.\d+)?)\s*\+?\s*years?\s+experience",
        r"experience\s*[:\-]\s*(\d+(?:\.\d+)?)\s*\+?\s*years?"
    ]

    values = []

    for pattern in patterns:

        matches = re.findall(pattern, text)

        for value in matches:

            try:
                years = float(value)

                if 0 <= years <= 50:
                    values.append(years)

            except ValueError:
                continue

    return max(values) if values else 0.0


# ==========================================
# 5. QUALIFICATION MATCHING
# ==========================================

def qualification_score(resume_text, required_qualification):

    if not required_qualification:
        return 100.0

    resume_text = clean_text(resume_text)
    required = clean_text(required_qualification)

    qualification_levels = {
        "high school": 1,
        "diploma": 2,
        "bachelor": 3,
        "b.tech": 3,
        "btech": 3,
        "b.e": 3,
        "be": 3,
        "bca": 3,
        "b.sc": 3,
        "bsc": 3,
        "master": 4,
        "mca": 4,
        "m.tech": 4,
        "mtech": 4,
        "mba": 4,
        "m.sc": 4,
        "msc": 4,
        "phd": 5,
        "doctorate": 5
    }

    required_level = 0

    for keyword, level in qualification_levels.items():

        if keyword in required:
            required_level = max(required_level, level)

    if required_level == 0:
        return 100.0 if required in resume_text else 0.0

    candidate_level = 0

    for keyword, level in qualification_levels.items():

        if keyword in resume_text:
            candidate_level = max(candidate_level, level)

    if candidate_level == 0:
        return 0.0

    if candidate_level >= required_level:
        return 100.0

    return round(
        (candidate_level / required_level) * 100,
        2
    )


# ==========================================
# 6. RESUME SECTION DETECTION
# ==========================================

RESUME_SECTIONS = {

    "Professional Summary": [
        "professional summary",
        "career summary",
        "profile summary",
        "summary",
        "career objective",
        "objective",
        "about me"
    ],

    "Skills": [
        "technical skills",
        "key skills",
        "skills",
        "core competencies",
        "technologies"
    ],

    "Work Experience": [
        "work experience",
        "professional experience",
        "employment history",
        "work history",
        "experience"
    ],

    "Education": [
        "education",
        "academic qualification",
        "academic background",
        "educational background"
    ],

    "Projects": [
        "projects",
        "academic projects",
        "personal projects",
        "project experience"
    ],

    "Certifications": [
        "certifications",
        "certificates",
        "professional certifications",
        "licenses"
    ]
}


def detect_resume_sections(text):

    text_lower = clean_text(text)

    found = []

    for section, keywords in RESUME_SECTIONS.items():

        for keyword in keywords:

            pattern = (
                r"(?<![a-z0-9])"
                + re.escape(keyword)
                + r"(?![a-z0-9])"
            )

            if re.search(pattern, text_lower):

                found.append(section)
                break

    return found


# ==========================================
# 7. ATS RESUME ANALYSIS
# ==========================================

def analyze_resume_ats(text):

    if not text or not str(text).strip():

        return {
            "ats_score": 0,
            "sections_found": [],
            "missing_sections": list(RESUME_SECTIONS.keys()),
            "detected_skills": [],
            "suggestions": [
                "Upload a readable PDF, DOCX or TXT resume."
            ],
            "word_count": 0,
            "email_found": False,
            "phone_found": False
        }

    text = str(text)

    # Detect resume sections
    sections_found = detect_resume_sections(text)

    missing_sections = [
        section
        for section in RESUME_SECTIONS
        if section not in sections_found
    ]

    # Extract skills
    detected_skills = extract_skills(text)

    # Contact information
    email_found = bool(
        re.search(
            r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
            text
        )
    )

    phone_found = bool(
        re.search(
            r"(?<!\w)(?:\+?\d[\d\s().-]{7,}\d)(?!\w)",
            text
        )
    )

    # Word count
    word_count = len(text.split())

    # --------------------------------------
    # ATS QUALITY SCORE
    # --------------------------------------

    score = 0

    # Contact information: 15 points
    if email_found:
        score += 8

    if phone_found:
        score += 7

    # Professional summary: 10 points
    if "Professional Summary" in sections_found:
        score += 10

    # Skills: 20 points
    if "Skills" in sections_found:
        score += 10

    if len(detected_skills) >= 5:
        score += 10
    elif len(detected_skills) > 0:
        score += 5

    # Work experience: 20 points
    if "Work Experience" in sections_found:
        score += 20

    # Education: 15 points
    if "Education" in sections_found:
        score += 15

    # Projects: 10 points
    if "Projects" in sections_found:
        score += 10

    # Certifications: 5 points
    if "Certifications" in sections_found:
        score += 5

    # Resume content length: 5 points
    if 200 <= word_count <= 1000:
        score += 5
    elif word_count > 1000:
        score += 3

    score = min(score, 100)

    # --------------------------------------
    # IMPROVEMENT SUGGESTIONS
    # --------------------------------------

    suggestions = []

    if not email_found:
        suggestions.append(
            "Add a professional email address."
        )

    if not phone_found:
        suggestions.append(
            "Add a valid contact number."
        )

    for section in missing_sections:

        suggestions.append(
            f"Consider adding a {section} section."
        )

    if len(detected_skills) < 5:
        suggestions.append(
            "Include more relevant technical skills "
            "that accurately represent your experience."
        )

    if word_count < 200:
        suggestions.append(
            "Your resume appears short. Add relevant "
            "projects, responsibilities and achievements."
        )

    if word_count > 1000:
        suggestions.append(
            "Consider making your resume more concise "
            "and focusing on relevant information."
        )

    if not suggestions:
        suggestions.append(
            "Your resume has good content coverage. "
            "Keep your skills and experience updated."
        )

    return {

        "ats_score": round(score, 2),

        "sections_found": sections_found,

        "missing_sections": missing_sections,

        "detected_skills": detected_skills,

        "suggestions": suggestions,

        "word_count": word_count,

        "email_found": email_found,

        "phone_found": phone_found
    }
