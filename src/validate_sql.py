"""Execute every business-question SQL statement against local processed data.

Run from any directory with: python src/validate_sql.py
"""
from pathlib import Path
import os
import duckdb

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)

sql_path = ROOT / "sql" / "business_questions.sql"
sql_text = sql_path.read_text(encoding="utf-8")
# Remove full-line SQL comments before splitting the file into statements.
sql_text = "\n".join(
    line for line in sql_text.splitlines()
    if not line.lstrip().startswith("--")
)
statements = [part.strip() for part in sql_text.split(";") if part.strip()]

con = duckdb.connect(database=":memory:")
print(f"Executing {len(statements)} SQL statements from {sql_path.relative_to(ROOT)}")

for number, statement in enumerate(statements, start=1):
    result = con.execute(statement)
    print(f"\n{'=' * 18} SQL BLOCK {number} {'=' * 18}")
    if result.description:
        frame = result.fetchdf()
        print(frame.to_string(index=False))
    else:
        print("Statement executed successfully.")

con.close()
print("\nSQL validation run completed.")
