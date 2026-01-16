import sqlite3

conn = sqlite3.connect("hospital.db")
cur = conn.cursor()

tables = ["Patient", "Doctor", "Department", "Treatment", "Treatment_Record"]

for table in tables:
    print(f"\n--- {table} (First 5 Records) ---")
    cur.execute(f"SELECT * FROM {table} LIMIT 5")
    rows = cur.fetchall()
    for row in rows:
        print(row)

conn.close()
