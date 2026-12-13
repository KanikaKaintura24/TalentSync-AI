
import io
import json
import sqlite3
import os
import re
import shutil
import subprocess
import tempfile
from datetime import datetime

import pandas as pd
import streamlit as st

from pypdf import PdfReader
from docx import Document

from database import init_db, get_connection
from auth import register_user, login_user
from match import MatchingEngine
from utils import (
    analyze_resume_ats,
    extract_skills,
    extract_years_experience
)


st.set_page_config(
    page_title="TalentSync AI | Recruitment Platform",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

init_db()

st.markdown("""
<style>

/* ---------- GLOBAL ---------- */

:root {
    --navy: #102A43;
    --navy-dark: #0B1F33;
    --blue: #2563EB;
    --blue-hover: #1D4ED8;
    --blue-soft: #EAF1FF;
    --background: #F3F6FA;
    --surface: #FFFFFF;
    --text: #172B4D;
    --muted: #64748B;
    --border: #DCE4EE;
    --success: #16845B;
}

html, body, [class*="css"] {
    font-family: "Segoe UI", Arial, sans-serif;
    color: var(--text);
}

.stApp {
    background: var(--background);
}

.block-container {
    padding-top: 2.2rem;
    padding-bottom: 3rem;
    max-width: 1450px;
}

/* ---------- HEADER ---------- */

header[data-testid="stHeader"] {
    background: rgba(243, 246, 250, 0.94);
}

.main-title {
    color: var(--navy);
    font-size: 2rem;
    font-weight: 750;
    letter-spacing: -0.7px;
    line-height: 1.25;
    margin-bottom: 7px;
}

.subtitle {
    color: var(--muted);
    font-size: 0.96rem;
    line-height: 1.6;
    margin-bottom: 1.7rem;
}

/* ---------- SIDEBAR ---------- */

[data-testid="stSidebar"] {
    background: var(--navy-dark);
    border-right: 1px solid #233D57;
}

[data-testid="stSidebar"] > div:first-child {
    padding-top: 1.5rem;
}

[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h1,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h2,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h3,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] span {
    color: #F1F5F9;
}

[data-testid="stSidebar"] h1 {
    font-size: 1.45rem;
    font-weight: 750;
    letter-spacing: -0.4px;
}

[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {
    color: #A9BDD1 !important;
    font-size: 0.72rem;
    letter-spacing: 0.7px;
}

[data-testid="stSidebar"] hr {
    border-color: #29435D;
    margin: 1.1rem 0;
}

/* Sidebar navigation */

[data-testid="stSidebar"] div[role="radiogroup"] {
    gap: 5px;
}

[data-testid="stSidebar"] div[role="radiogroup"] label {
    background: transparent;
    border-radius: 8px;
    padding: 9px 12px;
    transition: background 0.15s ease;
}

[data-testid="stSidebar"] div[role="radiogroup"] label:hover {
    background: #1B3B59;
}

[data-testid="stSidebar"] div[role="radiogroup"] label p {
    color: #DCE7F2 !important;
    font-size: 0.91rem;
    font-weight: 500;
}

[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) {
    background: #244D79;
    border-left: 3px solid #78A9FF;
}

[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) p {
    color: #FFFFFF !important;
    font-weight: 650;
}

/* ---------- SECTION HEADINGS ---------- */

.section-heading {
    color: var(--navy);
    font-size: 1.25rem;
    font-weight: 700;
    margin-top: 1.5rem;
    margin-bottom: 1rem;
}

h2, h3, h4 {
    color: var(--navy);
    letter-spacing: -0.25px;
}

h3 {
    font-weight: 700;
}

/* ---------- METRIC CARDS ---------- */

[data-testid="stMetric"] {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 17px 19px;
    box-shadow: 0 2px 7px rgba(16, 42, 67, 0.035);
}

[data-testid="stMetricLabel"] {
    color: var(--muted);
    font-size: 0.83rem;
    font-weight: 600;
}

[data-testid="stMetricValue"] {
    color: var(--navy);
    font-size: 1.75rem;
    font-weight: 750;
}

[data-testid="stMetricDelta"] {
    font-size: 0.8rem;
}

/* Custom metric cards */

.metric-card {
    background: var(--surface);
    padding: 21px;
    border-radius: 12px;
    border: 1px solid var(--border);
    box-shadow: 0 2px 7px rgba(16, 42, 67, 0.035);
}

.metric-label {
    color: var(--muted);
    font-size: 0.84rem;
    font-weight: 600;
}

.metric-value {
    color: var(--navy);
    font-size: 1.85rem;
    font-weight: 750;
    margin-top: 7px;
}

/* ---------- CONTENT CARDS ---------- */

div[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    box-shadow: 0 2px 8px rgba(16, 42, 67, 0.035);
}

.job-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 20px;
    margin-bottom: 14px;
}

.job-title {
    color: var(--navy);
    font-size: 1.15rem;
    font-weight: 700;
}

.muted {
    color: var(--muted);
    font-size: 0.85rem;
}

/* ---------- BUTTONS ---------- */

div.stButton > button,
div.stDownloadButton > button,
div.stFormSubmitButton > button {
    border-radius: 8px;
    min-height: 42px;
    font-weight: 600;
    font-size: 0.9rem;
    border: 1px solid var(--border);
    transition: all 0.15s ease;
}

div.stButton > button[kind="primary"],
div.stFormSubmitButton > button[kind="primary"] {
    background: var(--blue);
    color: white;
    border: 1px solid var(--blue);
}

div.stButton > button[kind="primary"]:hover,
div.stFormSubmitButton > button[kind="primary"]:hover {
    background: var(--blue-hover);
    border-color: var(--blue-hover);
    color: white;
    box-shadow: 0 3px 9px rgba(37, 99, 235, 0.18);
}

div.stButton > button:hover,
div.stDownloadButton > button:hover {
    border-color: #8BADEB;
    color: var(--blue);
}

/* Sidebar sign-out button */

[data-testid="stSidebar"] div.stButton > button {
    background: #193B5B;
    color: white;
    border: 1px solid #355675;
}

[data-testid="stSidebar"] div.stButton > button:hover {
    background: #254F75;
    color: white;
    border-color: #6B93B8;
}

/* ---------- INPUTS ---------- */

.stTextInput input,
.stTextArea textarea,
.stNumberInput input {
    background: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    color: var(--text);
}

.stTextInput input:focus,
.stTextArea textarea:focus,
.stNumberInput input:focus {
    border-color: var(--blue);
    box-shadow: 0 0 0 1px var(--blue);
}

.stSelectbox div[data-baseweb="select"],
.stMultiSelect div[data-baseweb="select"] {
    border-radius: 8px;
}

[data-testid="stFileUploader"] {
    background: #FFFFFF;
    border: 1px dashed #A8BBD0;
    border-radius: 10px;
    padding: 10px;
}

[data-testid="stFileUploader"]:hover {
    border-color: var(--blue);
}

/* ---------- TABS ---------- */

button[data-baseweb="tab"] {
    color: var(--muted);
    font-weight: 600;
}

button[data-baseweb="tab"][aria-selected="true"] {
    color: var(--blue);
}

div[data-baseweb="tab-highlight"] {
    background-color: var(--blue);
}

/* ---------- TABLES ---------- */

[data-testid="stDataFrame"] {
    border: 1px solid var(--border);
    border-radius: 10px;
    overflow: hidden;
}

/* ---------- EXPANDERS ---------- */

[data-testid="stExpander"] {
    background: #FFFFFF;
    border: 1px solid var(--border);
    border-radius: 10px;
    margin-bottom: 9px;
}

[data-testid="stExpander"] summary {
    color: var(--navy);
    font-weight: 600;
}

/* ---------- ALERTS ---------- */

[data-testid="stAlert"] {
    border-radius: 9px;
}

/* ---------- PROGRESS ---------- */

[data-testid="stProgressBar"] > div > div {
    background-color: var(--blue);
}

/* ---------- DIVIDERS ---------- */

hr {
    border-color: var(--border);
}

/* ---------- LOGIN PANEL ---------- */

.login-container {
    background: #FFFFFF;
    padding: 26px;
    border-radius: 14px;
    border: 1px solid var(--border);
    box-shadow: 0 5px 20px rgba(16, 42, 67, 0.055);
}

/* ---------- RESPONSIVE ---------- */

@media (max-width: 768px) {
    .block-container {
        padding: 1.2rem 1rem 2rem 1rem;
    }

    .main-title {
        font-size: 1.65rem;
    }

    [data-testid="stMetric"] {
        padding: 12px;
    }
}

</style>
""", unsafe_allow_html=True)



def query_all(sql, params=()):

    conn = get_connection()

    try:
        rows = conn.execute(
            sql, params
        ).fetchall()

        return [dict(row) for row in rows]

    finally:
        conn.close()


def query_one(sql, params=()):

    conn = get_connection()

    try:
        row = conn.execute(
            sql, params
        ).fetchone()

        return dict(row) if row else None

    finally:
        conn.close()


def execute_query(sql, params=()):

    conn = get_connection()

    try:
        cursor = conn.execute(
            sql, params
        )

        conn.commit()

        return cursor.lastrowid

    finally:
        conn.close()


def get_active_jobs():

    return query_all("""
        SELECT *
        FROM jobs
        WHERE is_active = 1
        ORDER BY created_at DESC
    """)


def get_recruiter_jobs(recruiter_id):

    return query_all("""
        SELECT *
        FROM jobs
        WHERE recruiter_id = ?
        ORDER BY created_at DESC
    """, (recruiter_id,))


def get_user_resume(user_id):

    return query_one("""
        SELECT *
        FROM resumes
        WHERE user_id = ?
    """, (user_id,))


def get_application_resume(candidate_id):

    return query_one("""
        SELECT id, filename, file_data, extracted_text, uploaded_at
        FROM resumes
        WHERE user_id = ?
    """, (candidate_id,))


def get_candidate_resumes():

    conn = get_connection()

    try:
        resume_columns = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(resumes)"
            ).fetchall()
        }

        if "uploaded_at" in resume_columns:
            upload_date_select = "r.uploaded_at"
            upload_order = "r.uploaded_at DESC"
        else:
            upload_date_select = "NULL AS uploaded_at"
            upload_order = "r.id DESC"

        rows = conn.execute(f"""
            SELECT
                u.id AS candidate_id,
                u.name,
                u.email,
                r.id AS resume_id,
                r.filename,
                r.extracted_text,
                {upload_date_select}
            FROM users u
            INNER JOIN resumes r ON u.id = r.user_id
            WHERE u.role = 'Job Seeker'
            ORDER BY {upload_order}
        """).fetchall()

        return [dict(row) for row in rows]

    finally:
        conn.close()


