-- backend/schema.sql

-- таблица студентов
CREATE TABLE IF NOT EXISTS students (
  id TEXT PRIMARY KEY,          -- ID студента
  Full_Name TEXT NOT NULL           -- Имя и фамилия
);

-- таблица оценок
CREATE TABLE IF NOT EXISTS marks (
  student_id TEXT NOT NULL,    -- ID студента (ссылка на students)
  subject TEXT NOT NULL,       -- Предмет
  mark INTEGER NOT NULL CHECK (mark BETWEEN 40 AND 100),  -- Оценка от 40 до 100
  PRIMARY KEY (student_id, subject),
  FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
);

-- индексы (ускоряют поиск)
-- присваиваем столбцу [name] из табл [students] индексы [idx_students_name]
-- также с индексами для таблицы [marks]
CREATE INDEX IF NOT EXISTS idx_students_name ON students (Full_Name);
CREATE INDEX IF NOT EXISTS idx_marks_subject ON marks (subject);
