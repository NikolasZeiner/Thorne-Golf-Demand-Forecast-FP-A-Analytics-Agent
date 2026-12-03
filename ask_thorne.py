"""
Ask Thorne - a small analytics agent for the Thorne Golf Co. data (Module 6).

You type a business question. The agent (Claude, through the Anthropic API)
writes SQL, runs it on the Thorne data in DuckDB with a READ-ONLY tool,
looks at the result, and answers with the numbers and the SQL it used.

Setup (once):
    pip install anthropic duckdb pandas
    set your key:   export ANTHROPIC_API_KEY="sk-ant-..."      (Mac/Linux)
                    setx ANTHROPIC_API_KEY "sk-ant-..."        (Windows, then reopen the terminal)

Run from the project folder:
    python agent/ask_thorne.py                       # chat mode, schema only (baseline)
    python agent/ask_thorne.py --notes               # also give the agent docs/agent_notes.md
    python agent/ask_thorne.py --question "What was net revenue in 2025?"

The data is fictional and simulated. The agent can only read data: the SQL
tool refuses anything that is not a single SELECT / WITH query.
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path

import duckdb
import pandas as pd

PROJECT = Path(__file__).resolve().parent.parent
DATA = PROJECT / "data"
OUTPUT = PROJECT / "output"
NOTES_FILE = PROJECT / "docs" / "agent_notes.md"

# Change the model here or with the THORNE_MODEL environment variable.
MODEL = os.environ.get("THORNE_MODEL", "claude-sonnet-5-5")
MAX_ROWS = 50          # most rows the SQL tool sends back to the agent
MAX_TOOL_CALLS = 8     # stops the agent from looping forever

TABLES = [
    "fact_sales_weekly", "dim_product", "dim_retailer", "dim_date",
    "fact_targets_monthly_2026", "product_launches", "planned_launches_2027",
    "promo_calendar", "fact_opex_monthly", "fact_opex_budget_2026",
]


# ---------------------------------------------------------------------------
# 1. Load the data into an in-memory DuckDB database
# ---------------------------------------------------------------------------
def load_database():
    con = duckdb.connect(":memory:")
    for t in TABLES:
        path = DATA / f"{t}.csv"
        con.execute(f"CREATE TABLE {t} AS SELECT * FROM read_csv_auto('{path.as_posix()}')")
    return con


def schema_text(con):
    """Table and column names with types: the only thing the baseline agent knows."""
    lines = []
    for t in TABLES:
        cols = con.execute(f"DESCRIBE {t}").fetchall()
        n = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        col_list = ", ".join(f"{c[0]} {c[1]}" for c in cols)
        lines.append(f"- {t} ({n:,} rows): {col_list}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 2. Tools the agent can call
# ---------------------------------------------------------------------------
BLOCKED = re.compile(r"\b(insert|update|delete|drop|create|alter|copy|attach|install|load|pragma|export|call)\b", re.I)


def run_sql(con, query):
    """Run one read-only query and return up to MAX_ROWS rows as text."""
    q = query.strip().rstrip(";")
    if ";" in q:
        return "Refused: send one query at a time."
    if not re.match(r"^\s*(select|with)\b", q, re.I) or BLOCKED.search(q):
        return "Refused: only read-only SELECT or WITH queries are allowed."
    try:
        df = con.execute(q).fetchdf()
    except Exception as e:                      # send the error back so the agent can fix its SQL
        return f"SQL error: {e}"
    note = ""
    if len(df) > MAX_ROWS:
        note = f"\n(showing first {MAX_ROWS} of {len(df):,} rows; aggregate if you need everything)"
        df = df.head(MAX_ROWS)
    return df.to_csv(index=False) + note


def get_forecast(category=None):
    """Return the R forecast output (run R/forecast_demand.R first)."""
    path = OUTPUT / "forecast_by_category.csv"
    if not path.exists():
        return "No forecast found. The user needs to run R/forecast_demand.R first."
    df = pd.read_csv(path)
    if category:
        df = df[df["category"].str.lower() == category.lower()]
        if df.empty:
            return f"No forecast rows for category '{category}'."
    return df.to_csv(index=False)


TOOLS = [
    {
        "name": "run_sql",
        "description": (
            "Run ONE read-only DuckDB SQL query (SELECT or WITH) against the Thorne Golf tables "
            f"and get the result as CSV, at most {MAX_ROWS} rows. Aggregate in SQL instead of "
            "pulling raw rows. If you get an error, fix the query and try again."
        ),
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "The SQL query"}},
            "required": ["query"],
        },
    },
    {
        "name": "get_forecast",
        "description": (
            "Get the 12-month demand forecast (Nov 2026 - Oct 2027) by category and month, "
            "with the model used and 80%/95% ranges. Optionally filter to one category."
        ),
        "input_schema": {
            "type": "object",
            "properties": {"category": {"type": "string", "description": "Optional category, e.g. Drivers"}},
        },
    },
]


def call_tool(con, name, args):
    if name == "run_sql":
        return run_sql(con, args.get("query", ""))
    if name == "get_forecast":
        return get_forecast(args.get("category"))
    return f"Unknown tool: {name}"


# ---------------------------------------------------------------------------
# 3. Instructions for the agent
# ---------------------------------------------------------------------------
def system_prompt(con, use_notes):
    prompt = f"""You are an analytics assistant for Thorne Golf Co., a golf equipment maker.
