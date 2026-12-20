import os
import tkinter as tk
from datetime import date
from functools import partial
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import categories
import reports
import transactions as tx
from storage import load, admin_login
from drawing import BG, INK, FACE, canvas, draw_cards, icon, palette
from forms import Forms, set_date
from visuals import Grid, Button, Trend, CategoryPicker


class Window(Forms):
    def __init__(self, root, path):
        super().__init__(root)
        self.path = path
        self.role, self.page = "student", "Журнал"
        self.run(self.show)

    def switch(self):
        if self.role == "admin":
            self.role = "student"
            return self.open("Журнал")
        password = self.password(not load(self.path)["admin_key"])
        if password is not None:
            admin_login(self.path, password)
            self.role = "admin"
            self.open("Категории")

    def button(self, text, action, primary=False):
        kind = "main" if primary else "danger" if text=="Удалить" else "plain"
        button = Button(self.bar, text, partial(self.run, action), kind)
        low = self.page == "Отчёт"
        button.pack(side="left",anchor="s" if low else "center",padx=(4 if low else 0,8))
        if text in ("Удалить","Изменить","Переименовать","В архив","Из архива"):
            self.pending.append(button)
            button.enable(False)
        return button

    def open(self, page):
        self.page = page
        self.show()

    def show(self):
        self.dismiss_notice()
        for child in self.root.winfo_children():
            if not isinstance(child, tk.Toplevel):
                child.destroy()
        self.pending = []
        head = tk.Frame(self.root, bg=INK, height=68, padx=26, pady=14)
        head.pack(fill="x")
        logo = canvas(head, width=38, height=36, bg=INK)
        logo.pack(side="left")
        icon(logo,"brand",1,1)
        tk.Label(head, text="Личные расходы", font=(FACE, -21, "bold"),
                 bg=INK, fg="white").pack(side="left", padx=(10, 32))
        admin = self.role == "admin"
        if not admin:
            for page, title in [("Журнал", "Журнал"), ("Отчёт", "Отчёт за период")]:
                active = self.page == page
                Button(head,title,partial(self.run, self.open, page),
                       "current" if active else "nav", INK).pack(side="left",padx=2)
        title = "Вернуться в журнал" if admin else "Вход администратора"
        Button(head,title,partial(self.run, self.switch),"nav",INK).pack(side="right")
        self.body = body = ttk.Frame(self.root, padding=(28, 20))
        head.pack_propagate(False)
        self.body.place(y=68,relwidth=1,relheight=1,height=-68)
        def slide(y):
            body.place_configure(y=68+y)
            if y:
                body.timer = body.after(16,slide,int(y*.68))
        body.bind("<Destroy>", lambda e: body.after_cancel(body.timer))
        slide(14)
        self.bar = ttk.Frame(self.body)
        self.bar.pack(fill="x", padx=5, pady=(0, 14))
        pages = {"Категории": self.catalog, "Журнал": self.journal, "Отчёт": self.period}
        pages[self.page]()

    def grid(self, columns, items=()):
        self.cards = canvas(self.body, height=187)
        self.cards.pack(fill="x", pady=(0, 12))
        self.stats = None
        self.cards.bind("<Configure>", self.draw)
        self.title = tk.Label(self.body, bg=BG, fg=INK, font=(FACE, -20, "bold"))
        self.title.pack(anchor="w", padx=5, pady=(0, 12))

        def select(key):
            archived = self.role == "admin" and self.table.rows[key][1] == "Архив"
            states = {"В архив": not archived, "Из архива": archived}
            for button in self.pending:
                button.enable(states.get(button.caption, True))
        lower = tk.Frame(self.body, bg=BG)
        lower.pack(fill="both", expand=True, padx=5)
        self.palette = palette(items)
        self.table = Grid(lower, columns, select, self.palette)
        if self.role=="student":
            self.table.place(relwidth=.60,width=-8,relheight=1)
            self.trend = Trend(lower)
            self.trend.place(relx=.60,x=8,relwidth=.40,width=-8,relheight=1)
        else:
            self.table.pack(fill="both",expand=True)

    def draw(self, event=None):
        draw_cards(self.cards, self.stats, self.role == "admin", self.palette)

    def dashboard(self, title, amount, detail, groups, section):
        self.title.config(text=section)
        self.stats = title, amount, detail, groups
        self.table.paint()
        self.draw()

    def journal(self):
        add = self.button("Добавить расход", self.editor, True)
        self.button("Изменить", lambda: self.editor(self.table.key))
        self.button("Удалить", self.delete)
        data = load(self.path)
        rows = data["expenses"]
        self.grid(("Дата", "Категория", "Сумма, ₽"), data["categories"])
        groups, days = reports.totals(data)
        for key, item in sorted(rows.items(), key=lambda pair: pair[1]["day"], reverse=True):
            name = data["categories"][item["category"]]["name"]
            self.table.rows[key] = (tx.display_day(item["day"]), name, tx.rub(item["amount"]))
        section = "Журнал покупок" if rows else "Добавьте первую покупку"
        if not any(c["active"] for c in data["categories"]):
            add.enable(False)
            section = "Для новых покупок создайте категорию в режиме администратора"
        self.dashboard("Расходы за всё время", tx.rub(sum(groups.values()))+" ₽",
                       f"Покупок в журнале: {len(rows)}", groups, section)
        self.trend.update_days(days)
        self.table.bind("<Double-1>", self.edit_row)

    def edit_row(self, event):
        key = self.table.identify_row(event.y)
        if key and event.x<self.table.w-18:
            self.run(self.editor, key)

    def catalog(self):
        actions = {"Создать": "create", "Переименовать": "rename", "В архив": "archive",
                   "Из архива": "restore", "Удалить": "delete"}
        for title, action in actions.items():
            self.button(title, partial(self.category, action), action == "create")
        items = load(self.path)["categories"]
        active = sum(item["active"] for item in items)
        groups = {"Действуют": active, "В архиве": len(items)-active}
        self.grid(("Название", "Состояние"), items)
        for index, item in enumerate(items):
            status = "Действующая" if item["active"] else "Архив"
            self.table.rows[str(index)] = (item["name"], status)
        self.dashboard("Справочник категорий", f"Всего: {len(items)}",
                       f"Для покупок: {active}",
                       {k:v for k,v in groups.items() if v}, "Категории расходов")

    def period(self):
        today = date.today()
        self.start = self.field(self.bar, "С даты", today.replace(day=1).strftime("%d.%m.%Y"), 12)
        self.finish = self.field(self.bar, "По дату", today.strftime("%d.%m.%Y"), 12)
        self.button("Сформировать", self.report, True)
        self.button("За всё время", self.all_dates)
        self.button("Сохранить CSV", self.export)
        self.grid(("Категория", "Доля", "Сумма, ₽"))
        for field in (self.start, self.finish):
            field.bind("<Return>", lambda e: self.run(self.report))
        self.report()

    def all_dates(self):
        dates = [r["day"] for r in load(self.path)["expenses"].values()] or [date.today().isoformat()]
        for field, day in [(self.start, min(dates)), (self.finish, max(dates))]:
            set_date(field, day)
        self.report()

    def report(self):
        self.table.clear()
        try:
            first, last = reports.period(self.role, self.start.get(), self.finish.get())
            data = load(self.path)
            groups, days = reports.totals(data, first, last)
        except (ValueError, OSError):
            self.trend.update_days({})
            self.dashboard("Период", "Проверьте даты", "Формат ДД.ММ.ГГГГ", {}, "Нет расчёта")
            raise
        self.palette = self.table.palette = palette(data["categories"])
        total = sum(groups.values())
        for i, (name, value) in enumerate(sorted(groups.items(), key=lambda p: -p[1])):
            self.table.rows[str(i)] = (name, f"{value/total:.1%}".replace(".", ","), tx.rub(value))
        title = "По категориям" if groups else "Нет покупок за период. Попробуйте «За всё время»"
        dates = f"С {first:%d.%m.%Y} по {last:%d.%m.%Y}"
        self.dashboard("Итого за период", tx.rub(total)+" ₽", dates, groups, title)
        self.trend.update_days(days, first, last)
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
            reports.write_csv(path, self.stats[2], groups)
            self.toast("Отчёт сохранён в CSV")

    def category(self, action):
        index = None if action == "create" else int(self.table.key)
        name = self.table.rows[str(index)][0] if index is not None else ""
        title = name if len(name) <= 55 else name[:54]+"…"
        if action in ("create", "rename"):
            prompt = "Переименовать категорию" if name else "Новая категория"
            name = self.ask(prompt, "Название категории", name)
            if name is None:
                return
        elif action == "delete":
            if any(row["category"] == index for row in load(self.path)["expenses"].values()):
                raise ValueError(f"В «{title}» есть покупки. Перенесите их в другую категорию или используйте архив.")
            if not self.ask("Удаление категории", f"Удалить «{title}» без возможности восстановления?"):
                return
        elif action == "archive":
            if not self.ask("В архив", f"Убрать «{title}» из списка новых покупок? Старые расходы сохранятся."):
                return
        categories.change(self.path, self.role, action, name, index)
        self.show()
        messages = {"archive":"Категория в архиве", "restore":"Категория снова доступна",
                    "delete":"Категория удалена"}
        self.toast(messages.get(action,"Категория сохранена"))

    def editor(self, key=None):
        data = load(self.path)
        old = data["expenses"].get(key, {})
        choices = {item["name"]: i for i, item in enumerate(data["categories"])
                   if item["active"] or i == old.get("category")}
        if not choices:
            raise ValueError("Сначала администратор должен создать категорию.")
        win = self.dialog("Изменить расход" if old else "Новый расход")
        frame = ttk.Frame(win, padding=(18, 22))
        frame.pack()
        when = self.field(frame, "Дата", tx.display_day(old.get("day", date.today().isoformat())))
        amount = self.field(frame, "Сумма, ₽", tx.rub(old["amount"]) if old else "")
        box = ttk.Frame(frame)
        box.pack(side="left", padx=4)
        ttk.Label(box, text="Категория").pack(anchor="w")
        initial = data["categories"][old["category"]]["name"] if old else None
        choice = CategoryPicker(box, choices, initial, self.palette, frame)
        choice.pack(pady=(4,0))

        def commit():
            tx.record(self.path, self.role, when.get(), amount.get(), choices[choice.get()], key)
            win.destroy()
            self.show()
            self.toast("Расход изменён" if old else "Расход добавлен")

        self.actions(win, amount, "Сохранить", commit)

    def delete(self):
        key = self.table.key
        if self.ask("Удаление", "Удалить выбранный расход?"):
            tx.remove(self.path, self.role, key)
            self.show()
            self.toast("Расход удалён")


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
            backup = folder / "expenses-backup.json"
            if path.is_file() and not backup.exists():
                backup.write_bytes(path.read_bytes())
            Window(root, path)
            root.mainloop()
    except OSError as error:
        messagebox.showerror("Ошибка запуска", f"Проверьте доступ к папке и закройте второе окно.\n{error}")
        root.destroy()


if __name__ == "__main__":
    launch()