def extract_resume_text(uploaded_file):

    file_bytes = uploaded_file.getvalue()

    filename = uploaded_file.name.lower()

    if filename.endswith(".pdf"):

        reader = PdfReader(
            io.BytesIO(file_bytes)
        )

        text = "\n".join(
            page.extract_text() or ""
            for page in reader.pages
        )

    elif filename.endswith(".docx"):

        document = Document(
            io.BytesIO(file_bytes)
        )

        text = "\n".join(
            paragraph.text
            for paragraph in document.paragraphs
        )

    elif filename.endswith(".txt"):

        text = file_bytes.decode(
            "utf-8",
            errors="replace"
        )

    else:

        raise ValueError(
            "Only PDF, DOCX and TXT files are supported."
        )

    if not text.strip():

        raise ValueError(
            "No readable text was found. "
            "Scanned PDFs may require OCR."
        )

    return text, file_bytes



def extract_job_description_text(uploaded_file):
    """Extract text from PDF, DOCX, legacy DOC (if LibreOffice/antiword exists), or TXT."""
    file_bytes = uploaded_file.getvalue()
    filename = uploaded_file.name.lower()

    if filename.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(file_bytes))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
    elif filename.endswith(".docx"):
        document = Document(io.BytesIO(file_bytes))
        parts = [p.text for p in document.paragraphs if p.text.strip()]
        for table in document.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text for cell in row.cells))
        text = "\n".join(parts)
    elif filename.endswith(".doc"):
        text = ""
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = os.path.join(temp_dir, uploaded_file.name)
            with open(input_path, "wb") as f:
                f.write(file_bytes)
            antiword = shutil.which("antiword")
            soffice = shutil.which("soffice") or shutil.which("libreoffice")
            if antiword:
                result = subprocess.run([antiword, input_path], capture_output=True, text=True, timeout=30)
                if result.returncode == 0:
                    text = result.stdout
            elif soffice:
                result = subprocess.run(
                    [soffice, "--headless", "--convert-to", "txt:Text", "--outdir", temp_dir, input_path],
                    capture_output=True, text=True, timeout=60
                )
                converted_path = os.path.join(temp_dir, os.path.splitext(os.path.basename(uploaded_file.name))[0] + ".txt")
                if result.returncode == 0 and os.path.exists(converted_path):
                    with open(converted_path, "r", encoding="utf-8", errors="replace") as f:
                        text = f.read()
            else:
                raise ValueError(
                    "Legacy .doc files need LibreOffice or antiword installed. "
                    "Please install LibreOffice or save the document as .docx."
                )
    elif filename.endswith(".txt"):
        text = file_bytes.decode("utf-8", errors="replace")
    else:
        raise ValueError("Upload a PDF, DOC, DOCX or TXT job description.")

    text = text.strip()
    if not text:
        raise ValueError("No readable text was found in this file. Scanned PDFs may require OCR.")
    return text