Answer business questions using the run_sql and get_forecast tools. Do not guess numbers:
every number in your answer must come from a tool result.

Database tables (DuckDB SQL):
{schema_text(con)}

How to answer:
1. Query the data. Check your result makes sense before answering.
2. Give a short answer in plain business language (2-4 sentences).
3. Show the final SQL you relied on in a ```sql block.
4. End with one line in exactly this form so answers can be scored automatically:
   FINAL: <the single number or name that answers the question, no units or commas>
   Percentages as a number like 12.5 (meaning 12.5%). Money in dollars, e.g. 26430000.
"""
    if use_notes:
        if NOTES_FILE.exists():
            prompt += "\nBusiness rules and data notes from the analyst (follow these):\n"
            prompt += NOTES_FILE.read_text(encoding="utf-8")
        else:
            print(f"Warning: {NOTES_FILE} not found, running without notes.", file=sys.stderr)
    return prompt


# ---------------------------------------------------------------------------
# 4. The agent loop: ask Claude, run any tools it asks for, repeat
# ---------------------------------------------------------------------------
def ask(client, con, question, use_notes=False, verbose=True):
    """Answer one question. Returns a dict with the answer, the SQL used and token counts."""
    messages = [{"role": "user", "content": question}]
    system = system_prompt(con, use_notes)
    queries, tool_calls = [], 0
    tokens_in = tokens_out = 0

    while True:
        response = client.messages.create(
            model=MODEL, max_tokens=2000, system=system, tools=TOOLS, messages=messages,
        )
        tokens_in += response.usage.input_tokens
        tokens_out += response.usage.output_tokens
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason != "tool_use":
            break

        results = []
        for block in response.content:
            if block.type != "tool_use":
                continue
            tool_calls += 1
            if block.name == "run_sql":
                queries.append(block.input.get("query", ""))
            if verbose:
                print(f"  [tool] {block.name}: {json.dumps(block.input)[:200]}")
            output = call_tool(con, block.name, block.input) if tool_calls <= MAX_TOOL_CALLS \
                else "Tool limit reached. Answer with what you have."
            results.append({"type": "tool_result", "tool_use_id": block.id, "content": output})
        messages.append({"role": "user", "content": results})

    answer = "".join(b.text for b in response.content if b.type == "text").strip()
    m = re.search(r"FINAL:\s*(.+)", answer)
    return {
        "answer": answer,
        "final": m.group(1).strip() if m else "",
        "queries": queries,
        "tool_calls": tool_calls,
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
    }


def make_client():
    try:
        import anthropic
    except ImportError:
        sys.exit("Install the SDK first: pip install anthropic")
    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("Set ANTHROPIC_API_KEY first (see the top of this file).")
    return anthropic.Anthropic()


def main():
    parser = argparse.ArgumentParser(description="Ask Thorne - analytics agent")
    parser.add_argument("--notes", action="store_true", help="give the agent docs/agent_notes.md")
    parser.add_argument("--question", help="ask one question and exit")
    args = parser.parse_args()

    client, con = make_client(), load_database()
    mode = "schema + notes" if args.notes else "schema only"
    print(f"Ask Thorne ({MODEL}, {mode}). Data is fictional. Type 'quit' to exit.\n")

    questions = [args.question] if args.question else iter(lambda: input("You: ").strip(), "quit")
    for q in questions:
        if not q:
            continue
        r = ask(client, con, q, use_notes=args.notes)
        print(f"\nThorne: {r['answer']}\n")
        print(f"  ({r['tool_calls']} tool calls, {r['tokens_in']:,} input / {r['tokens_out']:,} output tokens)\n")


if __name__ == "__main__":
    main()
