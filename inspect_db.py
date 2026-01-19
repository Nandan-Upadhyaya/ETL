import os
import sqlite3
import csv

DB_NAME = "hospital.db"
DB_PATH = os.path.join(os.path.dirname(__file__), DB_NAME)

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

tables = ["Patient", "Doctor", "Department", "Treatment", "Treatment_Record"]

# New: configurable preview size
preview_limit = 10

# New: exports directory
export_dir = os.path.join(os.path.dirname(__file__), "exports")
os.makedirs(export_dir, exist_ok=True)

for table in tables:
    # Get column names
    cur.execute(f'PRAGMA table_info("{table}")')
    headers = [col[1] for col in cur.fetchall()]

    # Get total count
    cur.execute(f'SELECT COUNT(*) FROM "{table}"')
    total = cur.fetchone()[0]

    print(f"\n--- {table} ---")
    print(f"Columns: {', '.join(headers) if headers else '(none)'}")
    print(f"Total rows: {total}")

    # Preview rows
    cur.execute(f'SELECT * FROM "{table}" LIMIT ?', (preview_limit,))
    rows = cur.fetchall()
    if rows:
        print("Preview:")
        for row in rows:
            print(" | ".join(str(v) for v in row))
    else:
        print("No rows to display.")

    # New: export all rows to CSV
    cur.execute(f'SELECT * FROM "{table}"')
    all_rows = cur.fetchall()
    csv_path = os.path.join(export_dir, f"{table}.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(all_rows)
    print(f"Saved: {csv_path}")

conn.close()

# Re-run this script after running pre-processing.py to export updated Patient.csv
