"""Цвета, значки и карточки со статистикой."""
import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageTk, ImageOps, ImageColor
import tkinter as tk
from functools import partial, lru_cache
from itertools import cycle

BG, INK, BLUE = "#f3f5fb", "#17223e", "#5847df"
MUTED, MINT = "#56658a", "#0aac92"
COLORS = [BLUE, MINT, "#ed8429", "#dd467e", "#2878d6", "#9a51c5"]
FACE = "Segoe UI" if os.name == "nt" else "Liberation Sans"


def blend(a, b, t):
    channels = zip(ImageColor.getrgb(a), ImageColor.getrgb(b))
    return "#" + bytes(round(x*(1-t) + y*t) for x, y in channels).hex()


def label(c, x, y, value, size=15, color=INK, bold=False, anchor="w"):
    c.create_text(x, y, text=value, fill=color, anchor=anchor,
                  font=(FACE, -size, "bold" if bold else "normal"))


def shorten(font, text, width, limit):
    text = text if len(text) <= limit else text[:limit-1] + "…"
    while len(text) > 2 and font.measure(text) > width:
        text = text[:-2] + "…"
    return text


def canvas(parent, bg=BG, **options):
    c = tk.Canvas(parent, bg=bg, highlightthickness=0, **options)
    c.images = []
    return c


def framed(c, focus):
    clear(c)
    w = int(c["width"]) if c.winfo_width() < 2 else c.winfo_width()
    rect(c, 0, 0, w, 38, BLUE if focus else "#c7cde6", 10)
    rect(c, 1, 1, w-2, 36, "white", 9)


def clear(c):
    c.delete("all")
    c.images = []


def place(c, x, y, photo):
    c.images.append(photo)  # Tk хранит только имя картинки.
    c.create_image(round(x), round(y), image=photo, anchor="nw")


@lru_cache(maxsize=48)
def tile(root, w, h, radius, top, bottom, flat):
    if top == bottom:
        image = Image.new("RGB", (w, h), top)
    else:
        strip = ImageOps.colorize(Image.linear_gradient("L"), top, bottom)
        image = strip.resize((w, h))
    # Маска в тройном размере сглаживает углы. У столбцов низ прямой.
    mask = Image.new("L", (w*3, h*3))
    end = h*3 - 1 + (radius*3 if flat else 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w*3-1, end), radius*3, fill=255)
    image.putalpha(mask.resize((w, h), Image.Resampling.LANCZOS))
    return ImageTk.PhotoImage(image, master=root)


def gradient(c, x, y, w, h, r=10, a="#4737d6", b="#7960fa", flat=False):
    w, h = max(1, round(w)), max(1, round(h))
    radius = min(r, w//2, h//2)
    place(c, x, y, tile(c._root(), w, h, radius, a, b, flat))


def rect(c,x,y,w,h,col,r=10):
    gradient(c,x,y,w,h,r,col,col)


def card(c,x,y,w,h,col="#ffffff"):
    for pad,color in [(3,"#ecf0f9"),(2,"#e7ebf6"),(1,"#dfe4f2")]:
        rect(c,x-pad,y+1,w+2*pad,h+pad,color,16+pad)
    if col:
        rect(c,x,y,w,h,col,16)


@lru_cache(maxsize=32)
def load_icon(root, name):
    return tk.PhotoImage(master=root, file=Path(__file__).parent / "icons" / (name + ".png"))


def icon(c, name, x, y):
    place(c, x, y, load_icon(c._root(), name))


@lru_cache(maxsize=12)
def ring(root, sectors):
    image = Image.new("RGBA", (480, 480))
    draw = ImageDraw.Draw(image)
    angle = -90
    for share, color in sectors:
        end = angle + 360 * share
        gap = min(1.2, share * 72) if len(sectors) > 1 else 0
        draw.pieslice((8, 8, 471, 471), angle + gap, end - gap, fill=color)
        angle = end
    draw.ellipse((84, 84, 395, 395), fill="white")
    return ImageTk.PhotoImage(image.resize((120, 120), Image.Resampling.LANCZOS), master=root)


def palette(items):
    return {item["name"]: color for item, color in zip(items, cycle(COLORS))}


def draw_cards(c, stats, admin, palette):
    w = c.winfo_width()
    if w < 100 or not stats:
        return
    title, amount, detail, groups = stats
    clear(c)
    split = int(w * 0.44)
    text = partial(label, c)
    card(c,5,3,split-13,174,None)
    gradient(c,5,3,split-13,174,16,"#4738c7","#6652ec")
    card(c,split+8,3,w-split-13,174)
    text(28,36,title,16,"#f3f1ff",True)
    if amount.endswith(" ₽"):
        whole,tail = amount.split(",")
        amount = f"{int(whole):,}".replace(","," ")+","+tail
    # Если сумма не помещается, скрываем картинку.
    size = min(40,int((split-190)/max(1,len(amount)*.60)))
    if size >= 25 and (split >= 445 or len(detail) <= 22):
        art = "files" if admin else "wallet"
        picture = (art+"-small", split-152, 34) if split < 445 else (art, split-185, 22)
        icon(c, *picture)
    else:
        size = min(37,int((split-55)/max(1,len(amount)*.64)))
    text(28,84,amount,size,"white",True)
    icon(c,"folder" if admin else "receipt",28,128)
    text(53,137,detail,15,"#ffffff")
    icon(c,"pie",split+29,16)
    title = "Статус категорий" if admin else "Доли категорий"
    text(split+56,25,title,16,INK,True)
    left = split+44
    total = sum(groups.values())
    items = sorted(groups.items(), key=lambda pair: -pair[1])
    if len(items) > 5:
        items = items[:4]+[("Остальные", sum(v for k, v in items[4:]))]
    limit = min(20, max(9,(w-left-264)//11))
    x = left+60
    sectors = []
    longest = max((len(name) for name, value in items), default=0)
    track = left + 168 + max(116, min(218, longest*10+10))
    bar_width = w - track - 100
    for i, (name, value) in enumerate(items):
        share = value/total
        color = palette.get(name,COLORS[i]) if i<4 or len(groups)<=5 else MUTED
        if admin:
            color = MINT if name=="Действуют" else "#8795ba"
        sectors.append((share,color))
        y = 104 + (i-(len(items)-1)/2)*24
        rect(c,left+150,y-5,10,10,color,5)
        display = name if len(name)<=limit else name[:limit-1]+"…"
        text(left+168, y, display,14,INK,True)
        if bar_width > 46:
            rect(c, track, y-3, bar_width, 6, "#eef1f8", 3)
            rect(c, track, y-3, max(3, round(share*bar_width)), 6, color, 3)
        text(w-24, y, f"{share:.1%}".replace(".", ","), 15, INK, True, "e")
    slices = tuple(sectors) or ((1, "#edf0fa"),)
    place(c, x-60, 44, ring(c._root(), slices))
    count = total if admin else len(groups)
    text(x, 96, str(count), 22, INK, True, "center")
    words = {1: "категория", 2: "категории", 3: "категории", 4: "категории"}
    word = "категорий" if 11 <= count % 100 <= 14 else words.get(count % 10, "категорий")
    text(x, 117, word, 12, INK, False, "center")
    if not items:
        text(left+144, 103, "Пока нет данных", 16)
