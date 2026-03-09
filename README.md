# 🤖 AI NL-to-SQL Generator

A Streamlit web app that lets you ask business questions in plain English and instantly get SQL queries — powered by **Claude claude-sonnet-4-6** — executed against a real SQLite database.

---

## ✨ Features

| Feature | Details |
|---|---|
| 🗄️ Sample database | Two tables: `claims` (500 rows) and `customers` (200 rows) |
| 📋 Schema browser | Sidebar shows all tables and columns at a glance |
| 🧠 AI SQL generation | Claude claude-sonnet-4-6 translates plain English → SQL |
| ⚡ Live query execution | Results rendered as an interactive table |
| ⬇️ CSV export | One-click download of query results |

---

## 🗂️ Project Structure

```
ai-nl-to-sql-generator/
├── app.py              # Streamlit UI
├── database.py         # SQLite setup & query runner
├── claude_client.py    # Claude API integration
├── requirements.txt    # Python dependencies
└── README.md
```

---

## 🚀 Quick Start

### 1. Clone / enter the project directory

```bash
cd ai-nl-to-sql-generator
```

### 2. Create and activate a virtual environment (recommended)

```bash
python3 -m venv .venv
source .venv/bin/activate   # macOS / Linux
# .venv\Scripts\activate    # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set your Anthropic API key

```bash
export ANTHROPIC_API_KEY="sk-ant-..."
```

> Get your key at [console.anthropic.com](https://console.anthropic.com).

### 5. Run the app

```bash
streamlit run app.py
```

The app will open automatically at `http://localhost:8501`.

---

## 🗄️ Database Schema

### `customers`
| Column | Type | Description |
|---|---|---|
| `customer_id` | INTEGER (PK) | Unique customer identifier |
| `name` | TEXT | Full name |
| `age` | INTEGER | Age in years |
| `gender` | TEXT | Male / Female |
| `state` | TEXT | US state code (e.g. CA, TX) |
| `policy_type` | TEXT | Basic / Standard / Premium |

### `claims`
| Column | Type | Description |
|---|---|---|
| `claim_id` | INTEGER (PK) | Unique claim identifier |
| `customer_id` | INTEGER (FK) | Links to `customers` |
| `state` | TEXT | State where claim was filed |
| `claim_amount` | REAL | Dollar value of claim |
| `claim_date` | TEXT | Date filed (YYYY-MM-DD) |
| `category` | TEXT | Auto / Health / Home / Life / Travel |
| `fraud_flag` | INTEGER | 1 = flagged as fraud, 0 = legitimate |

---

## 💡 Example Questions to Try

- *What are the top 5 states by total claim amount?*
- *How many fraudulent claims are there per category?*
- *Show the average claim amount grouped by policy type.*
- *List customers who filed more than 3 claims.*
- *What is the monthly claim count trend throughout 2023?*
- *Which gender files more claims on average?*

---

## 🔧 Requirements

- Python 3.10+
- `streamlit >= 1.35`
- `anthropic >= 0.27`
- A valid **Anthropic API key**

---

## 📄 License

MIT
