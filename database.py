"""
database.py — Sets up the sample SQLite database with claims and customers tables.
"""

import sqlite3
import random
from datetime import datetime, timedelta

DB_PATH = "insurance.db"

STATES = ["CA", "TX", "FL", "NY", "IL", "PA", "OH", "GA", "NC", "MI"]
CATEGORIES = ["Auto", "Health", "Home", "Life", "Travel"]
POLICY_TYPES = ["Basic", "Standard", "Premium"]
GENDERS = ["Male", "Female"]
FIRST_NAMES = [
    "James", "Mary", "John", "Patricia", "Robert", "Jennifer", "Michael",
    "Linda", "William", "Barbara", "David", "Susan", "Richard", "Jessica",
    "Joseph", "Sarah", "Thomas", "Karen", "Charles", "Lisa",
]
LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Jones", "Brown", "Davis", "Miller",
    "Wilson", "Moore", "Taylor", "Anderson", "Thomas", "Jackson", "White",
    "Harris", "Martin", "Thompson", "Garcia", "Martinez", "Robinson",
]


def get_connection() -> sqlite3.Connection:
    """Return a connection to the SQLite database."""
    return sqlite3.connect(DB_PATH)


def create_and_seed_database() -> None:
    """Create tables and insert sample data if not already present."""
    conn = get_connection()
    cursor = conn.cursor()

    # ── Create tables ──────────────────────────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            customer_id  INTEGER PRIMARY KEY,
            name         TEXT    NOT NULL,
            age          INTEGER NOT NULL,
            gender       TEXT    NOT NULL,
            state        TEXT    NOT NULL,
            policy_type  TEXT    NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS claims (
            claim_id     INTEGER PRIMARY KEY,
            customer_id  INTEGER NOT NULL,
            state        TEXT    NOT NULL,
            claim_amount REAL    NOT NULL,
            claim_date   TEXT    NOT NULL,
            category     TEXT    NOT NULL,
            fraud_flag   INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
        )
    """)

    # ── Seed only if empty ─────────────────────────────────────────────────────
    if cursor.execute("SELECT COUNT(*) FROM customers").fetchone()[0] == 0:
        random.seed(42)

        # Insert 200 customers
        customers = []
        for cid in range(1, 201):
            name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
            age = random.randint(18, 75)
            gender = random.choice(GENDERS)
            state = random.choice(STATES)
            policy_type = random.choice(POLICY_TYPES)
            customers.append((cid, name, age, gender, state, policy_type))

        cursor.executemany(
            "INSERT INTO customers VALUES (?, ?, ?, ?, ?, ?)", customers
        )

        # Insert 500 claims
        base_date = datetime(2023, 1, 1)
        claims = []
        for clid in range(1, 501):
            cid = random.randint(1, 200)
            state = random.choice(STATES)
            amount = round(random.uniform(500, 50_000), 2)
            days_offset = random.randint(0, 729)
            claim_date = (base_date + timedelta(days=days_offset)).strftime("%Y-%m-%d")
            category = random.choice(CATEGORIES)
            fraud_flag = 1 if random.random() < 0.12 else 0
            claims.append((clid, cid, state, amount, claim_date, category, fraud_flag))

        cursor.executemany(
            "INSERT INTO claims VALUES (?, ?, ?, ?, ?, ?, ?)", claims
        )

        conn.commit()

    conn.close()


def get_schema() -> dict:
    """Return a dict mapping table name → list of column dicts."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
    tables = [row[0] for row in cursor.fetchall()]

    schema: dict = {}
    for table in tables:
        cursor.execute(f"PRAGMA table_info({table})")
        columns = [
            {"name": col[1], "type": col[2]} for col in cursor.fetchall()
        ]
        schema[table] = columns

    conn.close()
    return schema


def run_query(sql: str) -> tuple[list[str], list[tuple]]:
    """
    Execute a SELECT query and return (column_names, rows).
    Raises on error so the caller can surface it to the user.
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(sql)
    columns = [desc[0] for desc in cursor.description]
    rows = cursor.fetchall()
    conn.close()
    return columns, rows
