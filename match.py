
import re
from pathlib import Path

import joblib
import numpy as np

from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

from utils import (
    clean_text,
    extract_skills,
    extract_years_experience,
    qualification_score
)


# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

VECTORIZER_PATH = (
    BASE_DIR / "artifacts" / "tfidf_vectorizer.joblib"
)

SBERT_MODEL_NAME = "all-MiniLM-L6-v2"

TOP_K = 500

# Preserve original project weights
SKILL_WEIGHT = 0.50
SBERT_WEIGHT = 0.25
EXPERIENCE_WEIGHT = 0.15
QUALIFICATION_WEIGHT = 0.10


# ==========================================
# MATCHING ENGINE
# ==========================================

class MatchingEngine:

    def __init__(self):

        if not VECTORIZER_PATH.exists():

            raise FileNotFoundError(
                f"TF-IDF vectorizer not found: {VECTORIZER_PATH}"
            )

        print("Loading TF-IDF vectorizer...")

        self.vectorizer = joblib.load(
            VECTORIZER_PATH
        )

        print("Loading SBERT model...")

        self.sbert = SentenceTransformer(
            SBERT_MODEL_NAME
        )

        print("TalentSync AI matching engine ready!")


    # ======================================
    # JOB TEXT PREPARATION
    # ======================================

    @staticmethod
    def _job_text(job):

        title = job.get("title", "") or ""
        description = job.get("description", "") or ""
        skills = job.get("required_skills", "") or ""

        return clean_text(
            f"{title} {description} {skills}"
        )


    @staticmethod
    def _required_skills(job):

        raw = job.get("required_skills", "") or ""

        if isinstance(raw, (list, tuple, set)):
            return [
                str(skill).strip()
                for skill in raw
                if str(skill).strip()
            ]

        return [
            skill.strip()
            for skill in re.split(r"[,;\n|]", str(raw))
            if skill.strip()
        ]


    @staticmethod
    def _get_experience(job):

        try:
            return max(
                0.0,
                float(job.get("min_experience", 0) or 0)
            )
        except (ValueError, TypeError):
            return 0.0


    # ======================================
    # SKILL MATCHING
    # ======================================

    @staticmethod
    def _calculate_skill_score(
        resume_skills,
        required_skills
    ):

        resume_set = {
            skill.lower()
            for skill in resume_skills
        }

        required_set = {
            skill.lower()
            for skill in required_skills
        }

        if not required_set:

            return 100.0, [], []

        matched = sorted(
            resume_set.intersection(required_set)
        )

        missing = sorted(
            required_set.difference(resume_set)
        )

        score = (
            len(matched) / len(required_set)
        ) * 100

        return round(score, 2), matched, missing


    # ======================================
    # EXPERIENCE MATCHING
    # ======================================

    @staticmethod
    def _calculate_experience_score(
        resume_text,
        required_experience
    ):

        if required_experience <= 0:
            return 100.0

        candidate_experience = (
            extract_years_experience(resume_text)
        )

        score = min(
            candidate_experience / required_experience,
            1.0
        ) * 100

        return round(score, 2)


    # ======================================
    # FINAL SCORE
    # ======================================

    @staticmethod
    def _calculate_final_score(
        skill_score,
        sbert_score,
        experience_score,
        qualification_score_value
    ):

        final_score = (

            SKILL_WEIGHT * skill_score

            + SBERT_WEIGHT * sbert_score

            + EXPERIENCE_WEIGHT * experience_score

            + QUALIFICATION_WEIGHT
            * qualification_score_value

        )

        return round(
            float(final_score),
            2
        )


    @staticmethod
    def _get_suitability(score):

        if score >= 80:
            return "Highly Suitable"

        elif score >= 65:
            return "Suitable"

        elif score >= 50:
            return "Moderately Suitable"

        return "Low Suitability"


    # ======================================
    # RESULT GENERATION
    # ======================================

    def _build_result(
        self,
        resume_text,
        resume_skills,
        job,
        sbert_score
    ):

        required_skills = self._required_skills(job)

        skill_score, matched, missing = (
            self._calculate_skill_score(
                resume_skills,
                required_skills
            )
        )

        experience_score = (
            self._calculate_experience_score(
                resume_text,
                self._get_experience(job)
            )
        )

        qualification_value = qualification_score(
            resume_text,
            job.get("qualification", "") or ""
        )

        final_score = self._calculate_final_score(
            skill_score,
            sbert_score,
            experience_score,
            qualification_value
        )

        return {

            "job_id": job.get("id", job.get("job_id")),

            "title": job.get("title", ""),

            "company": job.get("company", ""),

            "location": job.get("location", ""),

            "final_score": final_score,

            "suitability": self._get_suitability(
                final_score
            ),

            "skill_score": skill_score,

            "sbert_score": round(
                float(sbert_score),
                2
            ),

            "experience_score": experience_score,

            "qualification_score": round(
                float(qualification_value),
                2
            ),

            "matched_skills": matched,

            "missing_skills": missing,

            "description": job.get("description", "")

        }


    # ======================================
    # JOB RECOMMENDATIONS
    # ======================================

    def rank(
        self,
        resume_text,
        jobs,
        top_k=TOP_K
    ):

        if not resume_text or not str(resume_text).strip():
            return []

        if not jobs:
            return []

        resume_text = str(resume_text)

        resume_clean = clean_text(resume_text)

        job_texts = [
            self._job_text(job)
            for job in jobs
        ]

        # ----------------------------------
        # Stage 1: TF-IDF Shortlisting
        # ----------------------------------

        resume_vector = self.vectorizer.transform(
            [resume_clean]
        )

        job_vectors = self.vectorizer.transform(
            job_texts
        )

        tfidf_scores = cosine_similarity(
            resume_vector,
            job_vectors
        ).flatten()

        shortlist_size = min(
            max(1, int(top_k)),
            len(jobs)
        )

        shortlist_indices = np.argsort(
            tfidf_scores
        )[::-1][:shortlist_size]

        shortlisted_jobs = [
            jobs[i]
            for i in shortlist_indices
        ]

        shortlisted_texts = [
            job_texts[i]
            for i in shortlist_indices
        ]

        # ----------------------------------
        # Stage 2: SBERT Similarity
        # ----------------------------------

        resume_embedding = self.sbert.encode(
            [resume_clean],
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False
        )

        job_embeddings = self.sbert.encode(
            shortlisted_texts,
            normalize_embeddings=True,
            convert_to_numpy=True,
            batch_size=32,
            show_progress_bar=False
        )

        semantic_scores = (
            job_embeddings @ resume_embedding.T
        ).flatten()

        # Convert cosine similarity to 0-100 scale
        semantic_scores = np.clip(
            semantic_scores * 100,
            0,
            100
        )

        # ----------------------------------
        # Stage 3: Final Scoring
        # ----------------------------------

        resume_skills = extract_skills(
            resume_text
        )

        results = []

        for index, job in enumerate(shortlisted_jobs):

            result = self._build_result(
                resume_text=resume_text,
                resume_skills=resume_skills,
                job=job,
                sbert_score=semantic_scores[index]
            )

            results.append(result)

        results.sort(
            key=lambda x: x["final_score"],
            reverse=True
        )

        return results


    # ======================================
    # RECRUITER CANDIDATE COMPARISON
    # ======================================

    def rank_candidates_for_job(
        self,
        job,
        candidates
    ):

        """
        Rank multiple candidates for one job.

        Each candidate should contain:
        {
            "candidate_id": user_id,
            "name": candidate_name,
            "resume_text": extracted_resume_text
        }

        This method calculates job embeddings once
        and candidate embeddings in batches.
        """

        if not candidates:
            return []

        valid_candidates = [
            candidate
            for candidate in candidates
            if candidate.get("resume_text")
        ]

        if not valid_candidates:
            return []

        job_text = self._job_text(job)

        resume_texts = [
            str(candidate["resume_text"])
            for candidate in valid_candidates
        ]

        clean_resumes = [
            clean_text(text)
            for text in resume_texts
        ]

        # ----------------------------------
        # TF-IDF Similarity
        # ----------------------------------

        job_vector = self.vectorizer.transform(
            [job_text]
        )

        resume_vectors = self.vectorizer.transform(
            clean_resumes
        )

        tfidf_scores = cosine_similarity(
            resume_vectors,
            job_vector
        ).flatten()

        # ----------------------------------
        # SBERT Similarity
        # ----------------------------------

        job_embedding = self.sbert.encode(
            [job_text],
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False
        )

        resume_embeddings = self.sbert.encode(
            clean_resumes,
            normalize_embeddings=True,
            convert_to_numpy=True,
            batch_size=32,
            show_progress_bar=False
        )

        semantic_scores = (
            resume_embeddings @ job_embedding.T
        ).flatten()

        semantic_scores = np.clip(
            semantic_scores * 100,
            0,
            100
        )

        # ----------------------------------
        # Candidate Results
        # ----------------------------------

        results = []

        for index, candidate in enumerate(valid_candidates):

            resume_text = resume_texts[index]

            result = self._build_result(
                resume_text=resume_text,
                resume_skills=extract_skills(resume_text),
                job=job,
                sbert_score=semantic_scores[index]
            )

            result["candidate_id"] = candidate.get(
                "candidate_id"
            )

            result["candidate_name"] = candidate.get(
                "name", "Candidate"
            )

            results.append(result)

        results.sort(
            key=lambda x: x["final_score"],
            reverse=True
        )

        return results


    # ======================================
    # CANDIDATE COMPARISON HELPER
    # ======================================

    def compare_candidates(
        self,
        job,
        candidates
    ):

        """
        Returns the same ranked results for use
        in the recruiter comparison interface.
        """

        return self.rank_candidates_for_job(
            job,
            candidates
        )
