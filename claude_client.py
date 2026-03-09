"""
claude_client.py — Sends the user's NL question + DB schema to Claude
and retrieves a raw SQL query.
"""

import os
import re
import anthropic

MODEL = "claude-sonnet-4-6"


def _build_schema_text(schema: dict) -> str:
    """Convert the schema dict into a human-readable SQL-style description."""
    lines = []
    for table, columns in schema.items():
        col_defs = ", ".join(f"{c['name']} ({c['type']})" for c in columns)
        lines.append(f"  Table `{table}`: {col_defs}")
    return "\n".join(lines)


def generate_sql(question: str, schema: dict) -> str:
    """
    Call Claude to turn a plain-English question into a SQLite SQL query.

    Returns the raw SQL string (no markdown fences).
    Raises anthropic.APIError on API failures.
    """
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "ANTHROPIC_API_KEY environment variable is not set. "
            "Please export it before running the app."
        )

    client = anthropic.Anthropic(api_key=api_key)

    schema_text = _build_schema_text(schema)

    system_prompt = (
        "You are an expert SQL assistant. "
        "Given a database schema and a business question written in plain English, "
        "generate a single, correct SQLite SQL query that answers the question. "
        "Rules:\n"
        "- Return ONLY the SQL query, with no explanation, no markdown code fences, "
        "and no extra text.\n"
        "- Use standard SQLite syntax.\n"
        "- Always use table aliases when joining tables.\n"
        "- Limit results to 500 rows unless the user asks for all records.\n"
        "- If the question is ambiguous, make a reasonable assumption and write the query."
    )

    user_message = (
        f"Database schema:\n{schema_text}\n\n"
        f"Business question: {question}"
    )

    response = client.messages.create(
        model=MODEL,
        max_tokens=1024,
        system=system_prompt,
        messages=[{"role": "user", "content": user_message}],
    )

    raw = response.content[0].text.strip()

    # Strip markdown fences if Claude wrapped the query anyway
    raw = re.sub(r"^```(?:sql)?\s*", "", raw, flags=re.IGNORECASE)
    raw = re.sub(r"\s*```$", "", raw)

    return raw.strip()
