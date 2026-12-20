import calendar
import tkinter as tk
from datetime import date
from functools import partial
from tkinter import ttk

import transactions as tx
from drawing import BG, FACE, INK, MUTED, canvas, framed, icon, label, rect
from visuals import Button


def set_date(field, day):
    field.delete(0, "end")
    field.insert(0, tx.display_day(day))


class Forms:
    """Окна ввода, календарь и сообщения об ошибках."""

    def __init__(self, root):
        self.root = root
        root.title("Личные расходы студента")
        root.geometry("1150x720")
        root.minsize(940, 596)
        root.configure(bg=BG)
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(".", font=(FACE, -15), background=BG, foreground=INK)
        style.configure("TEntry", padding=0, borderwidth=0, background="white", fieldbackground="white")
        style.layout("TEntry",[("Entry.textarea",{"sticky":"nswe"})])
        style.configure("TLabel", foreground="#414e72", font=(FACE,-14,"bold"))

    def run(self, action, *args):
        try:
            action(*args)
        except (ValueError, OSError) as error:
            self.toast(str(error), True)

    def dismiss_notice(self):
        if getattr(self, "notice", None) and self.notice.winfo_exists():
            self.notice.destroy()

    def toast(self, message, error=False):
        host = (self.root.grab_current() or self.root).winfo_toplevel()
        self.dismiss_notice()
        self.notice = box = canvas(host, cursor="hand2")
        width = min(396, max(host.winfo_width()-34, 160))
        item = box.create_text(27,15,anchor="nw",fill="#ffffff",text=message,
                               font=(FACE,-14,"bold"),width=width-65)
        _, _, x2, y2 = box.bbox(item)
        w,h = min(width,x2+36),y2+15
        box.configure(width=w,height=h)
        rect(box,0,0,w,h,INK,11)
        rect(box,11,13,5,h-26,"#ff7994" if error else "#57e1c0",2)
        box.tag_raise(item)
        label(box,w-17,h/2,"×",17,"#c3c9e4",False,"center")
        box.place(relx=1,x=-20,rely=1,y=-18,anchor="se")
        timer = box.after(3500,box.destroy)
        box.bind("<Destroy>",lambda e:box.after_cancel(timer))
        box.bind("<Button-1>",lambda e:box.destroy())

    def ask(self, title, caption, value=None):
        win = self.dialog(title)
        panel = ttk.Frame(win, padding=20)
        panel.pack()
        if value is None:
            ttk.Label(panel, text=caption, wraplength=350).pack()
            return self.prompt(win, panel, "Подтвердить", lambda: True)
        field = self.field(panel, caption, value, 30)
        field.selection_range(0, "end")
        return self.prompt(win, field, "Сохранить", field.get)

    def prompt(self, win, field, action, read):
        def submit():
            win.result = read()
            if win.result is not None:
                win.destroy()

        self.actions(win, field, action, submit)
        self.root.wait_window(win)
        return getattr(win, "result", None)

    def calendar(self, field):
        parent = field.winfo_toplevel()
        win = self.dialog("Выбор даты", parent)
        win.grab_set()
        try:
            current = tx.parse_date(field.get())
        except ValueError:
            current = date.today()
        months = "Январь Февраль Март Апрель Май Июнь Июль Август Сентябрь Октябрь Ноябрь Декабрь".split()

        def close():
            win.destroy()
            if parent != self.root:
                parent.grab_set()
            field.focus_set()

        def choose(day):
            set_date(field, day.isoformat())
            close()

        def render(month):
            for child in win.winfo_children():
                child.destroy()
            year, m = divmod(month, 12)
            bar = tk.Frame(win, bg=INK, padx=10, pady=9)
            bar.pack(fill="x")
            for step, side, sign in [(-1,"left","‹"),(1,"right","›")]:
                arrow = Button(bar,sign,partial(render, month+step),"nav",INK,36,32)
                arrow.pack(side=side)
                arrow.enable(12<=month+step<120000)
            tk.Label(bar,text=f"{months[m]} {year}",bg=INK,fg="white",
                     font=(FACE,-16,"bold")).pack(pady=5)
            panel = tk.Frame(win, bg=BG, padx=12, pady=9)
            panel.pack()
            for col,name in enumerate("Пн Вт Ср Чт Пт Сб Вс".split()):
                tk.Label(panel,text=name,bg=BG,fg=MUTED).grid(row=0,column=col,pady=6)
            for row,week in enumerate(calendar.monthcalendar(year,m+1),1):
                for col,n in enumerate(week):
                    if n:
                        day = date(year,m+1,n)
                        kind = "main" if day==current else "danger" if col>4 else "plain"
                        b = Button(panel,str(n),partial(choose, day),kind,BG,36,36)
                        b.grid(row=row,column=col,padx=2,pady=2)
            Button(win,"Сегодня",lambda:choose(date.today())).pack(pady=(0,12))

        win.protocol("WM_DELETE_WINDOW", close)
        win.bind("<Escape>", lambda e:close())
        render(current.year*12+current.month-1)
        x = max(0,min(field.winfo_rootx(),win.winfo_screenwidth()-350))
        y = max(0,min(field.winfo_rooty()+40,win.winfo_screenheight()-420))
        win.geometry(f"+{x}+{y}")

    def dialog(self, title, parent=None):
        win = tk.Toplevel(parent or self.root, bg=BG)
        win.title(title)
        win.transient(parent or self.root)
        win.resizable(False, False)
        if parent:
            return win
        header = canvas(win, height=56, width=320, bg=INK)
        header.pack(fill="x")
        label(header, 22, 28, title, 19, "white", True)
        tk.Frame(win, bg="#63deca", height=3).pack(fill="x")
        win.bind("<Escape>", lambda event: win.destroy())
        return win

    def actions(self, win, field, label, submit):
        bar = ttk.Frame(win, padding=(22, 0, 22, 18))
        bar.pack(fill="x")
        Button(bar, label, partial(self.run, submit), "main").pack(side="left", padx=(0, 8))
        Button(bar, "Отмена", win.destroy).pack(side="left", padx=(0, 8))
        win.bind("<Return>", lambda event: self.run(submit))
        win.update_idletasks()
        x = self.root.winfo_rootx() + (self.root.winfo_width()-win.winfo_reqwidth())//2
        y = self.root.winfo_rooty() + (self.root.winfo_height()-win.winfo_reqheight())//2
        win.geometry(f"+{max(0,x)}+{max(0,y)}")
        win.grab_set()
        field.focus_set()

    def password(self, first):
        title = "Создание пароля" if first else "Вход администратора"
        win = self.dialog(title)
        entries = []
        labels = ["Новый пароль", "Повторите пароль"] if first else ["Пароль"]
        for label in labels:
            row = ttk.Frame(win, padding=(18, 15, 18, 0))
            row.pack(fill="x")
            entry = self.field(row, label, width=34)
            entry.configure(show="*")
            entries.append(entry)
        notice = tk.Label(win, bg=BG, fg="#a32550", font=(FACE, -14))
        notice.pack(pady=4)

        def read_password():
            value = entries[0].get()
            if not value:
                notice.configure(text="Введите пароль")
            elif first and value != entries[1].get():
                notice.configure(text="Пароли не совпадают")
            else:
                return value

        action = "Создать пароль" if first else "Войти"
        return self.prompt(win, entries[0], action, read_password)

    def field(self, parent, label, value="", width=18):
        box = ttk.Frame(parent)
        box.pack(side="left", padx=(0,4) if label=="С даты" else 4, fill="x", expand=width >= 30)
        ttk.Label(box, text=label).pack(anchor="w")
        date_field = label in ("Дата","С даты","По дату")
        size = 154 if date_field else 164 if label=="Сумма, ₽" else width*9+30
        field = canvas(box, width=size, height=38)
        field.pack(side="left",pady=(4,0),fill="x",expand=True)
        entry = ttk.Entry(field,width=width,font=(FACE,-15))
        entry.insert(0, value)
        entry.place(x=12,rely=.5,anchor="w",relwidth=1,width=-54 if date_field else -24)
        field.bind("<Configure>", lambda e: framed(field, field.focus_get() == entry))
        entry.bind("<FocusIn>", lambda e: framed(field, True))
        entry.bind("<FocusOut>", lambda e: framed(field, False))
        field.bind("<Button-1>",lambda e:entry.focus_set())
        if date_field:
            pick = canvas(field, bg="white", width=28, height=28, cursor="hand2")
            pick.place(relx=1,x=-6,y=5,anchor="ne")
            rect(pick,0,0,28,28,"#f0eeff",8)
            icon(pick,"calendar",5,5)
            pick.bind("<Button-1>",lambda e:self.calendar(entry))
            entry.bind("<F4>",lambda e:self.calendar(entry))
        return entry
