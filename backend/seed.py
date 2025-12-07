# backend/seed.py
import random
import string

from backend.storage_sqlite import add_student, SUBJECTS, delete_all_students
from backend.init_db import init_db

def random_name():
    first_names = ["Aida","Alina","Damir","Arman","Dana","Dias","Sabina","Beknur","Aizhan","Nurali"]
    last_names  = ["Akhmetova","Sagitova","Bakytov","Ismail","Omarova"]
    return f"{random.choice(first_names)} {random.choice(last_names)}"

def random_id():
    prefix = "BD"
    mid = f"{random.randint(0, 25):02d}"
    tail = "".join(random.choices(string.digits, k=6))
    return prefix + mid + tail  # типа BD05xxxxxx

def random_marks():
    return {subj: random.randint(40, 100) for subj in SUBJECTS}

def main(n=50):
    init_db()             # создаём таблицы (если уже есть — ок)
    delete_all_students() # чистим, чтобы не было конфликтов
    for _ in range(n):
        sid = random_id()
        name = random_name()
        marks = random_marks()
        add_student(sid, name, marks)
    print(f" {n} студентов сгенерировано.")

if __name__ == "__main__":
    main()
