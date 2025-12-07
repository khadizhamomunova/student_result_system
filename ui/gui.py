
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from PIL import Image, ImageTk, ImageDraw, ImageFilter
import colorsys



from backend.storage_sqlite import (
    SUBJECTS,
    get_all_students, get_top_student,
    add_student, delete_student,
    get_student_by_id, get_student_by_name
)

def _hex_to_rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

def _tint(rgb, f: float):
    """Осветлить/затемнить цвет на коэффициент f (-1..+1)."""
    r, g, b = [x / 255 for x in rgb]
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    l = min(1, max(0, l + f))
    r, g, b = colorsys.hls_to_rgb(h, l, s)
    return int(r * 255), int(g * 255), int(b * 255)

def _rounded_rect(draw, xy, radius, fill):
    x0, y0, x1, y1 = xy
    draw.rounded_rectangle([x0, y0, x1, y1], radius, fill=fill)

def _make_pill_image(width=180, height=46, base="#f39ab7", radius=23, shade=0.0):
    """Возвращает PIL.Image RGBA одной пилюли"""
    w, h, r = width, height, radius
    base_rgb = _tint(_hex_to_rgb(base), shade)

    # Холст
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))

    # Тень
    shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    _rounded_rect(sd, (3, 6, w - 3, h - 1), r, fill=(0, 0, 0, 140))
    shadow = shadow.filter(ImageFilter.GaussianBlur(6))
    img.alpha_composite(shadow)

    # Основное тело
    body = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    bd = ImageDraw.Draw(body)
    _rounded_rect(bd, (0, 0, w - 1, h - 1), r, fill=base_rgb)

    # Блик (градиент сверху)
    gloss = Image.new("RGBA", (w, h // 2), (255, 255, 255, 0))
    gd = ImageDraw.Draw(gloss)
    for y in range(h // 2):
        alpha = int(140 * (1 - y / (h // 2)))
        gd.line([(0, y), (w, y)], fill=(255, 255, 255, alpha))
    body.alpha_composite(gloss, dest=(0, 0))

    # Внутренняя тень
    inset = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    idr = ImageDraw.Draw(inset)
    _rounded_rect(idr, (1, 1, w - 2, h - 2), r, fill=(0, 0, 0, 60))
    inset = inset.filter(ImageFilter.GaussianBlur(2))
    img.alpha_composite(body)
    img.alpha_composite(inset)

    return img

def _make_state_images(width=180, height=46, base="#f39ab7", radius=23):
    """Готовим 3 состояния: normal / hover / pressed."""
    normal = _make_pill_image(width, height, base, radius, shade=0.0)
    hover  = _make_pill_image(width, height, base, radius, shade=+0.07)
    press  = _make_pill_image(width, height, base, radius, shade=-0.08)
    return normal, hover, press

def make_glossy_button(parent, text, command=None, base="#f39ab7",
                       width=180, height=46, radius=23, font=("Segoe UI", 11, "bold")):
    """Создаёт tk.Label в роли кнопки с тремя состояниями."""
    n_img, h_img, p_img = _make_state_images(width, height, base, radius)
    n_tk = ImageTk.PhotoImage(n_img)
    h_tk = ImageTk.PhotoImage(h_img)
    p_tk = ImageTk.PhotoImage(p_img)

    btn = tk.Label(parent, image=n_tk, text=text, compound="center", 
                   fg="white", font=font, cursor="hand2", bd=0, bg=parent.cget("bg"))

    # держим ссылки, чтобы картинки не собрал GC
    btn._imgs = (n_tk, h_tk, p_tk)

    # События
    def on_enter(_): btn.configure(image=btn._imgs[1])
    def on_leave(_): btn.configure(image=btn._imgs[0])
    def on_press(_): btn.configure(image=btn._imgs[2])
    def on_release(_):
        btn.configure(image=btn._imgs[1])
        if callable(command):
            command()

    btn.bind("<Enter>", on_enter)
    btn.bind("<Leave>", on_leave)
    btn.bind("<ButtonPress-1>", on_press)
    btn.bind("<ButtonRelease-1>", on_release)

    btn.pack(side="left", padx=6)
    return btn

def refresh_table(tree, rows=None):
    tree.delete(*tree.get_children())
    students = rows if rows is not None else get_all_students()
    for st in students:
        row = [
            st["id"],
            st["Full_Name"],
            st["Mathematics"], st["Physics"], st["Programming"],
            st["English"], st["Database Systems"],
            f'{st["average"]:.2f}',
            st["grade"],
        ]
        tree.insert("", "end", values=row)

def validate_marks(vals):
    for v in vals:
        if not (40 <= v <= 100):
            raise ValueError("Оценки должны быть в диапазоне 40..100")

def flatten(rec):
    """Превращаем {'id','Full_Name','marks':{...}} в плоскую запись."""
    if "marks" not in rec:
        return rec
    row = {"id": rec["id"], "Full_Name": rec["Full_Name"]}
    row.update(rec["marks"])
    vals = [int(row[s]) for s in SUBJECTS]
    avg = round(sum(vals) / len(vals), 2)
    row["average"] = avg
    row["grade"] = "A" if avg >= 90 else "B" if avg >= 80 else "C" if avg >= 70 else "D" if avg >= 60 else "F"
    return row

def add_student_window(root, tree):
    win = tk.Toplevel(root)
    win.title("Добавить студента")
    entries = {}

    tk.Label(win, text="ID:").grid(row=0, column=0, sticky="e", padx=6, pady=4)
    entries["id"] = tk.Entry(win, width=18)
    entries["id"].grid(row=0, column=1, pady=4)

    tk.Label(win, text="ФИО:").grid(row=1, column=0, sticky="e", padx=6, pady=4)
    entries["name"] = tk.Entry(win, width=24)
    entries["name"].grid(row=1, column=1, pady=4)

    for i, subj in enumerate(SUBJECTS, start=2):
        tk.Label(win, text=subj + ":").grid(row=i, column=0, sticky="e", padx=6, pady=3)
        e = tk.Entry(win, width=6)
        e.grid(row=i, column=1, sticky="w", pady=3)
        entries[subj] = e

    def submit():
        try:
            sid = entries["id"].get().strip()
            name = entries["name"].get().strip()
            if not sid or not name:
                raise ValueError("ID и ФИО не могут быть пустыми.")
            marks = [int(entries[subj].get()) for subj in SUBJECTS]
            validate_marks(marks)
            marks_dict = {subj: val for subj, val in zip(SUBJECTS, marks)}
            add_student(sid, name, marks_dict)
            messagebox.showinfo("Готово", "Студент добавлен.")
            refresh_table(tree)
            win.destroy()
        except Exception as e:
            messagebox.showerror("Ошибка добавления", str(e))

    tk.Button(win, text="Добавить", command=submit).grid(
        row=len(SUBJECTS) + 2, column=0, columnspan=2, pady=8
    )

def search_window(root, tree):
    win = tk.Toplevel(root)
    win.title("Поиск студента")

    tk.Label(win, text="Введите ID (например BD03123456) или часть имени:").grid(
        row=0, column=0, padx=6, pady=6
    )
    q = tk.Entry(win, width=32)
    q.grid(row=0, column=1, padx=6, pady=6)

    def do_search():
        query = q.get().strip()
        if not query:
            return
        # как ID
        one = get_student_by_id(query)
        if one:
            refresh_table(tree, [flatten(one)])
            return
        # по имени
        many = get_student_by_name(query)
        if many:
            rows = [flatten(r) if "average" not in r else r for r in many]
            refresh_table(tree, rows)
        else:
            messagebox.showinfo("Результат", "Ничего не найдено.")

    tk.Button(win, text="Искать", command=do_search).grid(
        row=1, column=0, columnspan=2, pady=6
    )

def delete_selected(tree):
    sel = tree.selection()
    if not sel:
        messagebox.showinfo("Удаление", "Выберите строку в таблице.")
        return
    sid = tree.item(sel[0], "values")[0]
    if messagebox.askyesno("Удаление", f"Удалить студента {sid}?"):
        try:
            delete_student(sid)
            refresh_table(tree)
        except Exception as e:
            messagebox.showerror("Ошибка удаления", str(e))

def show_top():
    top = get_top_student()
    if not top:
        messagebox.showinfo("Топ", "Нет студентов.")
        return
    messagebox.showinfo(
        "🏆 Топ студент",
        f"{top['Full_Name']}\nСредний балл: {top['average']:.2f}\nОценка: {top['grade']}"
    )

def show_statistics():
    students = get_all_students()
    if not students:
        messagebox.showinfo("Статистика", "База пуста.")
        return

    avgs = [s["average"] for s in students]
    overall = sum(avgs) / len(avgs)
    subj_avg = {
        subj: round(sum(int(s[subj]) for s in students) / len(students), 2)
        for subj in SUBJECTS
    }
    text = [
        f"Всего студентов: {len(students)}",
        f"Общий средний: {overall:.2f}",
        f"Мин средний: {min(avgs):.2f}",
        f"Макс средний: {max(avgs):.2f}",
        "",
        "Средние по предметам:",
    ]
    text += [f"• {subj}: {val:.2f}" for subj, val in subj_avg.items()]
    messagebox.showinfo("📈 Статистика", "\n".join(text))

def export_csv_dialog():
    students = get_all_students()
    if not students:
        messagebox.showinfo("Экспорт", "База пуста.")
        return

    path = filedialog.asksaveasfilename(
        defaultextension=".csv",
        filetypes=[("CSV", "*.csv")],
        initialfile="results.csv"
    )
    if not path:
        return

    header = ["ID", "Full_Name"] + SUBJECTS + ["average", "grade"]
    with open(path, "w", encoding="utf-8") as f:
        f.write(",".join(header) + "\n")
        for s in students:
            line = [
                s["id"], s["Full_Name"],
                str(s["Mathematics"]), str(s["Physics"]), str(s["Programming"]),
                str(s["English"]), str(s["Database Systems"]),
                f'{s["average"]:.2f}', s["grade"]
            ]
            f.write(",".join(line) + "\n")

    messagebox.showinfo("Экспорт", f"Сохранено: {path}")

def main():
    root = tk.Tk()
    root.title("Student Result Management System")
    root.geometry("1120x660")

    # === пастельно-розовый фон всего окна ===
    PALETTE = {
    "bg": "#f9e6ef",
    "card": "#f4d6e2",
    "shadow": "#e6b9c9",
    "heading": "#f1c8d9",
    "accent": "#f39ab7"
}
    BG = PALETTE["bg"]

    root.configure(bg=BG)

    # Контент-фрейм поверх корня (тоже розовый)
    content = tk.Frame(root, bg=BG, bd=0, highlightthickness=0)
    content.pack(fill="both", expand=True)

    # === стиль таблицы под фон ===
    style = ttk.Style(root)
    style.theme_use("default")
    style.configure(
        "Treeview",
        background=BG,
        fieldbackground=BG,
        foreground="#3a1e2e",
        rowheight=26,
        font=("Segoe UI", 10)
    )
    style.configure("Treeview.Heading",
    background="#f1c8d9",      # розовый заголовка
    foreground="#3a1e2e",
    relief="flat"
)
    style.map("Treeview.Heading",
    background=[("active", "#efb7cf")])


    columns = ["ID", "Full Name"] + SUBJECTS + ["Average", "Grade"]

    # ——— таблица ———
    card = tk.Frame(content, bg="#f4d6e2", bd=0, highlightthickness=0)
    card.pack(fill="both", expand=True, padx=14, pady=(14, 8))

# псевдо-тень: нижняя полоска
    shadow = tk.Frame(card, bg="#e6b9c9", height=6, bd=0, highlightthickness=0)
    shadow.pack(side="bottom", fill="x")

    tree = ttk.Treeview(card, columns=columns, show="headings", height=18)
    tree.pack(fill="both", expand=True, padx=8, pady=8)

    for col in columns:
        tree.heading(col, text=col)
        tree.column(col, width=120 if col == "Full Name" else 115, anchor="center")
        
    style.map("Treeview",
    background=[("selected", "#e68fb0")],
    foreground=[("selected", "#ffffff")])


    # ——— панель кнопок ———
    bar = tk.Frame(content, bg=BG, bd=0, highlightthickness=0)
    bar.pack(fill="x", pady=(10, 18), padx=73)

    make_glossy_button(bar, "Показать всех", lambda: refresh_table(tree))
    make_glossy_button(bar, "Добавить", lambda: add_student_window(root, tree))
    make_glossy_button(bar, "Поиск", lambda: search_window(root, tree))
    make_glossy_button(bar, "Удалить", lambda: delete_selected(tree))
    make_glossy_button(bar, "Топ", show_top)
    make_glossy_button(bar, "Статистика", show_statistics)
    make_glossy_button(bar, "Экспорт CSV", export_csv_dialog)
    spacer = tk.Frame(bar, bg=BG, width=1)
    spacer.pack(side="left", expand=True, fill="x")

  

    refresh_table(tree)
    root.mainloop()



if __name__ == "__main__":
    main()
