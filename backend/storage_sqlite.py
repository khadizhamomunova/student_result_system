# backend/storage_sqlite.py
import os
import sqlite3

# единый путь к БД — тот же, что в init_db.py (внутри backend/)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "students.db")

SUBJECTS = ["Mathematics", "Physics", "Programming", "English", "Database Systems"]

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

# --- CRUD ---

def add_student(sid: str, name: str, marks: dict):
    """marks: {subject: int in 40..100} для всех SUBJECTS"""
    with get_conn() as conn:
        conn.execute("INSERT INTO students (id, Full_Name) VALUES (?, ?)", (sid, name))
        for subj in SUBJECTS:
            conn.execute(
                "INSERT INTO marks (student_id, subject, mark) VALUES (?, ?, ?)",
                (sid, subj, int(marks[subj]))
            )
        conn.commit()

def delete_student(sid: str):
    with get_conn() as conn:
        conn.execute("DELETE FROM students WHERE id = ?", (sid,))
        conn.commit()

def delete_all_students():
    with get_conn() as conn:
        conn.execute("DELETE FROM marks")
        conn.execute("DELETE FROM students")
        conn.commit()

# --- Выборки ---

def list_students():
    """Список студентов с их marks (dict по предметам) — удобно для UI."""
    with get_conn() as conn:
        students = []
        rows = conn.execute("SELECT * FROM students ORDER BY Full_Name").fetchall()
        for row in rows:
            sid = row["id"]
            mrows = conn.execute(
                "SELECT subject, mark FROM marks WHERE student_id = ?", (sid,)
            ).fetchall()
            marks = {m["subject"]: m["mark"] for m in mrows}
            students.append({"id": sid, "Full_Name": row["Full_Name"], "marks": marks})
        return students

def get_student_by_id(sid: str):
    with get_conn() as conn:
        st = conn.execute("SELECT * FROM students WHERE id = ?", (sid,)).fetchone()
        if not st:
            return None
        mrows = conn.execute(
            "SELECT subject, mark FROM marks WHERE student_id = ?", (sid,)
        ).fetchall()
        marks = {m["subject"]: m["mark"] for m in mrows}
        return {"id": st["id"], "Full_Name": st["Full_Name"], "marks": marks}

def get_student_by_name(part_name: str):
    with get_conn() as conn:
        out = []
        rows = conn.execute(
            "SELECT * FROM students WHERE LOWER(Full_Name) LIKE LOWER(?)",
            (f"%{part_name}%",)
        ).fetchall()
        for st in rows:
            mrows = conn.execute(
                "SELECT subject, mark FROM marks WHERE student_id = ?", (st["id"],)
            ).fetchall()
            marks = {m["subject"]: m["mark"] for m in mrows}
            out.append({"id": st["id"], "Full_Name": st["Full_Name"], "marks": marks})
        return out

# --- Агрегаты (avg/grade) ---

def _avg_from_marks(marks: dict) -> float:
    vals = [int(marks[s]) for s in SUBJECTS]
    return round(sum(vals) / len(vals), 2)

def _letter_grade(avg: float) -> str:
    if avg >= 90: return "A"
    if avg >= 80: return "B"
    if avg >= 70: return "C"
    if avg >= 60: return "D"
    return "F"

def get_all_students():
    """
    Возвращает список словарей с плоскими полями:
    {'id','Full_Name','Mathematics','Physics','Programming','English','Database Systems','average','grade'}
    Удобно для табличного UI и экспорта.
    """
    result = []
    for st in list_students():
        row = {
            "id": st["id"],
            "Full_Name": st["Full_Name"],
        }
        row.update(st["marks"])
        avg = _avg_from_marks(st["marks"])
        row["average"] = avg
        row["grade"] = _letter_grade(avg)
        result.append(row)
    return result

def get_top_student():
    """
    Возвращает словарь топ-студента:
    {'id','Full_Name','average','grade', ...предметы...}
    """
    all_ = get_all_students()
    if not all_:
        return None
    best = max(all_, key=lambda s: s["average"])
    return best
