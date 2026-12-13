import sqlite3

DB_NAME = "talentsync.db"


def get_connection():
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def add_column_if_missing(conn, table_name, column_name, column_type):
    columns = [row["name"] for row in conn.execute(
        f"PRAGMA table_info({table_name})"
    ).fetchall()]
    if column_name not in columns:
        conn.execute(
            f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_type}"
        )
        print(f"Added {column_name} column to {table_name} table.")



def migrate_database(conn):
    add_column_if_missing(conn, "resumes", "uploaded_at", "TIMESTAMP")
    conn.execute("""
        UPDATE resumes
        SET uploaded_at = CURRENT_TIMESTAMP
        WHERE uploaded_at IS NULL
    """)

    add_column_if_missing(conn, "users", "created_at", "TIMESTAMP")
    conn.execute("""
        UPDATE users
        SET created_at = CURRENT_TIMESTAMP
        WHERE created_at IS NULL
    """)

    add_column_if_missing(conn, "jobs", "created_at", "TIMESTAMP")
    add_column_if_missing(conn, "jobs", "experience_text", "TEXT")
    conn.execute("""
        UPDATE jobs
        SET created_at = CURRENT_TIMESTAMP
        WHERE created_at IS NULL
    """)

    add_column_if_missing(conn, "saved_jobs", "saved_at", "TIMESTAMP")
    conn.execute("""
        UPDATE saved_jobs
        SET saved_at = CURRENT_TIMESTAMP
        WHERE saved_at IS NULL
    """)

    # Remove the incorrect triggers
    conn.execute("DROP TRIGGER IF EXISTS trg_saved_jobs_saved_at")
    conn.execute("DROP TRIGGER IF EXISTS trg_jobs_created_at")

    # Recreate saved_jobs trigger using its composite primary key
    conn.execute("""
        CREATE TRIGGER trg_saved_jobs_saved_at
        AFTER INSERT ON saved_jobs
        WHEN NEW.saved_at IS NULL
        BEGIN
            UPDATE saved_jobs
            SET saved_at = CURRENT_TIMESTAMP
            WHERE user_id = NEW.user_id
              AND job_id = NEW.job_id;
        END
    """)

    # Recreate jobs trigger using jobs.id
    conn.execute("""
        CREATE TRIGGER trg_jobs_created_at
        AFTER INSERT ON jobs
        WHEN NEW.created_at IS NULL
        BEGIN
            UPDATE jobs
            SET created_at = CURRENT_TIMESTAMP
            WHERE id = NEW.id;
        END
    """)

    conn.commit()
    print("Database migration completed successfully!")


def init_db():
    with get_connection() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('Recruiter', 'Job Seeker')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS resumes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER UNIQUE NOT NULL,
            filename TEXT NOT NULL,
            file_data BLOB NOT NULL,
            extracted_text TEXT NOT NULL,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            recruiter_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            company TEXT NOT NULL,
            location TEXT,
            description TEXT NOT NULL,
            required_skills TEXT,
            min_experience REAL DEFAULT 0,
            experience_text TEXT,
            qualification TEXT,
            is_active INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(recruiter_id) REFERENCES users(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS saved_jobs (
            user_id INTEGER NOT NULL,
            job_id INTEGER NOT NULL,
            saved_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY(user_id, job_id),
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY(job_id) REFERENCES jobs(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id INTEGER NOT NULL,
            candidate_id INTEGER NOT NULL,
            status TEXT DEFAULT 'Applied' CHECK(status IN (
                'Applied', 'Under Review', 'Shortlisted', 'Interview', 'Selected', 'Rejected'
            )),
            applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(job_id, candidate_id),
            FOREIGN KEY(job_id) REFERENCES jobs(id) ON DELETE CASCADE,
            FOREIGN KEY(candidate_id) REFERENCES users(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS ats_reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            resume_id INTEGER NOT NULL,
            ats_score REAL DEFAULT 0,
            sections_found TEXT,
            missing_sections TEXT,
            detected_skills TEXT,
            suggestions TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY(resume_id) REFERENCES resumes(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_jobs_recruiter ON jobs(recruiter_id);
        CREATE INDEX IF NOT EXISTS idx_jobs_active ON jobs(is_active);
        CREATE INDEX IF NOT EXISTS idx_resumes_user ON resumes(user_id);
        CREATE INDEX IF NOT EXISTS idx_applications_job ON applications(job_id);
        CREATE INDEX IF NOT EXISTS idx_applications_candidate ON applications(candidate_id);
        CREATE INDEX IF NOT EXISTS idx_ats_user ON ats_reports(user_id);
        """)
        migrate_database(conn)
    print("TalentSync AI database initialized successfully!")


if __name__ == "__main__":
    init_db()
