"""Окна приложения «Личные расходы студента»."""
import os
import tkinter as tk
from datetime import date
from functools import partial
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import categories
import reports
import transactions as tx
from storage import admin_login, load
from views import BG, INK, FACE, setup, cards, chart, make_table, rounded


def total_text(cents):
    rubles, kopecks = divmod(cents, 100)
    return f"{rubles:,}".replace(",", " ") + f",{kopecks:02} ₽"


def field(parent, label, value="", width=16, **options):
    box = ttk.Frame(parent)
    box.pack(side="left", padx=(0, 12))
    ttk.Label(box, text=label).pack(anchor="w", pady=(0, 5))
    entry = ttk.Entry(box, width=width, **options)
    entry.insert(0, value)
    entry.pack()
    return entry


class Window:
    def __init__(self, root, path):
        self.root = root
        self.path = path
        self.role = "student"
        self.icons = setup(root)
        self.run(self.journal)

    def run(self, action):
        """Выводит ошибку в окне, где пользователь выполнил действие."""
        try:
            action()
        except (ValueError, OSError) as error:
            parent = self.root.grab_current() or self.root
            messagebox.showerror("Личные расходы", str(error), parent=parent)

    def button(self, parent, text, action, style="TButton", icon=""):
        btn = ttk.Button(parent, text=text, style=style, command=lambda: self.run(action))
        if icon:
            btn.config(image=self.icons[icon], compound="left")
        btn.pack(side="left", padx=(0, 8), anchor="s")
        return btn

    def page(self, title):
        for widget in self.root.winfo_children():
            if not isinstance(widget, tk.Toplevel):
                widget.destroy()
        header = tk.Frame(self.root, bg=INK, padx=24, pady=12)
        header.pack(fill="x")
        tk.Label(header, text="  Личные расходы", image=self.icons["brand"],
                 compound="left", fg="white", bg=INK, font=(FACE, -20, "bold")
                 ).pack(side="left", padx=(0, 32))
        account = tk.Frame(header, bg=INK)
        account.pack(side="right")
        if self.role == "student":
            for name, action in [("Журнал", self.journal), ("Отчёт за период", self.period)]:
                style = "Main.TButton" if title == name else "Nav.TButton"
                self.button(header, name, action, style)
            self.button(account, "Вход администратора", self.login, "Nav.TButton")
        else:
            self.button(account, "Вернуться в журнал", self.journal, "Nav.TButton")
        self.body = ttk.Frame(self.root, padding=(24, 18))
        self.body.pack(fill="both", expand=True)
        self.bar = ttk.Frame(self.body)
        self.bar.pack(fill="x", pady=(0, 16))

    def layout(self, title, value, detail, groups, columns, days=None, start=None, end=None):
        """Обновляет таблицу и график, сохраняя введённые даты."""
        if hasattr(self, "panel") and self.panel.winfo_exists():
            self.panel.destroy()
        self.panel = ttk.Frame(self.body)
        self.panel.pack(fill="both", expand=True)
        cards(self.panel, title, value, detail, groups, self.icons, self.role)
        lower = ttk.Frame(self.panel)
        lower.pack(fill="both", expand=True, pady=(16, 0))
        box = rounded(lower)
        if days is None:
            box.pack(fill="both", expand=True)
        else:
            box.place(relwidth=.60, width=-8, relheight=1)
            chart(lower, days, start, end)
        self.table = make_table(box, columns)
        self.row_count = 0

    def row(self, key, *values):
        tag = "odd" if self.row_count % 2 else "even"
        self.table.insert("", "end", iid=str(key), values=values, tags=(tag,))
        self.row_count += 1

    def selected(self):
        keys = self.table.selection()
        if not keys:
            raise ValueError("Выберите строку в таблице.")
        return keys[0]

    def journal(self):
        data = load(self.path)
        items = data["categories"]
        rows = data["expenses"]
        self.role = "student"
        self.page("Журнал")
        add = self.button(self.bar, "Добавить расход", self.editor, "Main.TButton", "add")
        edit = self.button(self.bar, "Изменить", lambda: self.editor(self.selected()), icon="edit")
        delete = self.button(self.bar, "Удалить", self.delete, icon="delete")
        edit.state(["disabled"])
        delete.state(["disabled"])
        groups, days = reports.totals(data)
        amount = total_text(sum(groups.values()))
        self.layout("Расходы за всё время", amount, f"Покупок в журнале: {len(rows)}",
                    groups, ("Дата", "Категория", "Сумма, ₽"), days)
        for key in sorted(rows, key=lambda k: rows[k]["day"], reverse=True):
            row = rows[key]
            name = items[row["category"]]["name"]
            self.row(key, tx.display_day(row["day"]), name, tx.rub(row["amount"]))
        if not any(item["active"] for item in items):
            add.state(["disabled"])
            self.hint("Откройте «Вход администратора» и создайте категорию.")
        elif not rows:
            self.hint("Нажмите «Добавить расход», чтобы записать покупку.")

        def select(event):
            for btn in (edit, delete):
                btn.config(state="normal" if self.table.selection() else "disabled")

        self.table.bind("<<TreeviewSelect>>", select)
        self.table.bind("<Double-1>", self.edit_row)

    def hint(self, text):
        ttk.Label(self.bar, text=text).pack(side="left", padx=8)

    def edit_row(self, event):
        key = self.table.identify_row(event.y)
        if key:
            self.run(lambda: self.editor(key))

    def dialog(self, title, submit, action="Сохранить"):
        win = tk.Toplevel(self.root, bg=BG)
        win.title(title)
        win.transient(self.root)
        win.resizable(False, False)
        tk.Label(win, text=title, font=(FACE, -19, "bold"), bg=INK, fg="white",
                 anchor="w", padx=20, pady=14).pack(fill="x")
        fields = ttk.Frame(win, padding=(20, 20, 8, 20))
        fields.pack()
        buttons = ttk.Frame(win, padding=(20, 0, 12, 20))
        buttons.pack(fill="x")

        def accept():
            submit()
            win.destroy()

        self.button(buttons, action, accept, "Main.TButton")
        self.button(buttons, "Отмена", win.destroy)
        win.bind("<Return>", lambda e: self.run(accept))
        win.bind("<Escape>", lambda e: win.destroy())

        def center():
            win.update_idletasks()
            x = self.root.winfo_rootx() + (self.root.winfo_width() - win.winfo_reqwidth()) // 2
            y = self.root.winfo_rooty() + (self.root.winfo_height() - win.winfo_reqheight()) // 2
            win.geometry(f"+{max(0, x)}+{max(0, y)}")

        win.after_idle(center)
        win.grab_set()
        return fields

    def editor(self, key=None):
        data = load(self.path)
        old = data["expenses"].get(key, {})
        # У старой покупки можно оставить её прежнюю архивную категорию.
        choices = {c["name"]: i for i, c in enumerate(data["categories"])
                   if c["active"] or i == old.get("category")}
        if not choices:
            raise ValueError("Сначала создайте категорию.")

        def save():
            index = choices[category.get()]
            tx.record(self.path, self.role, when.get(), amount.get(), index, key)
            self.journal()

        fields = self.dialog("Изменить расход" if old else "Новый расход", save)
        day = old.get("day", date.today().isoformat())
        when = field(fields, "Дата (ДД.ММ.ГГГГ)", tx.display_day(day))
        amount = field(fields, "Сумма, ₽", tx.rub(old["amount"]) if old else "")
        ttk.Label(fields, text="Категория").pack(anchor="w", pady=(0, 5))
        category = ttk.Combobox(fields, values=list(choices), state="readonly", width=22)
        category.pack(padx=(0, 12))
        if old:
            category.set(data["categories"][old["category"]]["name"])
        else:
            category.current(0)
        amount.focus_set()

    def delete(self):
        key = self.selected()
        if messagebox.askyesno("Удаление", "Удалить выбранный расход?", parent=self.root):
            tx.remove(self.path, self.role, key)
            self.journal()

    def login(self):
        first = not load(self.path)["admin_key"]

        def enter():
            if first and password.get() != repeat.get():
                raise ValueError("Пароли не совпадают.")
            admin_login(self.path, password.get())
            self.catalog()

        fields = self.dialog("Создание пароля" if first else "Вход администратора",
                             enter, "Создать пароль" if first else "Войти")
        password = field(fields, "Новый пароль" if first else "Пароль", width=26, show="*")
        if first:
            repeat = field(fields, "Повторите пароль", width=26, show="*")
        password.focus_set()

    def catalog(self):
        items = load(self.path)["categories"]
        self.role = "admin"
        self.page("Категории")
        self.button(self.bar, "Создать", partial(self.category, "create"), "Main.TButton", "add")
        actions = {"rename": "Переименовать", "archive": "В архив",
                   "restore": "Из архива", "delete": "Удалить"}
        buttons = {}
        for code, name in actions.items():
            icon = "edit" if code == "rename" else code
            buttons[code] = self.button(self.bar, name, partial(self.category, code), icon=icon)
            buttons[code].state(["disabled"])
        active = sum(item["active"] for item in items)
        groups = {"Действуют": active, "В архиве": len(items) - active}
        self.layout("Справочник категорий", f"Всего: {len(items)}", f"Для покупок: {active}",
                    groups, ("Название", "Состояние"))
        for i, item in enumerate(items):
            self.row(i, item["name"], "Действующая" if item["active"] else "Архив")

        def select(event):
            if self.table.selection():
                archived = not items[int(self.selected())]["active"]
                for code, btn in buttons.items():
                    disabled = (code == "archive" and archived) or (code == "restore" and not archived)
                    btn.config(state="disabled" if disabled else "normal")

        self.table.bind("<<TreeviewSelect>>", select)

    def category(self, action):
        index = None if action == "create" else int(self.selected())
        name = "" if index is None else load(self.path)["categories"][index]["name"]

        def save():
            categories.change(self.path, self.role, action, entry.get(), index)
            self.catalog()

        if action in ("create", "rename"):
            fields = self.dialog("Новая категория" if index is None else "Переименовать", save)
            entry = field(fields, "Название категории", name, width=33)
            entry.focus_set()
            return
        if action in ("delete", "archive"):
            prompt = "Удалить категорию" if action == "delete" else "Перенести в архив"
            if not messagebox.askyesno("Категории", f"{prompt} «{name[:50]}»?", parent=self.root):
                return
        categories.change(self.path, self.role, action, name, index)
        self.catalog()

    def period(self):
        self.page("Отчёт за период")
        today = date.today()
        self.start = field(self.bar, "С даты", today.replace(day=1).strftime("%d.%m.%Y"), 13)
        self.finish = field(self.bar, "По дату", today.strftime("%d.%m.%Y"), 13)
        self.button(self.bar, "Сформировать", self.report, "Main.TButton")
        self.button(self.bar, "За всё время", self.all_dates)
        self.button(self.bar, "Сохранить CSV", self.export, icon="export")
        for entry in [self.start, self.finish]:
            entry.bind("<Return>", lambda e: self.run(self.report))
        self.report()

    def all_dates(self):
        dates = [e["day"] for e in load(self.path)["expenses"].values()] or [date.today().isoformat()]
        for entry, day in [(self.start, min(dates)), (self.finish, max(dates))]:
            entry.delete(0, "end")
            entry.insert(0, tx.display_day(day))
        self.report()

    def report(self):
        try:
            start, end = reports.period(self.role, self.start.get(), self.finish.get())
            groups, days = reports.totals(load(self.path), start, end)
        except (ValueError, OSError):
            if hasattr(self, "panel") and self.panel.winfo_exists():
                self.panel.destroy()
            raise
        total = sum(groups.values())
        self.period_text = f"С {start:%d.%m.%Y} по {end:%d.%m.%Y}"
        detail = self.period_text if groups else "За выбранные даты покупок нет"
        self.layout("Итого за период", total_text(total), detail, groups,
                    ("Категория", "Доля", "Сумма, ₽"), days, start, end)
        for i, name in enumerate(sorted(groups, key=groups.get, reverse=True)):
            percent = f"{groups[name] / total:.1%}".replace(".", ",")
            self.row(i, name, percent, tx.rub(groups[name]))
        return groups

    def export(self):
        groups = self.report()
        if not groups:
            raise ValueError("За выбранные даты нечего сохранять.")
        path = filedialog.asksaveasfilename(parent=self.root, defaultextension=".csv",
                initialfile="Расходы.csv", filetypes=[("Таблица CSV", "*.csv")])
        if path:
            if Path(path).suffix.lower() != ".csv":
                raise ValueError("Выберите файл с расширением .csv")
            reports.write_csv(path, self.period_text, groups)
            messagebox.showinfo("Отчёт", "Отчёт сохранён в CSV.", parent=self.root)


def launch():
    root = tk.Tk()
    folder = Path.home() / "StudentExpenses"
    try:
        folder.mkdir(exist_ok=True)
        with (folder / "session.lock").open("a+b") as lock:
            if os.name == "nt":
                import msvcrt
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            path = folder / "expenses.json"
            backup = folder / "expenses-before-lite.json"
            if path.is_file() and not backup.exists():
                backup.write_bytes(path.read_bytes())
            Window(root, path)
            root.mainloop()
    except OSError as error:
        messagebox.showerror("Ошибка запуска", f"Проверьте доступ к папке и закройте второе окно.\n{error}")
        root.destroy()


if __name__ == "__main__":
    launch()
