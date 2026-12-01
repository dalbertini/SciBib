# -*- coding: utf-8 -*-
"""Gestion de la base SQLite du catalogue et des prêts."""
import os
import sqlite3
from datetime import date, timedelta

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       os.environ.get("DB_PATH_NAME", "library.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    authors TEXT DEFAULT '',
    publisher TEXT DEFAULT '',
    year TEXT,
    isbn10 TEXT,
    isbn13 TEXT,
    doi TEXT,
    cover_url TEXT,
    office TEXT NOT NULL,            -- bureau où se trouve le livre
    owner TEXT DEFAULT '',          -- laboratoire propriétaire
    category TEXT DEFAULT '',
    notes TEXT DEFAULT '',
    created_at TEXT DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS loans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    borrower_name TEXT NOT NULL,
    borrower_email TEXT NOT NULL,
    loan_date TEXT NOT NULL DEFAULT (date('now')),
    due_date TEXT NOT NULL,
    returned_date TEXT,
    reminders_sent INTEGER DEFAULT 0
);
"""


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db()
    conn.executescript(SCHEMA)
    # Migrations légères (bases créées avant l'ajout d'une colonne)
    cols = [r["name"] for r in conn.execute("PRAGMA table_info(loans)")]
    if "last_reminder_date" not in cols:
        conn.execute("ALTER TABLE loans ADD COLUMN last_reminder_date TEXT")
    conn.commit()
    conn.close()


def add_book(**kw) -> int:
    conn = get_db()
    cur = conn.execute(
        """INSERT INTO books
           (title, authors, publisher, year, isbn10, isbn13, doi, cover_url,
            office, owner, category, notes)
           VALUES (:title, :authors, :publisher, :year, :isbn10, :isbn13, :doi,
                   :cover_url, :office, :owner, :category, :notes)""",
        {k: kw.get(k) for k in (
            "title", "authors", "publisher", "year", "isbn10", "isbn13", "doi",
            "cover_url", "office", "owner", "category", "notes")},
    )
    conn.commit()
    bid = cur.lastrowid
    conn.close()
    return bid


def update_book(book_id: int, **kw):
    fields = [k for k in kw if k in (
        "title", "authors", "publisher", "year", "isbn10", "isbn13", "doi",
        "cover_url", "office", "owner", "category", "notes")]
    if not fields:
        return
    sets = ", ".join(f"{f} = :{f}" for f in fields)
    kw["id"] = book_id
    conn = get_db()
    conn.execute(f"UPDATE books SET {sets} WHERE id = :id", kw)
    conn.commit()
    conn.close()


def delete_book(book_id: int):
    conn = get_db()
    conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
    conn.commit()
    conn.close()


def get_book(book_id: int):
    conn = get_db()
    row = conn.execute(
        "SELECT b.*, "
        "  (SELECT COUNT(*) FROM loans l WHERE l.book_id = b.id AND l.returned_date IS NULL) AS active_loans "
        "FROM books b WHERE b.id = ?", (book_id,)).fetchone()
    conn.close()
    return row


def search_books(q: str = "", office: str = ""):
    sql = ("SELECT b.*, "
           "(SELECT COUNT(*) FROM loans l WHERE l.book_id = b.id AND l.returned_date IS NULL) AS active_loans "
           "FROM books b WHERE 1=1")
    params = []
    if q:
        like = f"%{q}%"
        sql += " AND (b.title LIKE ? OR b.authors LIKE ? OR b.publisher LIKE ? OR b.isbn10 LIKE ? OR b.isbn13 LIKE ? OR b.doi LIKE ?)"
        params += [like] * 6
    if office:
        sql += " AND b.office = ?"
        params.append(office)
    sql += " ORDER BY b.title COLLATE NOCASE"
    conn = get_db()
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return rows


def list_offices():
    conn = get_db()
    rows = conn.execute("SELECT DISTINCT office FROM books ORDER BY office COLLATE NOCASE").fetchall()
    conn.close()
    return [r["office"] for r in rows]


# ---- Prêts ---------------------------------------------------------------

def create_loan(book_id: int, name: str, email: str, days: int = 30) -> int:
    due = (date.today() + timedelta(days=days)).isoformat()
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO loans (book_id, borrower_name, borrower_email, due_date) VALUES (?, ?, ?, ?)",
        (book_id, name, email, due))
    conn.commit()
    lid = cur.lastrowid
    conn.close()
    return lid


def return_loan(loan_id: int):
    conn = get_db()
    conn.execute("UPDATE loans SET returned_date = date('now') WHERE id = ?", (loan_id,))
    conn.commit()
    conn.close()


def active_loans():
    conn = get_db()
    rows = conn.execute(
        """SELECT l.*, b.title, b.authors, b.office
           FROM loans l JOIN books b ON b.id = l.book_id
           WHERE l.returned_date IS NULL
           ORDER BY l.due_date""").fetchall()
    conn.close()
    return rows


def loan_history(book_id: int = None):
    conn = get_db()
    if book_id:
        rows = conn.execute(
            "SELECT l.*, b.title FROM loans l JOIN books b ON b.id = l.book_id "
            "WHERE l.book_id = ? ORDER BY l.loan_date DESC, l.id DESC", (book_id,)).fetchall()
    else:
        rows = conn.execute(
            "SELECT l.*, b.title FROM loans l JOIN books b ON b.id = l.book_id "
            "ORDER BY l.loan_date DESC, l.id DESC").fetchall()
    conn.close()
    return rows


def loans_due_soon(soon_days: int = 7, include_reminded_today: bool = False):
    """Prêts non rendus à échéance dans <= soon_days jours.

    Par défaut, exclut les prêts déjà rappelés aujourd'hui (garde anti-doublon).
    """
    conn = get_db()
    sql = ("""SELECT l.*, b.title, b.authors, b.office
           FROM loans l JOIN books b ON b.id = l.book_id
           WHERE l.returned_date IS NULL
             AND date(l.due_date) <= date('now', ?)""")
    params = [f"+{soon_days} days"]
    if not include_reminded_today:
        sql += " AND (l.last_reminder_date IS NULL OR l.last_reminder_date < date('now'))"
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return rows


def mark_reminded(loan_id: int):
    """Enregistre l'envoi du rappel du jour pour ce prêt."""
    conn = get_db()
    conn.execute("UPDATE loans SET reminders_sent = reminders_sent + 1, "
                 "last_reminder_date = date('now') WHERE id = ?", (loan_id,))
    conn.commit()
    conn.close()