def get_labeled_jd_value(text, labels):
    label_pattern = "|".join(re.escape(label) for label in labels)
    match = re.search(
        rf"(?im)^\s*(?:{label_pattern})\s*[:：-]\s*(.+?)\s*$",
        text
    )
    return match.group(1).strip() if match else ""


def parse_job_description_fields(text):
    """Extract common JD fields; leave uncertain fields blank for recruiter review."""
    title = get_labeled_jd_value(text, ["Job Title", "Position", "Role", "Designation"])
    company = get_labeled_jd_value(text, ["Company", "Company Name", "Organization"])
    location = get_labeled_jd_value(text, ["Location", "Job Location", "Work Location"])
    experience = get_labeled_jd_value(text, ["Experience", "Required Experience", "Work Experience"])
    qualification = get_labeled_jd_value(text, ["Qualification", "Education", "Educational Qualification", "Degree"])
    skills = get_labeled_jd_value(text, ["Required Skills", "Technical Skills", "Skills", "Key Skills"])

    if not skills:
        try:
            detected = extract_skills(text)
            if isinstance(detected, (list, tuple, set)):
                skills = ", ".join(str(item) for item in detected)
            elif detected:
                skills = str(detected)
        except Exception:
            skills = ""

    # Keep the full extracted document in the description so no JD details are lost.
    description = text
    return {
        "title": title,
        "company": company,
        "location": location,
        "description": description,
        "skills": skills,
        "experience": experience,
        "qualification": qualification,
    }


def experience_to_min_years(value):
    """Convert text such as '2-3 years' or '5+ years' to the minimum numeric threshold."""
    if value is None:
        return 0.0
    text = str(value).strip().lower()
    if not text or any(word in text for word in ("fresher", "fresh graduate", "no experience", "entry level")):
        return 0.0
    # For a range, use its lower bound as the minimum required experience.
    match = re.search(r"(\d+(?:\.\d+)?)\s*(?:-|to|–|—)\s*(\d+(?:\.\d+)?)", text)
    if match:
        return float(match.group(1))
    match = re.search(r"(\d+(?:\.\d+)?)", text)
    return float(match.group(1)) if match else 0.0


def save_resume(user_id, filename, file_bytes, text):

    execute_query("""
        INSERT INTO resumes (
            user_id,
            filename,
            file_data,
            extracted_text
        )

        VALUES (?, ?, ?, ?)

        ON CONFLICT(user_id)
        DO UPDATE SET

            filename = excluded.filename,
            file_data = excluded.file_data,
            extracted_text = excluded.extracted_text,
            uploaded_at = CURRENT_TIMESTAMP

    """, (
        user_id,
        filename,
        sqlite3.Binary(file_bytes),
        text
    ))


@st.cache_resource
def load_matching_engine():

    return MatchingEngine()


def get_engine():

    try:

        return load_matching_engine()

    except Exception as error:

        st.error(
            f"Matching engine could not load: {error}"
        )

        st.info(
            "Check your vectorizer file and installed packages."
        )

        return None


def apply_for_job(job_id, candidate_id):

    try:

        execute_query("""
            INSERT INTO applications (
                job_id,
                candidate_id,
                status
            )

            VALUES (?, ?, 'Applied')

        """, (
            job_id,
            candidate_id
        ))

        return True, "Application submitted successfully!"

    except sqlite3.IntegrityError:

        return False, "You have already applied for this job."



def save_job(user_id, job_id):

    conn = get_connection()

    try:
        cursor = conn.execute("""
            INSERT OR IGNORE INTO saved_jobs (user_id, job_id)
            VALUES (?, ?)
        """, (user_id, job_id))

        conn.commit()

        if cursor.rowcount == 1:
            return True, "Job saved successfully!"

        return False, "This job is already in your saved jobs."

    except sqlite3.Error as error:
        conn.rollback()
        return False, f"Unable to save job: {error}"

    finally:
        conn.close()


def get_saved_jobs(user_id):

    return query_all("""
        SELECT j.*

        FROM jobs j

        INNER JOIN saved_jobs s
        ON j.id = s.job_id

        WHERE s.user_id = ?

        ORDER BY s.saved_at DESC

    """, (user_id,))


def get_candidate_applications(user_id):

    return query_all("""
        SELECT
            a.id AS application_id,
            a.status,
            a.applied_at,
            a.updated_at,
            j.id AS job_id,
            j.title,
            j.company,
            j.location

        FROM applications a

        INNER JOIN jobs j
        ON a.job_id = j.id

        WHERE a.candidate_id = ?

        ORDER BY a.applied_at DESC

    """, (user_id,))


def get_recruiter_applications(recruiter_id):

    return query_all("""
        SELECT
            a.id AS application_id,
            a.status,
            a.applied_at,
            a.updated_at,

            j.id AS job_id,
            j.title,
            j.company,

            u.id AS candidate_id,
            u.name AS candidate_name,
            u.email AS candidate_email,
            r.id AS resume_id,
            r.filename AS resume_filename,
            r.extracted_text AS resume_text,
            r.uploaded_at AS resume_uploaded_at

        FROM applications a

        INNER JOIN jobs j
        ON a.job_id = j.id

        INNER JOIN users u
        ON a.candidate_id = u.id

        LEFT JOIN resumes r
        ON r.user_id = u.id

        WHERE j.recruiter_id = ?

        ORDER BY a.applied_at DESC

    """, (recruiter_id,))


def save_ats_report(user_id, resume_id, report):

    execute_query("""
        INSERT INTO ats_reports (
            user_id,
            resume_id,
            ats_score,
            sections_found,
            missing_sections,
            detected_skills,
            suggestions
        )

        VALUES (?, ?, ?, ?, ?, ?, ?)

    """, (
        user_id,
        resume_id,
        report["ats_score"],
        json.dumps(report["sections_found"]),
        json.dumps(report["missing_sections"]),
        json.dumps(report["detected_skills"]),
        json.dumps(report["suggestions"])
    ))


def page_header(title, description):

    st.markdown(
        f'<div class="main-title">{title}</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        f'<div class="subtitle">{description}</div>',
        unsafe_allow_html=True
    )


