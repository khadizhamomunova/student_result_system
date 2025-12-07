# logic/analytics.py
from backend.storage_sqlite import get_all_students, get_top_student

def show_top_student():
    top = get_top_student()
    if top:
        print(f"🏆 Top student: {top['Full_Name']} | Average: {top['average']:.2f} | Grade: {top['grade']}")
    else:
        print("No students found!")

def show_statistics():
    students = get_all_students()
    if not students:
        print("Database is empty!")
        return
    avgs = [s["average"] for s in students]
    print(f" Average of all students: {sum(avgs)/len(avgs):.2f}")
