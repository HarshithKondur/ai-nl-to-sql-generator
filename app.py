"""
app.py — Streamlit UI for the AI Natural-Language-to-SQL Generator.
"""

import re
import sqlite3

import pandas as pd
import streamlit as st

from database import create_and_seed_database, get_schema, run_query
from claude_client import generate_sql

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AI NL-to-SQL Generator",
    page_icon="🤖",
    layout="wide",
)

# ── Custom CSS ─────────────────────────────────────────────────────────────────
st.markdown(
    """
    <style>
    /* ---- Global theme ---- */
    :root {
        --primary:     #6C63FF;
        --primary-dark:#4B44CC;
        --surface:     #1E1E2E;
        --card:        #2A2A3D;
        --border:      #3A3A52;
        --text:        #E0E0F0;
        --muted:       #9090A8;
        --accent:      #00D4AA;
    }

    html, body, [data-testid="stAppViewContainer"] {
        background: #13131f !important;
        color: var(--text) !important;
        font-family: 'Inter', 'Segoe UI', sans-serif !important;
    }

    /* ---- Hero header ---- */
    .hero {
        background: linear-gradient(135deg, #6C63FF 0%, #a855f7 50%, #00D4AA 100%);
        border-radius: 16px;
        padding: 2.2rem 2.5rem;
        margin-bottom: 1.8rem;
        box-shadow: 0 8px 32px rgba(108, 99, 255, 0.35);
    }
    .hero h1 {
        font-size: 2rem;
        font-weight: 800;
        color: #fff !important;
        margin: 0 0 0.4rem;
        letter-spacing: -0.5px;
    }
    .hero p {
        color: rgba(255,255,255,0.85);
        font-size: 1.05rem;
        margin: 0;
    }

    /* ---- Cards ---- */
    .card {
        background: var(--card);
        border: 1px solid var(--border);
        border-radius: 12px;
        padding: 1.4rem 1.6rem;
        margin-bottom: 1.2rem;
        box-shadow: 0 4px 16px rgba(0,0,0,0.25);
    }
    .card-title {
        font-size: 0.78rem;
        font-weight: 700;
        letter-spacing: 1.2px;
        text-transform: uppercase;
        color: var(--primary);
        margin-bottom: 0.6rem;
    }

    /* ---- SQL code block ---- */
    .sql-block {
        background: #0d0d1a;
        border: 1px solid var(--primary);
        border-radius: 10px;
        padding: 1rem 1.2rem;
        font-family: 'Fira Code', 'Courier New', monospace;
        font-size: 0.9rem;
        color: #a9d1ff;
        white-space: pre-wrap;
        word-break: break-word;
        box-shadow: 0 0 20px rgba(108,99,255,0.15);
    }

    /* ---- Sidebar ---- */
    [data-testid="stSidebar"] {
        background: var(--surface) !important;
        border-right: 1px solid var(--border);
    }
    [data-testid="stSidebar"] .stMarkdown p,
    [data-testid="stSidebar"] .stMarkdown li {
        color: var(--text) !important;
        font-size: 0.87rem;
    }

    /* ---- Inputs ---- */
    .stTextArea textarea,
    .stTextInput input {
        background: var(--card) !important;
        border: 1px solid var(--border) !important;
        border-radius: 10px !important;
        color: var(--text) !important;
        font-size: 0.95rem !important;
    }
    .stTextArea textarea:focus,
    .stTextInput input:focus {
        border-color: var(--primary) !important;
        box-shadow: 0 0 0 3px rgba(108,99,255,0.2) !important;
    }

    /* ---- Button ---- */
    .stButton > button {
        background: linear-gradient(135deg, var(--primary), var(--primary-dark)) !important;
        color: #fff !important;
        border: none !important;
        border-radius: 10px !important;
        padding: 0.6rem 2rem !important;
        font-weight: 700 !important;
        font-size: 1rem !important;
        letter-spacing: 0.3px !important;
        transition: all 0.2s ease !important;
        box-shadow: 0 4px 14px rgba(108,99,255,0.4) !important;
    }
    .stButton > button:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 6px 20px rgba(108,99,255,0.55) !important;
    }
    .stButton > button:active {
        transform: translateY(0) !important;
    }

    /* ---- Dataframe ---- */
    [data-testid="stDataFrame"] {
        border-radius: 10px;
        overflow: hidden;
        border: 1px solid var(--border);
    }

    /* ---- Divider ---- */
    hr { border-color: var(--border) !important; }

    /* ---- Example chips ---- */
    .chip {
        display: inline-block;
        background: var(--card);
        border: 1px solid var(--border);
        border-radius: 20px;
        padding: 0.25rem 0.7rem;
        font-size: 0.78rem;
        color: var(--muted);
        margin: 0.2rem 0.25rem 0.2rem 0;
        cursor: default;
    }

    /* ---- Status badges ---- */
    .badge-success {
        background: rgba(0, 212, 170, 0.15);
        border: 1px solid #00D4AA;
        color: #00D4AA;
        padding: 0.25rem 0.65rem;
        border-radius: 20px;
        font-size: 0.78rem;
        font-weight: 600;
        display: inline-block;
        margin-bottom: 0.6rem;
    }
    .badge-error {
        background: rgba(255, 80, 80, 0.15);
        border: 1px solid #FF5050;
        color: #FF5050;
        padding: 0.25rem 0.65rem;
        border-radius: 20px;
        font-size: 0.78rem;
        font-weight: 600;
        display: inline-block;
        margin-bottom: 0.6rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ── CSV helper functions ────────────────────────────────────────────────────────

def _pandas_dtype_to_sql(dtype) -> str:
    """Map a pandas dtype to a SQL type string."""
    s = str(dtype)
    if "int" in s:
        return "INTEGER"
    if "float" in s:
        return "REAL"
    if "datetime" in s:
        return "DATE"
    if "bool" in s:
        return "BOOLEAN"
    return "TEXT"


def _sanitize_table_name(filename: str) -> str:
    """Convert a filename into a valid SQLite table name."""
    name = filename.rsplit(".", 1)[0]
    name = re.sub(r"[^a-zA-Z0-9_]", "_", name)
    if name and name[0].isdigit():
        name = "t_" + name
    return name.lower() or "uploaded_data"


def _get_csv_schema(df: pd.DataFrame, table_name: str) -> dict:
    """Build a schema dict from a DataFrame (same shape as get_schema())."""
    return {
        table_name: [
            {"name": col, "type": _pandas_dtype_to_sql(df[col].dtype)}
            for col in df.columns
        ]
    }


def _run_csv_query(sql: str, df: pd.DataFrame, table_name: str) -> tuple[list[str], list[tuple]]:
    """Load df into an in-memory SQLite DB and execute sql."""
    conn = sqlite3.connect(":memory:")
    df.to_sql(table_name, conn, if_exists="replace", index=False)
    cursor = conn.cursor()
    cursor.execute(sql)
    columns = [desc[0] for desc in cursor.description]
    rows = cursor.fetchall()
    conn.close()
    return columns, rows


# ── Bootstrap sample DB ────────────────────────────────────────────────────────
create_and_seed_database()

# ── Session state init ─────────────────────────────────────────────────────────
if "csv_df" not in st.session_state:
    st.session_state.csv_df = None
if "csv_table_name" not in st.session_state:
    st.session_state.csv_table_name = None

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ Data Source")
    db_mode = st.radio(
        "data_source",
        options=["Use Sample Database", "Upload Your Own CSV"],
        index=0,
        label_visibility="collapsed",
    )
    st.markdown("---")

    if db_mode == "Use Sample Database":
        schema = get_schema()
        st.markdown("## 🗄️ Database Schema")
        for table, columns in schema.items():
            with st.expander(f"📋 **{table}**", expanded=True):
                for col in columns:
                    icon = "🔑" if col["name"].endswith("_id") else "📌"
                    st.markdown(f"{icon} `{col['name']}` — *{col['type']}*")

        st.markdown("---")
        st.markdown("### 💡 Sample Questions")
        samples = [
            "What are the top 5 states by total claim amount?",
            "How many fraud claims are there per category?",
            "Show average claim amount by policy type.",
            "List customers who filed more than 3 claims.",
            "What is the monthly claim trend in 2023?",
            "Which state has the highest fraud rate?",
        ]
        for s in samples:
            st.markdown(f"• {s}")

    else:  # Upload Your Own CSV
        st.markdown("## 📂 Upload CSV")
        uploaded_file = st.file_uploader(
            "Choose a CSV file",
            type=["csv"],
            label_visibility="collapsed",
        )

        if uploaded_file is not None:
            df_upload = pd.read_csv(uploaded_file)
            tname = _sanitize_table_name(uploaded_file.name)
            st.session_state.csv_df = df_upload
            st.session_state.csv_table_name = tname
            st.success(f"✅ Loaded **{uploaded_file.name}** ({len(df_upload):,} rows, {len(df_upload.columns)} columns)")

        if st.session_state.csv_df is not None:
            csv_df = st.session_state.csv_df
            csv_table = st.session_state.csv_table_name
            schema = _get_csv_schema(csv_df, csv_table)

            st.markdown("---")
            st.markdown("## 🗄️ CSV Schema")
            with st.expander(f"📋 **{csv_table}**", expanded=True):
                for col in schema[csv_table]:
                    st.markdown(f"📌 `{col['name']}` — *{col['type']}*")

            st.markdown("---")
            st.markdown("### 💡 Try asking:")
            st.markdown(f"• How many rows are in {csv_table}?")
            st.markdown(f"• Show the first 10 rows.")
            st.markdown(f"• What are the distinct values in each column?")
            st.markdown(f"• What is the average of each numeric column?")
        else:
            st.info("Upload a CSV file to get started.")
            schema = {}

# ── Main content ───────────────────────────────────────────────────────────────
st.markdown(
    """
    <div class="hero">
      <h1>🤖 AI NL-to-SQL Generator</h1>
      <p>Ask business questions in plain English — Claude generates the SQL and runs it for you.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ── Input area ─────────────────────────────────────────────────────────────────
st.markdown('<div class="card"><div class="card-title">Your Question</div>', unsafe_allow_html=True)

# Adjust placeholder based on active mode
if db_mode == "Upload Your Own CSV" and st.session_state.csv_df is not None:
    placeholder_text = f"e.g. How many rows are in the data? Show me the top 10 by first column."
elif db_mode == "Upload Your Own CSV":
    placeholder_text = "Upload a CSV file first, then ask a question about it."
else:
    placeholder_text = "e.g. What are the top 5 states by total claim amount?"

question = st.text_area(
    label="question_input",
    label_visibility="collapsed",
    placeholder=placeholder_text,
    height=100,
    key="question",
)

col_btn, col_space = st.columns([1, 5])
with col_btn:
    run = st.button("✨ Generate SQL", use_container_width=True)

st.markdown("</div>", unsafe_allow_html=True)

# ── Generation & execution ─────────────────────────────────────────────────────
if run:
    # Guard: CSV mode requires an uploaded file
    if db_mode == "Upload Your Own CSV" and st.session_state.csv_df is None:
        st.warning("⚠️ Please upload a CSV file before asking a question.")
    elif not question.strip():
        st.warning("⚠️ Please enter a question before clicking Generate SQL.")
    else:
        # Resolve active schema and query runner
        if db_mode == "Upload Your Own CSV":
            active_schema = _get_csv_schema(
                st.session_state.csv_df,
                st.session_state.csv_table_name,
            )
            def execute_query(sql):
                return _run_csv_query(sql, st.session_state.csv_df, st.session_state.csv_table_name)
        else:
            active_schema = get_schema()
            execute_query = run_query

        # Step 1 — Generate SQL
        with st.spinner("🧠 Claude is thinking..."):
            try:
                sql_query = generate_sql(question, active_schema)
                gen_ok = True
            except EnvironmentError as e:
                st.error(f"**Configuration error:** {e}")
                gen_ok = False
            except Exception as e:
                st.error(f"**Claude API error:** {e}")
                gen_ok = False

        if gen_ok:
            # ── SQL Display ────────────────────────────────────────────────────
            st.markdown(
                '<div class="card">'
                '<div class="card-title">Generated SQL Query</div>',
                unsafe_allow_html=True,
            )
            st.markdown(
                f'<span class="badge-success">✓ SQL generated by Claude (claude-sonnet-4-6)</span>',
                unsafe_allow_html=True,
            )
            st.markdown(
                f'<div class="sql-block">{sql_query}</div>',
                unsafe_allow_html=True,
            )
            with st.expander("📋 Copy SQL"):
                st.code(sql_query, language="sql")
            st.markdown("</div>", unsafe_allow_html=True)

            # Step 2 — Execute SQL
            with st.spinner("⚡ Running query against the database..."):
                try:
                    columns, rows = execute_query(sql_query)
                    exec_ok = True
                except sqlite3.Error as e:
                    st.markdown(
                        '<div class="card">'
                        '<div class="card-title">Query Results</div>',
                        unsafe_allow_html=True,
                    )
                    st.markdown(
                        '<span class="badge-error">✗ SQL execution error</span>',
                        unsafe_allow_html=True,
                    )
                    st.error(str(e))
                    st.markdown("</div>", unsafe_allow_html=True)
                    exec_ok = False

            if exec_ok:
                # ── Results Display ────────────────────────────────────────────
                st.markdown(
                    '<div class="card">'
                    '<div class="card-title">Query Results</div>',
                    unsafe_allow_html=True,
                )
                if not rows:
                    st.info("ℹ️ The query executed successfully but returned no rows.")
                else:
                    df = pd.DataFrame(rows, columns=columns)
                    st.markdown(
                        f'<span class="badge-success">✓ {len(df)} row(s) returned</span>',
                        unsafe_allow_html=True,
                    )
                    st.dataframe(df, use_container_width=True, hide_index=True)

                    csv_data = df.to_csv(index=False).encode("utf-8")
                    st.download_button(
                        label="⬇️ Download as CSV",
                        data=csv_data,
                        file_name="query_results.csv",
                        mime="text/csv",
                    )

                st.markdown("</div>", unsafe_allow_html=True)

# ── Footer ──────────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(
    "<p style='text-align:center; color:#585870; font-size:0.8rem;'>"
    "Powered by <strong>Claude claude-sonnet-4-6</strong> · Built with <strong>Streamlit</strong> · "
    "Database: <strong>SQLite</strong>"
    "</p>",
    unsafe_allow_html=True,
)