def metric_card(label, value):

    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
        </div>
    """, unsafe_allow_html=True)


def suitability_color(suitability):

    colors = {
        "Highly Suitable": "green",
        "Suitable": "blue",
        "Moderately Suitable": "orange",
        "Low Suitability": "red"
    }

    return colors.get(
        suitability,
        "gray"
    )


def score_breakdown(result):

    st.markdown("#### Matching score breakdown")

    st.progress(
        min(result["final_score"] / 100, 1.0)
    )

    st.write(
        f"**Final matching score:** "
        f"{result['final_score']}%"
    )

    columns = st.columns(4)

    metrics = [
        ("Skills", result["skill_score"]),
        ("SBERT", result["sbert_score"]),
        ("Experience", result["experience_score"]),
        ("Qualification", result["qualification_score"])
    ]

    for col, (label, value) in zip(columns, metrics):

        with col:
            st.metric(label, f"{value:.1f}%")


def authentication_page():

    st.markdown("<br>", unsafe_allow_html=True)

    left, right = st.columns(
        [1.1, 1],
        gap="large"
    )

    with left:

        st.markdown(
            '<div class="main-title">TalentSync AI</div>',
            unsafe_allow_html=True
        )

        st.markdown(
            "### Intelligent Recruitment Platform"
        )

        st.write(
            "Connect talent with opportunity through "
            "AI-powered resume analysis and job matching."
        )

        st.markdown("")

        st.markdown("""
        - AI-powered resume screening
        - Explainable skill-gap analysis
        - Intelligent job recommendations
        - Recruiter candidate comparison
        - Application progress tracking
        """)

    with right:

        st.markdown(
            '<div class="login-container">',
            unsafe_allow_html=True
        )

        login_tab, register_tab = st.tabs([
            "Sign In",
            "Create Account"
        ])

        with login_tab:

            st.subheader("Welcome back")

            with st.form("login_form"):
                email = st.text_input(
                    "Email address",
                    key="login_email"
                )

                password = st.text_input(
                    "Password",
                    type="password",
                    key="login_password"
                )

                login_submitted = st.form_submit_button(
                    "Sign In",
                    use_container_width=True,
                    type="primary"
                )

            if login_submitted:

                if not email.strip() or not password:
                    st.error("Please enter your email address and password.")

                else:
                    user = login_user(
                        email.strip().lower(),
                        password
                    )

                    if user is not None:
                        st.session_state.user = user
                        st.session_state.pop("login_password", None)
                        st.success("Login successful!")
                        st.rerun()

                    else:
                        st.error(
                            "Login verification failed. "
                            "Check your email and password, then try again."
                        )

        with register_tab:

            st.subheader("Create your account")

            name = st.text_input(
                "Full name",
                key="register_name"
            )

            new_email = st.text_input(
                "Email address",
                key="register_email"
            )

            new_password = st.text_input(
                "Password",
                type="password",
                key="register_password"
            )

            confirm_password = st.text_input(
                "Confirm password",
                type="password",
                key="confirm_password"
            )

            role = st.selectbox(
                "Register as",
                [
                    "Job Seeker",
                    "Recruiter"
                ]
            )

            if st.button(
                "Create Account",
                use_container_width=True,
                type="primary"
            ):

                if new_password != confirm_password:

                    st.error(
                        "Passwords do not match."
                    )

                else:

                    success, message = register_user(
                        name,
                        new_email,
                        new_password,
                        role
                    )

                    if success:

                        st.success(message)

                        st.info(
                            "You can now sign in using your account."
                        )

                    else:

                        st.error(message)

        st.markdown(
            "</div>",
            unsafe_allow_html=True
        )


def seeker_dashboard(user):

    page_header(
        "Overview",
        f"Welcome back, {user['name']}. Here's your career workspace."
    )

    resume = get_user_resume(
        user["id"]
    )

    applications = get_candidate_applications(
        user["id"]
    )

    saved = get_saved_jobs(
        user["id"]
    )

    jobs = get_active_jobs()

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        st.metric(
            "Available Jobs",
            len(jobs)
        )

    with c2:
        st.metric(
            "Applications",
            len(applications)
        )

    with c3:
        st.metric(
            "Saved Jobs",
            len(saved)
        )

    with c4:
        st.metric(
            "Resume Status",
            "Uploaded" if resume else "Pending"
        )

    st.markdown(
        '<div class="section-heading">Getting started</div>',
        unsafe_allow_html=True
    )

    if not resume:

        st.warning(
            "Upload your resume to unlock AI-powered job recommendations."
        )

    else:

        st.success(
            f"Your resume is available: {resume['filename']}"
        )

    st.markdown("### Recent applications")

    if applications:

        df = pd.DataFrame(applications)

        st.dataframe(
            df[[
                "title",
                "company",
                "status",
                "applied_at"
            ]],
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info(
            "You have not submitted any applications yet."
        )


# =========================================================
# 11. JOB SEEKER - RESUME AND ATS ANALYSIS
# =========================================================

def seeker_resume_page(user):

    page_header(
        "My Resume",
        "Manage your resume and review your ATS content analysis."
    )

    uploaded_file = st.file_uploader(
        "Upload or replace your resume",
        type=["pdf", "docx", "txt"],
        help="Supported formats: PDF, DOCX and TXT."
    )

    if uploaded_file:

        if len(uploaded_file.getvalue()) > 5 * 1024 * 1024:

            st.error(
                "File size must not exceed 5 MB."
            )

        elif st.button(
            "Upload Resume",
            type="primary"
        ):

            try:

                text, file_bytes = extract_resume_text(
                    uploaded_file
                )

                save_resume(
                    user["id"],
                    uploaded_file.name,
                    file_bytes,
                    text
                )

                st.success(
                    "Resume uploaded successfully!"
                )

                st.rerun()

            except Exception as error:

                st.error(
                    f"Resume processing failed: {error}"
                )

    resume = get_user_resume(
        user["id"]
    )

    if not resume:

        st.info(
            "Upload your resume to begin ATS analysis."
        )

        return

    st.divider()

    st.markdown("### Current resume")

    st.write(
        f"**Filename:** {resume['filename']}"
    )

    uploaded_date = resume.get("uploaded_at") or "Date not available"

    st.write(
        f"**Uploaded:** {uploaded_date}"
    )

    with st.expander("Preview extracted resume text"):

        st.text(resume["extracted_text"][:12000])

    if st.button(
        "Analyze My Resume",
        type="primary"
    ):

        report = analyze_resume_ats(
            resume["extracted_text"]
        )

        st.session_state.ats_report = report

        save_ats_report(
            user["id"],
            resume["id"],
            report
        )

    report = st.session_state.get(
        "ats_report"
    )

    if report:

        st.divider()

        st.markdown("### ATS Resume Analysis")

        c1, c2, c3 = st.columns(3)

        with c1:
            st.metric(
                "Resume Quality Score",
                f"{report['ats_score']}/100"
            )

        with c2:
            st.metric(
                "Detected Skills",
                len(report["detected_skills"])
            )

        with c3:
            st.metric(
                "Word Count",
                report["word_count"]
            )

        st.progress(
            report["ats_score"] / 100
        )

        st.caption(
            "This is a rule-based content-completeness score, "
            "not a score from a commercial ATS."
        )

        left, right = st.columns(2)

        with left:

            st.markdown("#### Sections detected")

            for section in report["sections_found"]:

                st.success(section)

        with right:

            st.markdown("#### Sections to consider adding")

            if report["missing_sections"]:

                for section in report["missing_sections"]:

                    st.warning(section)

            else:

                st.success(
                    "All tracked resume sections were detected."
                )

        st.markdown("#### Detected technical skills")

        if report["detected_skills"]:

            st.write(
                ", ".join(report["detected_skills"])
            )

        else:

            st.info(
                "No skills from the current skill dictionary were detected."
            )

        st.markdown("#### Improvement suggestions")

        for suggestion in report["suggestions"]:

            st.write(f"• {suggestion}")

        report_json = json.dumps(
            report,
            indent=4
        )

        st.download_button(
            "Download ATS Analysis JSON",
            data=report_json,
            file_name="talentsync_ats_report.json",
            mime="application/json"
        )


def seeker_find_jobs_page(user):

    page_header(
        "Find Opportunities",
        "Discover relevant jobs using your resume and AI matching."
    )

    resume = get_user_resume(
        user["id"]
    )

    if not resume:

        st.warning(
            "Please upload your resume before searching for jobs."
        )

        return

    jobs = get_active_jobs()

    if not jobs:

        st.info(
            "No active jobs are available right now."
        )

        return

    st.write(
        f"{len(jobs)} active opportunities are available."
    )

    engine = get_engine()

    if engine is None:
        return

    if st.button(
        "Find Matching Jobs",
        type="primary"
    ):

        with st.spinner(
            "Analyzing your resume and matching opportunities..."
        ):

            results = engine.rank(
                resume["extracted_text"],
                jobs
            )

            st.session_state.job_results = results

    results = st.session_state.get(
        "job_results",
        []
    )

    if not results:
        return

    st.divider()

    st.markdown("### Recommended jobs")

    for result in results:

        with st.container(border=True):

            left, right = st.columns(
                [3, 1]
            )

            with left:

                st.markdown(
                    f"### {result['title']}"
                )

                st.write(
                    f"{result['company']} · {result['location']}"
                )

                st.caption(
                    result["suitability"]
                )

            with right:

                st.metric(
                    "Match Score",
                    f"{result['final_score']}%"
                )

            with st.expander("View match details"):

                score_breakdown(result)

                a, b = st.columns(2)

                with a:

                    st.markdown("**Matched Skills**")

                    st.write(
                        ", ".join(result["matched_skills"])
                        if result["matched_skills"]
                        else "No matching skills identified."
                    )

                with b:

                    st.markdown("**Missing Skills**")

                    st.write(
                        ", ".join(result["missing_skills"])
                        if result["missing_skills"]
                        else "No missing required skills."
                    )

                st.write(
                    result["description"]
                )

            button_col1, button_col2 = st.columns(2)

            with button_col1:

                if st.button(
                    "Apply Now",
                    key=f"apply_{result['job_id']}"
                ):

                    success, message = apply_for_job(
                        result["job_id"],
                        user["id"]
                    )

                    if success:
                        st.success(message)
                    else:
                        st.warning(message)

            with button_col2:

                if st.button(
                    "Save Job",
                    key=f"save_{result['job_id']}"
                ):

                    success, message = save_job(
                        user["id"],
                        result["job_id"]
                    )

                    if success:
                        st.success(message)
                    else:
                        st.warning(message)


def seeker_saved_jobs_page(user):

    page_header(
        "Saved Jobs",
        "Your bookmarked career opportunities."
    )

    saved = get_saved_jobs(
        user["id"]
    )

    if not saved:

        st.info(
            "You have not saved any jobs yet."
        )

        return

    for job in saved:

        with st.container(border=True):

            st.markdown(
                f"### {job['title']}"
            )

            st.write(
                f"{job['company']} · {job['location']}"
            )

            st.write(
                job["description"][:300]
            )

            if st.button(
                "Apply",
                key=f"saved_apply_{job['id']}"
            ):

                success, message = apply_for_job(
                    job["id"],
                    user["id"]
                )

                if success:
                    st.success(message)
                else:
                    st.warning(message)


def seeker_applications_page(user):

    page_header(
        "Application Tracking",
        "Follow the progress of your submitted job applications."
    )

    applications = get_candidate_applications(
        user["id"]
    )

    if not applications:

        st.info(
            "Your application history will appear here."
        )

        return

    df = pd.DataFrame(applications)

    st.metric(
        "Total Applications",
        len(applications)
    )

    status_counts = df["status"].value_counts()

    st.markdown("### Application status overview")

    st.bar_chart(status_counts)

    st.markdown("### Application history")

    display_df = df[[
        "title",
        "company",
        "location",
        "status",
        "applied_at",
        "updated_at"
    ]]

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True
    )


def recruiter_dashboard(user):

    page_header(
        "Recruiter Overview",
        f"Welcome, {user['name']}. Manage your recruitment activity."
    )

    jobs = get_recruiter_jobs(
        user["id"]
    )

    applications = get_recruiter_applications(
        user["id"]
    )

    active_jobs = sum(
        1 for job in jobs
        if job["is_active"] == 1
    )

    candidates = get_candidate_resumes()

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        st.metric(
            "Total Jobs",
            len(jobs)
        )

    with c2:
        st.metric(
            "Active Jobs",
            active_jobs
        )

    with c3:
        st.metric(
            "Applications",
            len(applications)
        )

    with c4:
        st.metric(
            "Available Resumes",
            len(candidates)
        )

    st.markdown("### Recent applications")

    if applications:

        df = pd.DataFrame(applications)

        st.dataframe(
            df[[
                "candidate_name",
                "title",
                "status",
                "applied_at"
            ]].head(10),
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info(
            "Applications will appear here when candidates apply."
        )


def recruiter_jobs_page(user):

    page_header(
        "Manage Jobs",
        "Create, edit, activate, deactivate and remove your recruitment opportunities."
    )

    st.markdown("### Upload a job description")
    jd_file = st.file_uploader(
        "Upload JD (PDF, DOC or DOCX)",
        type=["pdf", "doc", "docx", "txt"],
        key="recruiter_jd_upload"
    )
    if jd_file is not None:
        if st.button("Extract details from JD", key="extract_jd_button"):
            try:
                jd_text = extract_job_description_text(jd_file)
                fields = parse_job_description_fields(jd_text)
                for field, value in fields.items():
                    st.session_state[f"new_job_{field}"] = value
                st.session_state["new_job_jd_loaded"] = True
                st.success("Job description extracted. Review and correct the fields below before publishing.")
                st.rerun()
            except Exception as error:
                st.error(f"Could not read the job description: {error}")

    with st.expander("Create a new job", expanded=True):
        with st.form("create_job_form"):
            title = st.text_input("Job title", key="new_job_title")
            company = st.text_input("Company name", key="new_job_company")
            location = st.text_input("Job location", key="new_job_location")
            description = st.text_area("Job description", height=180, key="new_job_description")
            skills = st.text_input(
                "Required skills", placeholder="Python, SQL, Machine Learning",
                key="new_job_skills"
            )
            experience = st.text_input(
                "Required experience", placeholder="e.g. 2-3 years, 3 years, Fresher, 5+ years",
                key="new_job_experience"
            )
            qualification = st.text_input(
                "Required qualification", placeholder="MCA, B.Tech, Bachelor's degree",
                key="new_job_qualification"
            )
            submitted = st.form_submit_button("Publish Job", type="primary")

            if submitted:
                if not title.strip() or not company.strip() or not description.strip():
                    st.error("Job title, company and description are required.")
                else:
                    experience_text = experience.strip() or "Not specified"
                    min_years = experience_to_min_years(experience_text)
                    execute_query("""
                        INSERT INTO jobs (
                            recruiter_id, title, company, location, description,
                            required_skills, min_experience, experience_text,
                            qualification, is_active
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                    """, (
                        user["id"], title.strip(), company.strip(), location.strip(),
                        description.strip(), skills.strip(), min_years, experience_text,
                        qualification.strip()
                    ))
                    st.success("Job published successfully!")
                    st.rerun()

    st.divider()
    jobs = get_recruiter_jobs(user["id"])
    st.markdown("### Your published jobs")

    if not jobs:
        st.info("You have not published any jobs yet.")
        return

    for job in jobs:
        with st.container(border=True):
            left, right = st.columns([3, 1])
            with left:
                st.markdown(f"### {job['title']}")
                st.write(f"{job['company']} · {job.get('location') or 'Location not specified'}")
                st.caption("Active" if job["is_active"] else "Inactive")
            with right:
                if job["is_active"]:
                    if st.button("Deactivate", key=f"deactivate_{job['id']}"):
                        execute_query(
                            "UPDATE jobs SET is_active = 0 WHERE id = ? AND recruiter_id = ?",
                            (job["id"], user["id"])
                        )
                        st.rerun()
                else:
                    if st.button("Activate", key=f"activate_{job['id']}"):
                        execute_query(
                            "UPDATE jobs SET is_active = 1 WHERE id = ? AND recruiter_id = ?",
                            (job["id"], user["id"])
                        )
                        st.rerun()

            with st.expander("View job details"):
                st.write(job["description"])
                st.write(f"**Required skills:** {job.get('required_skills') or 'Not specified'}")
                st.write(f"**Experience:** {job.get('experience_text') or (str(job.get('min_experience') or 0) + ' years')} ")
                st.write(f"**Qualification:** {job.get('qualification') or 'Not specified'}")

            with st.expander("Edit this published job"):
                with st.form(f"edit_job_form_{job['id']}"):
                    edit_title = st.text_input("Job title", value=job["title"], key=f"edit_title_{job['id']}")
                    edit_company = st.text_input("Company name", value=job["company"], key=f"edit_company_{job['id']}")
                    edit_location = st.text_input("Job location", value=job.get("location") or "", key=f"edit_location_{job['id']}")
                    edit_description = st.text_area(
                        "Job description", value=job["description"], height=160,
                        key=f"edit_description_{job['id']}"
                    )
                    edit_skills = st.text_input(
                        "Required skills", value=job.get("required_skills") or "",
                        key=f"edit_skills_{job['id']}"
                    )
                    edit_experience = st.text_input(
                        "Required experience",
                        value=job.get("experience_text") or str(job.get("min_experience") or 0),
                        placeholder="2-3 years, 3 years, Fresher, 5+ years",
                        key=f"edit_experience_{job['id']}"
                    )
                    edit_qualification = st.text_input(
                        "Required qualification", value=job.get("qualification") or "",
                        key=f"edit_qualification_{job['id']}"
                    )
                    save_edits = st.form_submit_button("Save Job Changes", type="primary")

                    if save_edits:
                        if not edit_title.strip() or not edit_company.strip() or not edit_description.strip():
                            st.error("Job title, company and description cannot be empty.")
                        else:
                            execute_query("""
                                UPDATE jobs
                                SET title = ?, company = ?, location = ?, description = ?,
                                    required_skills = ?, min_experience = ?, experience_text = ?, qualification = ?
                                WHERE id = ? AND recruiter_id = ?
                            """, (
                                edit_title.strip(), edit_company.strip(), edit_location.strip(),
                                edit_description.strip(), edit_skills.strip(),
                                experience_to_min_years(edit_experience), edit_experience.strip(),
                                edit_qualification.strip(), job["id"], user["id"]
                            ))
                            st.success("Job details updated. New screening runs will use the updated requirements.")
                            st.rerun()

            # Deletion is restricted to the signed-in recruiter's own job.
            with st.expander("Delete job permanently"):
                st.warning("Deleting a job also removes its applications and saved-job references. Candidate accounts and resumes are not deleted.")
                confirm = st.checkbox(
                    "I understand and want to permanently delete this job.",
                    key=f"confirm_delete_job_{job['id']}"
                )
                if st.button("Delete Job", key=f"delete_job_{job['id']}", type="secondary", disabled=not confirm):
                    execute_query(
                        "DELETE FROM jobs WHERE id = ? AND recruiter_id = ?",
                        (job["id"], user["id"])
                    )
                    if st.session_state.get("screened_job_id") == job["id"]:
                        st.session_state.pop("screened_job_id", None)
                        st.session_state.pop("candidate_results", None)
                    st.success("Job and its related applications were deleted.")
                    st.rerun()


def recruiter_candidates_page(user):

    page_header(
        "Candidate Screening",
        "Discover and rank candidates against your job requirements."
    )

    jobs = get_recruiter_jobs(
        user["id"]
    )

    jobs = [
        job for job in jobs
        if job["is_active"] == 1
    ]

    if not jobs:

        st.warning(
            "Publish or activate a job before screening candidates."
        )

        return

    candidates = get_candidate_resumes()

    if not candidates:

        st.info(
            "No job seeker resumes are available yet."
        )

        return

    job_lookup = {
        f"{job['title']} | {job['company']} | ID {job['id']}": job
        for job in jobs
    }

    selected_job_label = st.selectbox(
        "Select a job to screen candidates",
        list(job_lookup.keys())
    )

    selected_job = job_lookup[
        selected_job_label
    ]

    st.write(
        f"Candidates with uploaded resumes: {len(candidates)}"
    )

    engine = get_engine()

    if engine is None:
        return

    if st.button(
        "Screen Candidates",
        type="primary"
    ):

        candidate_inputs = [
            {
                "candidate_id": candidate["candidate_id"],
                "name": candidate["name"],
                "resume_text": candidate["extracted_text"]
            }
            for candidate in candidates
        ]

        with st.spinner(
            "Analyzing candidate resumes..."
        ):

            results = engine.rank_candidates_for_job(
                selected_job,
                candidate_inputs
            )

            st.session_state.candidate_results = results

            st.session_state.screened_job_id = selected_job["id"]

    results = st.session_state.get(
        "candidate_results",
        []
    )

    if not results:
        return

    if st.session_state.get(
        "screened_job_id"
    ) != selected_job["id"]:

        st.info(
            "Select Screen Candidates to calculate results for this job."
        )

        return

    st.divider()

    st.markdown("### Ranked candidates")

    if not results:

        st.info(
            "No candidate results were generated."
        )

        return

    df = pd.DataFrame(results)

    display_df = df[[
        "candidate_name",
        "final_score",
        "suitability",
        "skill_score",
        "sbert_score",
        "experience_score",
        "qualification_score"
    ]].copy()

    display_df.columns = [
        "Candidate",
        "Final Score",
        "Suitability",
        "Skills",
        "SBERT",
        "Experience",
        "Qualification"
    ]

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "Export Candidate Ranking CSV",
        data=display_df.to_csv(index=False),
        file_name="candidate_ranking.csv",
        mime="text/csv"
    )

    st.markdown("### Candidate details")

    candidate_lookup = {
        f"{item['candidate_name']} (ID {item['candidate_id']})": item
        for item in results
    }

    selected_candidate_label = st.selectbox(
        "Choose a candidate",
        list(candidate_lookup.keys()),
        key="candidate_detail_select"
    )

    selected_candidate = candidate_lookup[
        selected_candidate_label
    ]

    st.markdown(
        f"#### {selected_candidate['candidate_name']}"
    )

    st.metric(
        "Final Matching Score",
        f"{selected_candidate['final_score']}%"
    )

    score_breakdown(
        selected_candidate
    )

    st.write(
        "**Matched skills:**",
        ", ".join(selected_candidate["matched_skills"])
    )

    st.write(
        "**Missing skills:**",
        ", ".join(selected_candidate["missing_skills"])
    )


def recruiter_comparison_page(user):

    page_header(
        "Candidate Comparison",
        "Compare shortlisted candidates using explainable matching scores."
    )

    results = st.session_state.get(
        "candidate_results",
        []
    )

    if not results:

        st.info(
            "First screen candidates from the Candidate Screening page."
        )

        return

    if len(results) < 2:

        st.warning(
            "At least two candidates are needed for comparison."
        )

        return

    candidate_lookup = {
        f"{item['candidate_name']} (ID {item['candidate_id']})": item
        for item in results
    }

    selected = st.multiselect(
        "Select candidates to compare",
        list(candidate_lookup.keys()),
        default=list(candidate_lookup.keys())[:2],
        max_selections=5
    )

    if len(selected) < 2:

        st.info(
            "Select at least two candidates."
        )

        return

    compared = [
        candidate_lookup[name]
        for name in selected
    ]

    comparison_df = pd.DataFrame([

        {
            "Candidate": item["candidate_name"],
            "Final Score": item["final_score"],
            "Skills": item["skill_score"],
            "SBERT": item["sbert_score"],
            "Experience": item["experience_score"],
            "Qualification": item["qualification_score"],
            "Suitability": item["suitability"]
        }

        for item in compared

    ])

    st.markdown("### Comparison results")

    st.dataframe(
        comparison_df,
        use_container_width=True,
        hide_index=True
    )

    st.markdown("### Score comparison")

    chart_df = comparison_df.set_index(
        "Candidate"
    )[[
        "Final Score",
        "Skills",
        "SBERT",
        "Experience",
        "Qualification"
    ]]

    st.bar_chart(
        chart_df
    )

    st.markdown("### Skill comparison")

    for item in compared:

        with st.container(border=True):

            st.markdown(
                f"**{item['candidate_name']}**"
            )

            st.write(
                f"Matched: {', '.join(item['matched_skills']) or 'None'}"
            )

            st.write(
                f"Missing: {', '.join(item['missing_skills']) or 'None'}"
            )

    st.caption(
        "Comparison scores are decision-support indicators. "
        "Recruiters should review candidate qualifications and "
        "evidence before making hiring decisions."
    )


def recruiter_applications_page(user):

    page_header(
        "Applications",
        "Review applicants, view their submitted resumes and update recruitment progress."
    )

    applications = get_recruiter_applications(user["id"])

    if not applications:
        st.info("No applications have been received yet.")
        return

    df = pd.DataFrame(applications)
    st.metric("Total Applications", len(applications))
    st.dataframe(
        df[["candidate_name", "candidate_email", "title", "status", "applied_at"]],
        use_container_width=True, hide_index=True
    )

    st.divider()
    st.markdown("### View applicant resume")
    application_lookup = {
        (
            f"{item['candidate_name']} | {item['title']} | "
            f"Application {item['application_id']}"
        ): item for item in applications
    }
    selected_label = st.selectbox(
        "Select an applicant", list(application_lookup.keys()), key="applicant_resume_select"
    )
    selected_application = application_lookup[selected_label]

    resume = get_application_resume(selected_application["candidate_id"])
    if resume and resume.get("file_data"):
        st.write(f"**Candidate:** {selected_application['candidate_name']}")
        st.write(f"**Applied for:** {selected_application['title']}")
        st.write(f"**Resume file:** {resume['filename']}")
        if resume.get("uploaded_at"):
            st.caption(f"Uploaded: {resume['uploaded_at']}")

        file_bytes = bytes(resume["file_data"])
        filename = resume["filename"] or "candidate_resume"
        extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        mime_types = {
            "pdf": "application/pdf",
            "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "doc": "application/msword",
            "txt": "text/plain"
        }
        st.download_button(
            "Download Resume", data=file_bytes, file_name=filename,
            mime=mime_types.get(extension, "application/octet-stream"),
            key=f"download_resume_{selected_application['application_id']}"
        )

        if extension == "pdf":
            import base64
            encoded_pdf = base64.b64encode(file_bytes).decode("utf-8")
            st.markdown("**PDF Resume Preview**")
            st.components.v1.html(
                f'<iframe src="data:application/pdf;base64,{encoded_pdf}" '
                'width="100%" height="650" type="application/pdf"></iframe>',
                height=670, scrolling=True
            )
        elif extension in ("docx", "doc"):
            st.markdown("**Extracted Resume Text Preview**")
            st.text_area(
                "Resume content", value=resume.get("extracted_text") or "No extracted text available.",
                height=350, disabled=True, key=f"resume_preview_{selected_application['application_id']}"
            )
        elif extension == "txt":
            st.text_area(
                "Resume Preview", value=file_bytes.decode("utf-8", errors="replace"),
                height=350, disabled=True, key=f"resume_preview_{selected_application['application_id']}"
            )
        else:
            st.info("Preview is not available for this file type. Use Download Resume to open it.")
    else:
        st.warning("This applicant has not uploaded a resume yet.")

    st.divider()
    st.markdown("### Update application status")
    statuses = ["Applied", "Under Review", "Shortlisted", "Interview", "Selected", "Rejected"]
    current_status = selected_application["status"]
    status_index = statuses.index(current_status) if current_status in statuses else 0
    new_status = st.selectbox(
        "New status", statuses, index=status_index,
        key=f"new_status_{selected_application['application_id']}"
    )

    if st.button("Update Status", type="primary", key="update_app_status"):
        execute_query("""
            UPDATE applications
            SET status = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
              AND job_id IN (SELECT id FROM jobs WHERE recruiter_id = ?)
        """, (new_status, selected_application["application_id"], user["id"]))
        st.success("Application status updated.")
        st.rerun()

    st.download_button(
        "Download Applications CSV", data=df.drop(
            columns=["resume_text"], errors="ignore"
        ).to_csv(index=False),
        file_name="talentsync_applications.csv", mime="text/csv"
    )


def recruiter_analytics_page(user):

    page_header(
        "Recruitment Analytics",
        "Understand your job postings and candidate activity."
    )

    jobs = get_recruiter_jobs(
        user["id"]
    )

    applications = get_recruiter_applications(
        user["id"]
    )

    candidates = get_candidate_resumes()

    active_jobs = sum(
        1 for job in jobs
        if job["is_active"] == 1
    )

    total_applications = len(
        applications
    )

    shortlisted = sum(
        1 for app in applications
        if app["status"] in [
            "Shortlisted",
            "Interview",
            "Selected"
        ]
    )

    selected_count = sum(
        1 for app in applications
        if app["status"] == "Selected"
    )

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        st.metric(
            "Published Jobs",
            len(jobs)
        )

    with c2:
        st.metric(
            "Active Jobs",
            active_jobs
        )

    with c3:
        st.metric(
            "Applications",
            total_applications
        )

    with c4:
        st.metric(
            "Shortlisted / Later Stage",
            shortlisted
        )

    st.divider()

    left, right = st.columns(2)

    with left:

        st.markdown("### Application status distribution")

        if applications:

            status_counts = pd.Series(
                [
                    app["status"]
                    for app in applications
                ]
            ).value_counts()

            st.bar_chart(
                status_counts
            )

        else:

            st.info(
                "No application data available."
            )

    with right:

        st.markdown("### Job activity")

        if jobs:

            job_df = pd.DataFrame(jobs)

            job_activity = pd.DataFrame({

                "Job": job_df["title"],

                "Active": job_df["is_active"]

            })

            st.bar_chart(
                job_activity.set_index("Job")
            )

        else:

            st.info(
                "No job postings available."
            )

    st.divider()

    st.markdown("### Recruitment summary")

    st.write(
        f"**Registered candidates with resumes:** {len(candidates)}"
    )

    st.write(
        f"**Total applications received:** {total_applications}"
    )

    st.write(
        f"**Shortlisted, interview or selected:** {shortlisted}"
    )

    st.write(
        f"**Selected applications:** {selected_count}"
    )

    if total_applications:

        selection_rate = (
            selected_count / total_applications
        ) * 100

        st.metric(
            "Selection Rate",
            f"{selection_rate:.1f}%"
        )

    else:

        st.metric(
            "Selection Rate",
            "N/A"
        )

    st.caption(
        "Analytics reflect activity recorded in TalentSync AI, "
        "not a prediction of future hiring outcomes."
    )


def profile_page(user):

    page_header(
        "My Profile",
        "Review your TalentSync AI account information."
    )

    st.markdown("### Account information")

    st.write(
        f"**Name:** {user['name']}"
    )

    st.write(
        f"**Email:** {user['email']}"
    )

    st.write(
        f"**Role:** {user['role']}"
    )

    st.write(
        f"**Account created:** {user.get('created_at', 'Not available')}"
    )


def main():

    if "user" not in st.session_state:

        st.session_state.user = None

    if st.session_state.user is None:

        authentication_page()

        return

    user = st.session_state.user

    with st.sidebar:

        st.markdown("# TalentSync AI")

        st.caption(
            "INTELLIGENT RECRUITMENT PLATFORM"
        )

        st.divider()

        st.write(
            f"**{user['name']}**"
        )

        st.caption(
            user["role"]
        )

        st.divider()

        if user["role"] == "Job Seeker":

            menu_items = [
                "Overview",
                "My Resume",
                "Find Jobs",
                "Saved Jobs",
                "Application Tracking",
                "My Profile"
            ]

        else:

            menu_items = [
                "Overview",
                "Manage Jobs",
                "Candidate Screening",
                "Candidate Comparison",
                "Applications",
                "Recruitment Analytics",
                "My Profile"
            ]

        selected_page = st.radio(
            "NAVIGATION",
            menu_items,
            label_visibility="collapsed"
        )

        st.divider()

        if st.button(
            "Sign Out",
            use_container_width=True
        ):

            st.session_state.user = None

            for key in [
                "job_results",
                "candidate_results",
                "screened_job_id",
                "ats_report"
            ]:

                st.session_state.pop(
                    key,
                    None
                )

            st.rerun()

        st.caption(
            "TalentSync AI · Recruitment Intelligence"
        )

    if user["role"] == "Job Seeker":

        if selected_page == "Overview":

            seeker_dashboard(user)

        elif selected_page == "My Resume":

            seeker_resume_page(user)

        elif selected_page == "Find Jobs":

            seeker_find_jobs_page(user)

        elif selected_page == "Saved Jobs":

            seeker_saved_jobs_page(user)

        elif selected_page == "Application Tracking":

            seeker_applications_page(user)

        elif selected_page == "My Profile":

            profile_page(user)

    elif user["role"] == "Recruiter":

        if selected_page == "Overview":

            recruiter_dashboard(user)

        elif selected_page == "Manage Jobs":

            recruiter_jobs_page(user)

        elif selected_page == "Candidate Screening":

            recruiter_candidates_page(user)

        elif selected_page == "Candidate Comparison":

            recruiter_comparison_page(user)

        elif selected_page == "Applications":

            recruiter_applications_page(user)

        elif selected_page == "Recruitment Analytics":

            recruiter_analytics_page(user)

        elif selected_page == "My Profile":

            profile_page(user)


if __name__ == "__main__":

    main()
