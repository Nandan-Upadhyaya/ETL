import os
import json
import csv
import sqlite3
import random
import xml.etree.ElementTree as ET
from datetime import datetime

# ==============================
# CONFIG
# ==============================
DATA_PATH = r"C:\Users\nanda\OneDrive\Desktop\unstructured"
DB_NAME = "hospital.db"
DB_PATH = os.path.join(os.path.dirname(__file__), DB_NAME)

# ==============================
# DB CONNECTION
# ==============================
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# ==============================
# CREATE TABLES
# ==============================
cursor.executescript("""
CREATE TABLE IF NOT EXISTS Patient(
    p_id TEXT PRIMARY KEY,
    name TEXT,
    disease TEXT,
    gender TEXT
);

CREATE TABLE IF NOT EXISTS Department(
    de_id TEXT PRIMARY KEY,
    name TEXT
);

CREATE TABLE IF NOT EXISTS Doctor(
    do_id TEXT PRIMARY KEY,
    name TEXT,
    de_id TEXT
);

CREATE TABLE IF NOT EXISTS Treatment(
    t_id TEXT PRIMARY KEY,
    name TEXT,
    cost INTEGER
);

CREATE TABLE IF NOT EXISTS Treatment_Record(
    tr_id TEXT PRIMARY KEY,
    p_id TEXT,
    do_id TEXT,
    t_id TEXT,
    visit_date TEXT,
    doc_fee INTEGER
);
""")

# ==============================
# MASTER DATA
# ==============================
departments = [("DEP01", "Medicine"), ("DEP02", "Orthopedics"), ("DEP03", "Cardiology")]
doctors = [("D201", "Dr. Mehta", "DEP01"), ("D202", "Dr. Roy", "DEP02"), ("D203", "Dr. Singh", "DEP03")]

# New: append 5 departments
departments += [
    ("DEP04", "Pediatrics"),
    ("DEP05", "Neurology"),
    ("DEP06", "Oncology"),
    ("DEP07", "Dermatology"),
    ("DEP08", "Radiology"),
]

# New: append 5 doctors (mapped to new departments)
doctors += [
    ("D204", "Dr. Kapoor", "DEP04"),
    ("D205", "Dr. Iyer", "DEP05"),
    ("D206", "Dr. Banerjee", "DEP06"),
    ("D207", "Dr. Rao", "DEP07"),
    ("D208", "Dr. Chawla", "DEP08"),
]

cursor.executemany("INSERT OR IGNORE INTO Department VALUES (?,?)", departments)
cursor.executemany("INSERT OR IGNORE INTO Doctor VALUES (?,?,?)", doctors)
# New: commit master data immediately
conn.commit()

# New: realistic Indian names pool and backfill existing Patient names
male_first_names = [
    "Aarav","Vivaan","Aditya","Arjun","Aryan","Dhruv","Ishaan","Kabir","Krishna","Manav",
    "Nikhil","Rohan","Sahil","Shaurya","Yash","Rahul","Kunal","Ankit","Pranav","Rudra"
]
female_first_names = [
    "Aadhya","Ananya","Anika","Diya","Isha","Kavya","Meera","Nisha","Riya","Sana",
    "Shreya","Tanya","Trisha","Aarohi","Avni","Pooja","Sneha","Priya","Neha","Nitika"
]
last_names = [
    "Sharma","Verma","Gupta","Mehta","Agarwal","Iyer","Rao","Reddy","Patel","Desai",
    "Singh","Khan","Chowdhury","Banerjee","Mukherjee","Das","Nair","Menon","Kulkarni","Pandey",
    "Tripathi","Mishra","Bhat","Jha","Ghosh","Paul","Dutta","Chatterjee","Joshi","Saxena"
]
male_pool = [f"{fn} {ln}" for fn in male_first_names for ln in last_names]
female_pool = [f"{fn} {ln}" for fn in female_first_names for ln in last_names]

