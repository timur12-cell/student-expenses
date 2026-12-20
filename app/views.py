"""Оформление окон, таблица и две диаграммы."""
import os
import tkinter as tk
from datetime import timedelta
from pathlib import Path
from tkinter import ttk

from PIL import Image, ImageDraw, ImageTk

BG = "#F0F3FA"
INK = "#182440"
FACE = "Segoe UI" if os.name == "nt" else "Liberation Sans"
VIOLET = "#5746DD"
MUTED = "#586888"
COLORS = (VIOLET, "#0EAE98", "#EE943D", "#D45186")
BOLD = (FACE, -15, "bold")


def setup(root):
    root.title("Личные расходы студента")
    root.geometry("1150x720")
    root.minsize(940, 600)
    root.config(bg=BG)
    root.option_add("*TCombobox*Listbox.font", (FACE, -15))
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", font=(FACE, -15), foreground=INK, background=BG)
    for widget in ("TEntry", "TCombobox"):
        style.configure(widget, padding=8, bordercolor="#CBD3E7", arrowsize=16)
        style.map(widget, fieldbackground=[("readonly", "white")], bordercolor=[("focus", VIOLET)])
    style.configure("TButton", font=BOLD, padding=(13, 9), relief="flat", borderwidth=0, width=0)
    for name, normal, hover, pressed, text in [
        ("TButton", "white", "#E1E4FF", "#D0D6FF", INK),
        ("Main.TButton", VIOLET, "#4835C5", "#3925A7", "white"),
        ("Nav.TButton", INK, "#2B395D", "#354571", "white")
    ]:
        style.configure(name, background=normal, foreground=text)
        style.map(name, foreground=[("disabled", "#7B839C")],
                  background=[("disabled", "#E3E7F1"), ("pressed", pressed), ("active", hover)])
    style.configure("Treeview", rowheight=39, background="white", fieldbackground="white",
                    borderwidth=0, bordercolor="white", lightcolor="white", darkcolor="white")
    style.map("Treeview", background=[("selected", "#DAD9FF")], foreground=[("selected", INK)])
    style.configure("Treeview.Heading", font=BOLD, padding=(8, 10), background="#E7E8FC",
                    foreground="#3B3782", relief="flat", borderwidth=0)
    style.configure("Step.TButton", font=(FACE, -21, "bold"), padding=0)
    style.configure("Vertical.TScrollbar", background="#C2C9E2", troughcolor="white", arrowsize=12)
    icons = Path(__file__).with_name("icons")
    return {p.stem: tk.PhotoImage(file=str(p)) for p in icons.glob("*.png")}


def rounded(parent, color="white"):
    """Углы остаются одного размера при растягивании карточки."""
    frame = tk.Frame(parent, bg=color)
    mask = Image.new("RGB", (128, 128), BG)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, 127, 127), radius=64, fill=color)
    mask = mask.resize((32, 32), Image.Resampling.LANCZOS)
    for x, y, anchor in [(0, 0, "nw"), (1, 0, "ne"), (0, 1, "sw"), (1, 1, "se")]:
        corner = mask.crop((16*x, 16*y, 16*x+16, 16*y+16))
        photo = ImageTk.PhotoImage(corner)
        label = tk.Label(frame, image=photo, bd=0, highlightthickness=0)
        label.image = photo
        label.place(relx=x, rely=y, anchor=anchor)
    return frame


def draw_ring(canvas, rows, total):
    # Рисуем крупнее и уменьшаем, чтобы сгладить окружность.
    image = Image.new("RGB", (512, 512), "white")
    draw = ImageDraw.Draw(image)
    bounds = (20, 20, 491, 491)
    draw.ellipse(bounds, fill="#E9EDFA")
    angle = -90
    for i, (_, amount) in enumerate(rows):
        if amount:
            end = angle + 360 * amount / total
            draw.pieslice(bounds, angle, end, fill=COLORS[i])
            angle = end
    draw.ellipse((88, 88, 423, 423), fill="white")
    canvas.ring = ImageTk.PhotoImage(image.resize((128, 128), Image.Resampling.LANCZOS))
    canvas.create_image(64, 64, image=canvas.ring)


