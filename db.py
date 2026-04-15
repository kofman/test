"""SQLite-backed company registry for the prospecting agent."""
import os
import sqlite3
from dataclasses import dataclass
from typing import Optional

DB_PATH = os.environ.get("DB_PATH", "companies.db")


@dataclass
class Company:
    name: str
    website: Optional[str] = None
    description: Optional[str] = None
    why_prospect: Optional[str] = None
    industry: Optional[str] = None
    size_estimate: Optional[str] = None
    source_url: Optional[str] = None


def _get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create tables and indexes if they don't exist."""
    with _get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS companies (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                name          TEXT    NOT NULL,
                website       TEXT,
                description   TEXT,
                why_prospect  TEXT,
                industry      TEXT,
                size_estimate TEXT,
                source_url    TEXT,
                discovered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        # Case-insensitive uniqueness on company name
        conn.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_company_name "
            "ON companies (LOWER(name))"
        )
        conn.commit()


def register_company(c: Company) -> tuple[bool, str]:
    """Insert a company. Returns (success, message)."""
    try:
        with _get_db() as conn:
            cur = conn.execute(
                "INSERT INTO companies "
                "(name, website, description, why_prospect, "
                " industry, size_estimate, source_url) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    c.name, c.website, c.description, c.why_prospect,
                    c.industry, c.size_estimate, c.source_url,
                ),
            )
            conn.commit()
            return True, f"Registered '{c.name}' (id={cur.lastrowid})"
    except sqlite3.IntegrityError:
        return False, f"'{c.name}' is already in the registry"


def company_exists(name: str) -> bool:
    with _get_db() as conn:
        return (
            conn.execute(
                "SELECT 1 FROM companies WHERE LOWER(name) = LOWER(?)", (name,)
            ).fetchone()
            is not None
        )


def list_companies(limit: int = 50) -> list[dict]:
    with _get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM companies ORDER BY discovered_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]


def get_count() -> int:
    with _get_db() as conn:
        return conn.execute("SELECT COUNT(*) FROM companies").fetchone()[0]
