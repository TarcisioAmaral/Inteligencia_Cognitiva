"""
Checkpoint Store — DeepSearch V2
Persiste o progresso de jobs longos em SQLite (aiosqlite).
Permite resume após interrupções.
"""

import asyncio
import json
import os
import sqlite3
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


DB_PATH = os.getenv("CHECKPOINT_DB", "deepsearch_jobs.db")
CHECKPOINT_INTERVAL = int(os.getenv("CHECKPOINT_INTERVAL", "10"))


@dataclass
class JobCheckpoint:
    job_id: str
    person_name: str
    status: str  # pending | running | completed | failed
    sources: List[str] = field(default_factory=list)
    items_found: int = 0
    items_processed: int = 0
    failed_sources: List[str] = field(default_factory=list)
    resume_token: Optional[str] = None
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    error: Optional[str] = None


class CheckpointStore:
    """
    SQLite-based checkpoint store for long-running DeepSearch jobs.
    Synchronous implementation (use in thread or with run_in_executor).
    """

    def __init__(self, db_path: str = None):
        self.db_path = db_path or DB_PATH
        self._init_db()

    def _init_db(self):
        """Initialize database schema."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS jobs (
                    job_id TEXT PRIMARY KEY,
                    person_name TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    sources TEXT NOT NULL DEFAULT '[]',
                    items_found INTEGER DEFAULT 0,
                    items_processed INTEGER DEFAULT 0,
                    failed_sources TEXT DEFAULT '[]',
                    resume_token TEXT,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL,
                    error TEXT
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS job_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    job_id TEXT NOT NULL,
                    source TEXT NOT NULL,
                    title TEXT,
                    url TEXT,
                    content_type TEXT,
                    quality_score REAL DEFAULT 0,
                    created_at REAL NOT NULL,
                    FOREIGN KEY (job_id) REFERENCES jobs(job_id)
                )
            """)
            conn.commit()

    # ─── Job lifecycle ────────────────────────────────────────────────────────

    def create_job(self, job_id: str, person_name: str, sources: List[str]) -> JobCheckpoint:
        """Create a new job checkpoint."""
        job = JobCheckpoint(
            job_id=job_id,
            person_name=person_name,
            status="pending",
            sources=sources,
        )
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO jobs (job_id, person_name, status, sources, items_found,
                                  items_processed, failed_sources, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                job.job_id, job.person_name, job.status,
                json.dumps(job.sources), job.items_found, job.items_processed,
                json.dumps(job.failed_sources), job.created_at, job.updated_at
            ))
            conn.commit()
        return job

    def update_job(self, job_id: str, **kwargs):
        """Update job fields."""
        kwargs["updated_at"] = time.time()
        # Serialize list fields
        for key in ("sources", "failed_sources"):
            if key in kwargs and isinstance(kwargs[key], list):
                kwargs[key] = json.dumps(kwargs[key])

        fields = ", ".join(f"{k} = ?" for k in kwargs)
        values = list(kwargs.values()) + [job_id]

        with sqlite3.connect(self.db_path) as conn:
            conn.execute(f"UPDATE jobs SET {fields} WHERE job_id = ?", values)
            conn.commit()

    def get_job(self, job_id: str) -> Optional[JobCheckpoint]:
        """Retrieve a job checkpoint."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute("SELECT * FROM jobs WHERE job_id = ?", (job_id,)).fetchone()
            if not row:
                return None
            return JobCheckpoint(
                job_id=row["job_id"],
                person_name=row["person_name"],
                status=row["status"],
                sources=json.loads(row["sources"] or "[]"),
                items_found=row["items_found"],
                items_processed=row["items_processed"],
                failed_sources=json.loads(row["failed_sources"] or "[]"),
                resume_token=row["resume_token"],
                created_at=row["created_at"],
                updated_at=row["updated_at"],
                error=row["error"],
            )

    def mark_running(self, job_id: str):
        self.update_job(job_id, status="running")

    def mark_completed(self, job_id: str, items_found: int):
        self.update_job(job_id, status="completed", items_found=items_found)

    def mark_failed(self, job_id: str, error: str):
        self.update_job(job_id, status="failed", error=error)

    def mark_source_failed(self, job_id: str, source: str):
        """Add a source to failed_sources list."""
        job = self.get_job(job_id)
        if job:
            failed = job.failed_sources
            if source not in failed:
                failed.append(source)
            self.update_job(job_id, failed_sources=failed)

    def increment_items(self, job_id: str, count: int = 1):
        """Increment items_processed counter."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "UPDATE jobs SET items_processed = items_processed + ?, updated_at = ? WHERE job_id = ?",
                (count, time.time(), job_id)
            )
            conn.commit()

    # ─── Singleton ────────────────────────────────────────────────────────────


_checkpoint_store: Optional[CheckpointStore] = None


def get_checkpoint_store() -> CheckpointStore:
    global _checkpoint_store
    if _checkpoint_store is None:
        _checkpoint_store = CheckpointStore()
    return _checkpoint_store
