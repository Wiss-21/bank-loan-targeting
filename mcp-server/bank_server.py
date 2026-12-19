"""MCP server: lets Claude ask questions about the Berka bank data, read-only.

Tools
  describe_bank()      what tables and columns exist, in plain words
  run_sql(query)       run ONE read-only SELECT (max 200 rows back)
  bad_loan_rate(by)    bad-loan rate by duration / region / loan size, always with a 95% range

Safety: data is copied into memory first, then outside file access is switched off,
so a query can never read other files on the computer or change anything.
"""
import math
import os
import pathlib
import re

import duckdb
from mcp.server.fastmcp import FastMCP

DATA_DIR = pathlib.Path(os.environ.get("BANK_DATA_DIR", pathlib.Path(__file__).resolve().parent.parent / "data" / "raw"))
TABLE_FILES = {"client": "client", "account": "account", "disp": "disp", "district": "district",
               "loan": "loan", "card": "card", "orders": "order", "trans": "trans"}
MAX_ROWS = 200

NOTES = {
    "client": "One row per person: client_id, birth_number (YYMMDD; women have 50 added to the month), district_id.",
    "account": "One row per bank account: account_id, district_id (branch), frequency of statements, date opened (YYMMDD).",
    "disp": "Links clients to accounts. type = OWNER (one per account) or DISPONENT (a second person allowed to use it).",
    "district": "Regional facts. A1 id, A2 name, A3 region, A4 inhabitants, A11 average salary, A12 unemployment 1995.",
    "loan": "One row per loan: loan_id, account_id, date (YYMMDD), amount, duration (months), payments, status "
            "(A finished paid, B finished unpaid, C running ok, D running in debt; per dataset documentation).",
    "card": "Payment cards: card_id, disp_id, type (junior/classic/gold), issued.",
    "orders": "Standing payment orders: order_id, account_id, bank_to, account_to, amount, k_symbol (payment purpose).",
    "trans": "Every transaction: trans_id, account_id, date (YYMMDD), type (PRIJEM in, VYDAJ out, VYBER cash out), "
             "operation, amount, balance after, k_symbol, bank, account.",
}

con = duckdb.connect()
for table, file in TABLE_FILES.items():
    path = DATA_DIR / f"{file}.csv"
    con.execute(f"CREATE TABLE {table} AS SELECT * FROM read_csv('{path}', delim=';', header=true)")
con.execute("SET enable_external_access=false")   # no more reading files or the network
con.execute("SET lock_configuration=true")        # and nobody can switch it back on

mcp = FastMCP("berka-bank")


@mcp.tool()
def describe_bank() -> str:
    """List the bank's tables with row counts, columns and what each table means."""
    out = []
    for table in TABLE_FILES:
        n = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        cols = ", ".join(r[0] for r in con.execute(f"DESCRIBE {table}").fetchall())
        out.append(f"{table} ({n:,} rows): {NOTES[table]}\n  columns: {cols}")
    out.append("Dates are integers like 930101 = 1993-01-01. Data covers 1993-1998.")
    return "\n\n".join(out)


FORBIDDEN = re.compile(r"\b(insert|update|delete|drop|create|alter|attach|detach|copy|export|install|load|pragma|set|call)\b", re.I)


@mcp.tool()
def run_sql(query: str) -> str:
    """Run ONE read-only SQL SELECT (DuckDB dialect) on the bank tables. Returns at most 200 rows.
    Table "order" is called "orders". Use describe_bank first if unsure about columns."""
    q = query.strip().rstrip(";").strip()
    if ";" in q:
        return "Refused: send exactly one statement."
    if not re.match(r"^(select|with)\b", q, re.I) or FORBIDDEN.search(q):
        return "Refused: only read-only SELECT queries are allowed."
    try:
        df = con.execute(f"SELECT * FROM ({q}) AS result LIMIT {MAX_ROWS + 1}").df()
    except Exception as e:  # show the SQL error so Claude can fix its query
        return f"SQL error: {e}"
    note = f"\n(showing first {MAX_ROWS} rows only)" if len(df) > MAX_ROWS else ""
    return df.head(MAX_ROWS).to_string(index=False) + note


def wilson(k: int, n: int, z: float = 1.96):
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return centre - half, centre + half


GROUPINGS = {
    "duration": "CAST(l.duration AS VARCHAR) || ' months'",
    "region": "d.A3",
    "loan_size": "CASE WHEN l.amount < 75000 THEN '1: under 75k' WHEN l.amount < 150000 THEN '2: 75k-150k' "
                 "WHEN l.amount < 250000 THEN '3: 150k-250k' ELSE '4: over 250k' END",
}


@mcp.tool()
def bad_loan_rate(by: str) -> str:
    """Share of loans that went bad (status B or D), with a 95% range, grouped by one of:
    'duration', 'region' or 'loan_size'. Small groups get wide ranges: do not claim differences
    unless the ranges do not overlap."""
    if by not in GROUPINGS:
        return f"Choose one of: {', '.join(GROUPINGS)}"
    rows = con.execute(f"""
        SELECT {GROUPINGS[by]} AS grp, COUNT(*) AS loans,
               SUM(CASE WHEN l.status IN ('B','D') THEN 1 ELSE 0 END) AS bad
        FROM loan l JOIN account a ON a.account_id = l.account_id JOIN district d ON d.A1 = a.district_id
        GROUP BY 1 ORDER BY 1""").fetchall()
    lines = [f"{'group':<18}{'loans':>6}{'bad':>5}{'bad rate':>10}   95% range"]
    for grp, n, bad in rows:
        lo, hi = wilson(int(bad), int(n))
        lines.append(f"{grp:<18}{n:>6}{int(bad):>5}{bad / n:>10.1%}   {lo:.1%} to {hi:.1%}")
    lines.append("Overall: 76 of 682 loans are bad. Groups with fewer than ~50 loans are too small to compare.")
    return "\n".join(lines)


if __name__ == "__main__":
    mcp.run()