# Backfill names for existing patients named 'Patient_%'
cursor.execute("SELECT p_id, gender, name FROM Patient ORDER BY p_id")
rows = cursor.fetchall()
m_i, f_i = 0, 0
for p_id, gender, name in rows:
    if isinstance(name, str) and name.startswith("Patient_"):
        if gender == "M":
            new_name = male_pool[m_i % len(male_pool)]
            m_i += 1
        else:
            new_name = female_pool[f_i % len(female_pool)]
            f_i += 1
        cursor.execute("UPDATE Patient SET name=? WHERE p_id=?", (new_name, p_id))
conn.commit()

# ==============================
# HELPERS
# ==============================
def extract_disease(text):
    diseases = ["fever", "diabetes", "hypertension", "asthma", "infection", "migraine", "angina", "arthritis", "bronchitis", "anemia"]
    for d in diseases:
        if d in text.lower():
            return d
    return "general"

def extract_medicine(text):
    meds = ["paracetamol", "metformin", "amoxicillin", "ibuprofen", "amlodipine", "azithromycin"]
    for m in meds:
        if m in text.lower():
            return m
    return "general medicine"

# New: start counters from current DB max to avoid PK conflicts
def next_id_start(table, col, prefix_len):
    cursor.execute(f"SELECT MAX(CAST(SUBSTR({col}, {prefix_len}+1) AS INTEGER)) FROM {table}")
    val = cursor.fetchone()[0]
    return (val or 0) + 1

# ==============================
# COUNTERS
# ==============================
patient_counter = next_id_start("Patient", "p_id", 1)
treatment_counter = next_id_start("Treatment", "t_id", 1)
record_counter = next_id_start("Treatment_Record", "tr_id", 2)

# ==============================
# PROCESS FILES
# ==============================
for root, dirs, files in os.walk(DATA_PATH):
    for file in files:
        file_path = os.path.join(root, file)
        text_content = ""

        # ---------- TXT ----------
        if file.endswith(".txt"):
            with open(file_path, "r", encoding="utf-8") as f:
                text_content = f.read()

        # ---------- JSON ----------
        elif file.endswith(".json"):
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                text_content = json.dumps(data)

        # ---------- XML ----------
        elif file.endswith(".xml"):
            tree = ET.parse(file_path)
            root_xml = tree.getroot()
            text_content = ET.tostring(root_xml, encoding="unicode")

        # ---------- CSV ----------
        elif file.endswith(".csv"):
            with open(file_path, "r", encoding="utf-8") as f:
                reader = csv.reader(f)
                for row in reader:
                    text_content += " ".join(row) + " "

        else:
            continue   # skip other file types

        # ==============================
        # EXTRACT INFO
        # ==============================
        disease = extract_disease(text_content)
        medicine = extract_medicine(text_content)

        # Generate IDs
        p_id = f"P{patient_counter:04d}"
        t_id = f"T{treatment_counter:04d}"
        tr_id = f"TR{record_counter:04d}"

        # New: realistic patient name based on gender, continuing pools used in backfill
        gender = random.choice(["M", "F"])
        if gender == "M":
            patient_name = male_pool[m_i % len(male_pool)]
            m_i += 1
        else:
            patient_name = female_pool[f_i % len(female_pool)]
            f_i += 1

        cost = random.randint(50, 300)
        doc_fee = random.randint(200, 800)
        visit_date = datetime.now().strftime("%Y-%m-%d")
        doctor = random.choice(doctors)

        # ==============================
        # INSERT INTO TABLES
        # ==============================
        cursor.execute(
            "INSERT OR IGNORE INTO Patient VALUES (?,?,?,?)",
            (p_id, patient_name, disease, gender)
        )

        cursor.execute(
            "INSERT OR IGNORE INTO Treatment VALUES (?,?,?)",
            (t_id, medicine, cost)
        )

        cursor.execute(
            "INSERT INTO Treatment_Record VALUES (?,?,?,?,?,?)",
            (tr_id, p_id, doctor[0], t_id, visit_date, doc_fee)
        )

        patient_counter += 1
        treatment_counter += 1
        record_counter += 1

# ==============================
# COMMIT & CLOSE
# ==============================
conn.commit()
conn.close()

print("✅ ALL TXT, JSON, XML, CSV files processed and loaded into hospital.db successfully!")