def draw_bar(graph, x, base, width, height):
    # Скругляем верх, нижний край оставляем на линии графика.
    image = Image.new("RGB", (width*4, height*4), "white")
    draw = ImageDraw.Draw(image)
    radius = min(9, width // 3, height) * 4
    draw.rounded_rectangle((0, 0, width*4-1, height*4+radius), radius, fill=VIOLET)
    photo = ImageTk.PhotoImage(image.resize((width, height), Image.Resampling.LANCZOS))
    graph.bars.append(photo)
    graph.create_image(round(x), base, image=photo, anchor="s")


def make_table(box, columns):
    title = {"Дата": "Журнал покупок", "Категория": "Расходы по категориям", "Название": "Категории"}
    inner = tk.Frame(box, bg="white")
    inner.pack(fill="both", expand=True, padx=6, pady=(4, 12))
    box = inner
    tk.Label(box, text=title[columns[0]], bg="white", fg=INK, font=(FACE, -17, "bold"),
             padx=10, pady=11, anchor="w").pack(fill="x")
    table = ttk.Treeview(box, show="headings", columns=columns, selectmode="browse")
    scroll = ttk.Scrollbar(box, command=table.yview)
    table.configure(yscrollcommand=scroll.set)
    for col in columns:
        anchor = "e" if col.startswith("Сумма") else "w"
        table.heading(col, text=col, anchor=anchor)
        table.column(col, anchor=anchor, width=170 if col == "Сумма, ₽" else 125, minwidth=80)
    table.tag_configure("odd", background="#F5F8FD")
    table.tag_configure("even", background="white")
    scroll.pack(side="right", fill="y")
    table.pack(fill="both", expand=True)
    return table


def cards(panel, title, value, detail, groups, icons, role):
    strip = tk.Frame(panel, height=158, bg=BG)
    strip.pack(fill="x")
    left = rounded(strip, VIOLET)
    left.place(relwidth=.43, width=-8, relheight=1)
    admin = role == "admin"
    if len(value) < 11:
        picture = icons["files" if admin else "wallet"]
        tk.Label(left, bg=VIOLET, image=picture).place(relx=1, x=-16, rely=.5, anchor="e")
    for y, text, size, weight in [(27, title, 16, "bold"), (76, value, 34 if len(value) < 11 else 28, "bold"),
                                  (128, detail, 15, "normal")]:
        tk.Label(left, text=text, fg="white", bg=VIOLET, font=(FACE, -size, weight)).place(x=19, y=y, anchor="w")

    right = rounded(strip)
    right.place(relx=.43, x=8, relwidth=.57, width=-8, relheight=1)
    heading = "Статус категорий" if admin else "Доли категорий"
    tk.Label(right, text="  " + heading, font=BOLD, bg="white", fg=INK,
             image=icons["pie"], compound="left").place(x=156, y=15)
    ring = tk.Canvas(right, bg="white", highlightthickness=0, width=128, height=128)
    ring.place(x=13, y=15)

    total = sum(groups.values())
    if not total:
        draw_ring(ring, [], 0)
        ring.create_text(64, 64, text="0", fill=MUTED, font=(FACE, -24, "bold"))
        tk.Label(right, text="Пока нет данных", bg="white", fg=MUTED).place(x=156, y=70)
        return
    rows = sorted(groups.items(), key=lambda item: -item[1])
    if len(rows) > 4:
        rows = rows[:3] + [("Остальные", sum(amount for name, amount in rows[3:]))]
    draw_ring(ring, rows, total)
    for i, (name, amount) in enumerate(rows):
        share = amount / total
        color = COLORS[i]
        y = 55 + i * 26
        label = name if len(name) <= 20 else name[:18] + "…"
        tk.Label(right, text="●", bg="white", fg=color, font=BOLD).place(x=156, y=y, anchor="w")
        tk.Label(right, text=label, bg="white", fg=INK, font=(FACE, -15),
                 anchor="w").place(x=179, y=y, relwidth=1, width=-263, anchor="w")
        stat = str(amount) if admin else f"{share:.1%}".replace(".", ",")
        tk.Label(right, text=stat, bg="white", fg=INK, font=BOLD).place(relx=1, x=-21, y=y, anchor="e")
    number = total if admin else len(groups)
    ring.create_text(64, 56, text=number, fill=INK, font=(FACE, -24, "bold"))
    word = "категорий"
    if number % 100 not in (11, 12, 13, 14):
        if number % 10 == 1:
            word = "категория"
        elif number % 10 in (2, 3, 4):
            word = "категории"
    ring.create_text(64, 80, text="всего" if admin else word, fill=INK, font=(FACE, -13))


def chart(parent, days, start, end):
    """На графике видно до семи дней. Стрелки переключают недели."""
    box = rounded(parent)
    box.place(relx=.60, x=8, relwidth=.40, width=-8, relheight=1)
    tk.Label(box, text="Расходы по дням", bg="white", fg=INK,
             font=(FACE, -17, "bold")).place(x=16, y=12)
    graph = tk.Canvas(box, bg="white", highlightthickness=0)
    graph.place(x=4, y=46, relwidth=1, width=-8, relheight=1, height=-55)
    if not days:
        tk.Label(box, text="Нет покупок за этот период", bg="white", fg=MUTED,
                 font=(FACE, -15)).place(relx=.5, rely=.5, anchor="center")
        return
    first = start or min(days)
    last = end or max(days)
    pages = (last - first).days // 7
    page = (last - max(days)).days // 7

    def turn(step):
        nonlocal page
        page += step
        draw()

    def draw(event=None):
        graph.delete("all")
        graph.bars = []
        width, height = graph.winfo_width(), graph.winfo_height()
        right = last - timedelta(days=page * 7)
        left = right - timedelta(days=min(6, (right - first).days))
        prev.config(state="disabled" if page == pages else "normal")
        nxt.config(state="disabled" if page == 0 else "normal")
        graph.create_text(18, 12, text=f"{left:%d.%m.%Y}   /   {right:%d.%m.%Y}",
                          anchor="w", fill=VIOLET, font=(FACE, -14, "bold"))
        dates = [left + timedelta(days=i) for i in range((right - left).days + 1)]
        peak = max(1, max(days.get(day, 0) for day in dates))
        step = (width - 20) / len(dates)
        base = height - 38
        for line in range(4):
            y = base - line * (base - 59) / 3
            graph.create_line(16, y, width-16, y, fill="#DAE1F2", dash=(4, 4))
        for i, day in enumerate(dates):
            x = 10 + (i + .5) * step
            amount = days.get(day, 0)
            graph.create_text(x, base+18, text=day.strftime("%d.%m"), font=(FACE, -13), fill=MUTED)
            if amount:
                y = base - max(2, (base - 59) * amount / peak)
                bar_width = max(2, min(46, round(step * .58)))
                draw_bar(graph, x, base, bar_width, round(base - y))
                text = f"{amount/100:.2f}".rstrip("0").rstrip(".").replace(".", ",")
                if len(text) > 6 and amount < 100000:
                    text = f"{amount/100:.1f}".replace(".", ",")
                elif len(text) > 6:
                    for unit, factor in [("млрд", 10**11), ("млн", 10**8), ("тыс", 10**5)]:
                        if amount >= factor:
                            text = f"{amount/factor:.1f}".removesuffix(".0").replace(".", ",") + " " + unit
                            break
                graph.create_text(x, y-13, text=text, font=(FACE, -12, "bold"), fill=INK)

    prev = ttk.Button(box, style="Step.TButton", text="‹", command=lambda: turn(1))
    nxt = ttk.Button(box, style="Step.TButton", text="›", command=lambda: turn(-1))
    prev.place(relx=1, x=-84, y=6, width=34, height=34)
    nxt.place(relx=1, x=-46, y=6, width=34, height=34)
    graph.bind("<Configure>", draw)
