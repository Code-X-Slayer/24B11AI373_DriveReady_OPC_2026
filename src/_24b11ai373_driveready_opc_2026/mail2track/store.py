import os
import sqlite3
import uuid
from contextlib import closing, contextmanager
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Iterator

from dotenv import load_dotenv

from _24b11ai373_driveready_opc_2026.mail2track.inbox import InboxMessage
from _24b11ai373_driveready_opc_2026.mail2track.models import EmailAnalysis


class InboxStore:
    """Local metadata store; raw email bodies are never persisted."""

    def __init__(self, path: str | Path | None = None) -> None:
        load_dotenv()
        self.path = Path(path or os.getenv("MAIL2TRACK_DB", "mail2track_inbox.db"))
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=30)
        connection.row_factory = sqlite3.Row
        return connection

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        with closing(self._connect()) as connection:
            with connection:
                yield connection

    def initialize(self) -> None:
        with self._connection() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS email_items (
                    message_id TEXT PRIMARY KEY,
                    subject TEXT NOT NULL,
                    sender TEXT NOT NULL,
                    received_at TEXT NOT NULL,
                    category TEXT NOT NULL,
                    likely_application INTEGER NOT NULL,
                    selected INTEGER NOT NULL DEFAULT 0,
                    summary TEXT NOT NULL,
                    company TEXT NOT NULL DEFAULT '',
                    role TEXT NOT NULL DEFAULT '',
                    deadline TEXT NOT NULL DEFAULT 'unknown',
                    status TEXT,
                    interview_date TEXT,
                    saved INTEGER NOT NULL DEFAULT 0,
                    scanned_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS scan_runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    finished_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    found INTEGER NOT NULL,
                    added INTEGER NOT NULL,
                    failed INTEGER NOT NULL,
                    error TEXT NOT NULL DEFAULT ''
                );
                CREATE TABLE IF NOT EXISTS chat_sessions (
                    session_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL DEFAULT 'New chat',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS chat_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (session_id) REFERENCES chat_sessions(session_id)
                        ON DELETE CASCADE
                );
                """
            )

    def create_chat(self, title: str = "New chat") -> str:
        session_id = str(uuid.uuid4())
        with self._connection() as connection:
            connection.execute(
                "INSERT INTO chat_sessions (session_id, title) VALUES (?, ?)",
                (session_id, title),
            )
        return session_id

    def list_chats(self) -> list[dict[str, Any]]:
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT session_id, title, created_at, updated_at
                FROM chat_sessions
                ORDER BY updated_at DESC, created_at DESC
                """
            ).fetchall()
        return [dict(row) for row in rows]

    def get_chat_messages(self, session_id: str) -> list[dict[str, Any]]:
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT role, content, created_at
                FROM chat_messages
                WHERE session_id = ?
                ORDER BY id
                """,
                (session_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def add_chat_message(self, session_id: str, role: str, content: str) -> None:
        if role not in {"user", "assistant"}:
            raise ValueError("Chat role must be 'user' or 'assistant'.")
        with self._connection() as connection:
            session = connection.execute(
                "SELECT title FROM chat_sessions WHERE session_id = ?",
                (session_id,),
            ).fetchone()
            if session is None:
                raise ValueError(f"Chat session does not exist: {session_id}")
            connection.execute(
                """
                INSERT INTO chat_messages (session_id, role, content)
                VALUES (?, ?, ?)
                """,
                (session_id, role, content),
            )
            title = session["title"]
            if role == "user" and title == "New chat":
                title = content.strip().replace("\n", " ")[:48] or "New chat"
            connection.execute(
                """
                UPDATE chat_sessions
                SET title = ?, updated_at = CURRENT_TIMESTAMP
                WHERE session_id = ?
                """,
                (title, session_id),
            )

    def add_manual_application(
        self,
        *,
        company: str,
        role: str,
        deadline: str,
        status: str,
        interview_date: str | None,
        saved: bool,
    ) -> str:
        message_id = f"manual:{uuid.uuid4()}"
        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO email_items (
                    message_id, subject, sender, received_at, category,
                    likely_application, selected, summary, company, role,
                    deadline, status, interview_date, saved
                ) VALUES (?, ?, ?, ?, 'manual', 1, 1, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    message_id,
                    f"Manually added: {role}",
                    "You",
                    date.today().isoformat(),
                    "Added manually by the user.",
                    company,
                    role,
                    deadline or "unknown",
                    status,
                    interview_date,
                    int(saved),
                ),
            )
        return message_id

    def seed_demo_data(self, today: date | None = None) -> int:
        """Insert five synthetic examples once; never writes to Supabase."""
        with self._connection() as connection:
            existing = connection.execute(
                "SELECT COUNT(*) FROM email_items WHERE message_id LIKE 'demo:%'"
            ).fetchone()[0]
            if existing:
                return 0

            current = today or date.today()
            demo_rows = [
                (
                    "demo:rejected",
                    "Application update: not selected",
                    "talent@example.test",
                    (current - timedelta(days=2)).isoformat(),
                    "application_update",
                    1,
                    1,
                    "The company reviewed the application and sent a rejection.",
                    "Northstar Analytics",
                    "Data Analyst Intern",
                    "unknown",
                    "rejected",
                    None,
                    1,
                ),
                (
                    "demo:shortlisted",
                    "Shortlisted — round two",
                    "recruiting@example.test",
                    (current - timedelta(days=1)).isoformat(),
                    "application_update",
                    1,
                    1,
                    "The application was shortlisted and the candidate was invited "
                    "to round two.",
                    "BrightPath",
                    "Software Engineering Intern",
                    (current + timedelta(days=8)).isoformat(),
                    "shortlisted",
                    None,
                    1,
                ),
                (
                    "demo:interview",
                    "Interview scheduled",
                    "careers@example.test",
                    current.isoformat(),
                    "application_update",
                    1,
                    1,
                    "The recruiter scheduled an interview for the application.",
                    "CloudHarbor",
                    "Product Analyst",
                    (current + timedelta(days=10)).isoformat(),
                    "interview",
                    (current + timedelta(days=4)).isoformat(),
                    1,
                ),
                (
                    "demo:job-listing",
                    "Junior Python Developer opening",
                    "jobs@example.test",
                    current.isoformat(),
                    "job_listing",
                    1,
                    0,
                    "A new junior Python developer position is open. Review it "
                    "before adding it to the application tracker.",
                    "Maple Systems",
                    "Junior Python Developer",
                    "unknown",
                    None,
                    None,
                    0,
                ),
                (
                    "demo:digest",
                    "Weekly technology internship roundup",
                    "digest@example.test",
                    current.isoformat(),
                    "recruiting_newsletter",
                    0,
                    0,
                    "A weekly digest contains several internship listings; it is "
                    "not a single personal application.",
                    "",
                    "",
                    "unknown",
                    None,
                    None,
                    0,
                ),
            ]
            connection.executemany(
                """
                INSERT INTO email_items (
                    message_id, subject, sender, received_at, category,
                    likely_application, selected, summary, company, role,
                    deadline, status, interview_date, saved
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                demo_rows,
            )
            connection.execute(
                "INSERT INTO scan_runs (found, added, failed) VALUES (5, 5, 0)"
            )
        return len(demo_rows)

    def contains(self, message_id: str) -> bool:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT 1 FROM email_items WHERE message_id = ?",
                (message_id,),
            ).fetchone()
        return row is not None

    def add_analysis(
        self,
        message_id: str,
        message: InboxMessage,
        analysis: EmailAnalysis,
    ) -> bool:
        application = analysis.application
        with self._connection() as connection:
            cursor = connection.execute(
                """
                INSERT OR IGNORE INTO email_items (
                    message_id, subject, sender, received_at, category,
                    likely_application, selected, summary, company, role,
                    deadline, status, interview_date
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    message_id,
                    message.subject,
                    message.sender,
                    message.received_at,
                    analysis.category,
                    int(analysis.likely_application),
                    int(analysis.likely_application),
                    analysis.summary[:1000],
                    application.company if application else "",
                    application.role if application else "",
                    application.deadline if application else "unknown",
                    application.status if application else None,
                    analysis.interview_date,
                ),
            )
        return cursor.rowcount == 1

    def list_emails(self, limit: int = 200) -> list[dict[str, Any]]:
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT * FROM email_items
                ORDER BY scanned_at DESC, received_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]

    def update_review(
        self,
        message_id: str,
        *,
        selected: bool,
        company: str,
        role: str,
        deadline: str,
        status: str | None,
        interview_date: str | None,
    ) -> None:
        with self._connection() as connection:
            connection.execute(
                """
                UPDATE email_items
                SET selected = ?, company = ?, role = ?, deadline = ?,
                    status = ?, interview_date = ?
                WHERE message_id = ?
                """,
                (
                    int(selected),
                    company,
                    role,
                    deadline or "unknown",
                    status or None,
                    interview_date or None,
                    message_id,
                ),
            )

    def mark_saved(self, message_id: str) -> None:
        with self._connection() as connection:
            connection.execute(
                "UPDATE email_items SET saved = 1 WHERE message_id = ?",
                (message_id,),
            )

    def record_scan(
        self,
        *,
        found: int,
        added: int,
        failed: int,
        error: str = "",
    ) -> None:
        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO scan_runs (found, added, failed, error)
                VALUES (?, ?, ?, ?)
                """,
                (found, added, failed, error[:250]),
            )

    def latest_scan(self) -> dict[str, Any] | None:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT * FROM scan_runs ORDER BY id DESC LIMIT 1"
            ).fetchone()
        return dict(row) if row else None
