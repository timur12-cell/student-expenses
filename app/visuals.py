import tkinter as tk
from datetime import date, timedelta
from tkinter import font

from drawing import BG, INK, BLUE, MUTED, MINT, FACE, COLORS, canvas, clear, framed
from drawing import blend, gradient, icon, label, rect, shorten
from transactions import rub


ICONS = {"Добавить расход":"add","Создать":"add","Изменить":"edit",
         "Переименовать":"edit","В архив":"archive","Из архива":"restore",
         "Удалить":"delete","Вход администратора":"lock","Вернуться в журнал":"back",
         "Сохранить CSV":"export","Сохранить":"ok","Войти":"ok"}


def bind_events(widget, events, callback):
    for event in events.split():
        widget.bind(f"<{event}>", callback)


def wheel(widget, scroll, step=1):
    widget.bind("<MouseWheel>", lambda e: scroll(-step if e.delta > 0 else step))
    if widget.tk.call("tk", "windowingsystem") == "x11":
        widget.bind("<Button-4>", lambda e: scroll(-1))
        widget.bind("<Button-5>", lambda e: scroll(1))


class Button(tk.Canvas):
    def __init__(self, parent, text, command, kind="plain", bg=BG, width=None, height=40):
        self.caption, self.command, self.kind = text, command, kind
        self.symbol = ICONS.get(text)
        extra = 26 if self.symbol else 0
        self.w = width or font.Font(family=FACE,size=-14,weight="bold").measure(text)+32+extra
        self.h = height
        super().__init__(parent, width=self.w, height=height, bg=bg,
                         highlightthickness=0, takefocus=True, cursor="hand2")
        self.level = 0
        self.active = True
        self.pressed = False
        self.timer = None
        self.bind("<Destroy>", lambda e: self.after_cancel(self.timer) if self.timer else None)
        self.bind("<ButtonPress-1>", self.press)
        self.bind("<ButtonRelease-1>", self.release)
        bind_events(self, "Enter FocusIn", lambda e: self.fade(5))
        bind_events(self, "Leave FocusOut", lambda e: self.fade(0))
        bind_events(self, "space Return", self.invoke)
        self.paint()

    def enable(self, active):
        self.active = active
        self.configure(cursor="hand2" if active else "arrow", takefocus=active)
        self.paint()

    def press(self, event):
        self.pressed = self.active
        self.paint()

    def release(self, event):
        pressed = self.pressed
        self.pressed = False
        self.paint()
        if pressed and 0 <= event.x < self.w and 0 <= event.y < self.h:
            self.invoke()

    def invoke(self, event=None):
        if self.active:
            self.command()
        return "break"

    def fade(self, target):
        if self.timer:
            self.after_cancel(self.timer)
        self.timer = None
        if self.level != target:
            self.level += 1 if self.level < target else -1
            self.paint()
            self.timer = self.after(16, self.fade, target)

    def paint(self):
        clear(self)
        t = self.level/5
        fg = "#ffffff"
        w,h = self.w,self.h
        if not self.active:
            rect(self,0,0,w,h,"#e7ebf4",9)
            fg = "#75819b"
        elif self.kind=="main":
            if self.pressed:
                rect(self,0,0,w,h,"#392caf",10)
            else:
                gradient(self,0,0,w,h,10,blend("#6756f4","#7868fc",t),
                         blend("#5040d9","#5c4ce6",t))
        elif self.kind in ("nav","current"):
            current = self.kind=="current"
            col = "#303e60" if current else blend(INK,"#2b3959",t)
            rect(self,0,0,w,h,"#39486a" if self.pressed else col,9)
            fg = "#83f0d9" if current else "#e3e9f9"
        else:
            danger = self.kind=="danger"
            edge = "#f4d6df" if danger else "#dce1ef"
            fill = "#ffebef" if danger else "#efefff"
            rect(self,0,0,w,h,blend(edge,"#c3c5ed",t),9)
            rect(self,1,1,w-2,h-2,"#e2e4f6" if self.pressed else blend("#ffffff",fill,t),8)
            fg = "#c32d55" if danger else "#323e60"
        y = h/2+int(self.pressed)
        if self.symbol:
            icon(self,self.symbol+("" if self.active else "-off"),14,y-9)
        label(self,w/2+(12 if self.symbol else 0),y,self.caption,14,fg,True,"center")


def pill(c, x, y, text, color, maximum):
    text = shorten(c.measure, text, maximum-36, 59)
    rect(c, x, y-14, c.measure.measure(text)+34, 28, blend(color,"#ffffff",.87),10)
    rect(c,x+10,y-4,8,8,color,4)
    label(c,x+23,y,text,14,blend(color,INK,.38),True)


class Grid(tk.Canvas):
    """Таблица выводит только строки, которые видны в окне."""
    def __init__(self, parent, columns, select, palette):
        super().__init__(parent, bg=BG, width=250, height=80, highlightthickness=0, takefocus=True)
        self.columns, self.select, self.palette = columns, select, palette
        self.rows = {}
        self.top = 0
        self.key = self.drag = None
        self.measure = font.Font(family=FACE, size=-14, weight="bold")
        self.bind("<Configure>", self.paint)
        self.bind("<Button-1>", self.click)
        self.bind("<B1-Motion>", self.move)
        self.bind("<ButtonRelease-1>", self.release)
        wheel(self, self.scroll, 3)
        self.bind("<Up>", lambda e: self.step(-1))
        self.bind("<Down>", lambda e: self.step(1))

    def clear(self):
        self.rows.clear()
        self.top, self.key, self.drag = 0, None, None

    def step(self, direction):
        if self.rows:
            keys = list(self.rows)
            i = keys.index(self.key)+direction if self.key in self.rows else 0
            i = max(0, min(i, len(keys)-1))
            self.top = min(i, max(self.top, i-self.limit+1))
            self.choose(keys[i])

    def choose(self, key):
        self.key = key
        self.select(key)
        self.paint()

    def scroll(self, steps):
        self.top = min(max(0, self.top+steps), max(0,len(self.rows)-self.limit))
        self.paint()

    def click(self, e):
        self.focus_set()
        if e.x > self.w-18 and len(self.rows)>self.limit:
            self.drag = e.y-self.thumb if self.thumb<=e.y<=self.thumb+self.size else self.size/2
            self.move(e)
            return
        key = self.identify_row(e.y)
        if key is not None:
            self.choose(key)

    def identify_row(self, y):
        i = (y-43)//43
        if 0<=i<self.limit and i+self.top<len(self.rows):
            return list(self.rows)[i+self.top]

    def move(self, e):
        if self.drag is not None:
            pos = (e.y-47-self.drag)/max(1,self.h-56-self.size)
            self.top = round(max(0,min(pos,1))*(len(self.rows)-self.limit))
            self.paint()

    def release(self, e):
        self.drag = None

    def paint(self, event=None):
        self.w, self.h = w, h = self.winfo_width(), self.winfo_height()
        self.limit = max(1,(h-51)//43)
        if w < 50:
            return
        self.top = min(self.top, max(0,len(self.rows)-self.limit))
        clear(self)
        rect(self,0,0,w,h,"white",16)
        gradient(self,0,0,w,43,16,"#e7eafa","#e7eafa",True)
        self.create_line(0,42,w,42,fill="#dce2f2")
        admin = len(self.columns)==2
        second = int(w*(.57 if admin else .42))
        for i,title in enumerate(self.columns):
            label(self,[18,second,w-26][i],21,title,14,"#414e72",True,"e" if i==2 else "w")
        keys = list(self.rows)[self.top:self.top+self.limit]
        for i,key in enumerate(keys):
            y = 65+43*i
            data = self.rows[key]
            fill = "#eeebff" if key==self.key else ("#f8faff" if i%2 else "white")
            rect(self,6,y-20,w-20,40,fill,8)
            if key==self.key:
                rect(self,6,y-14,3,28,BLUE,1)
            for j,v in enumerate(data):
                x = [16,second,w-26][j]
                if self.columns[j] in ("Категория","Название"):
                    pill(self,x,y,v,self.palette.get(v,BLUE),second-20 if not j else w-second-143)
                elif admin:
                    pill(self,x,y,v,MINT if v=="Действующая" else MUTED,w-x-14)
                else:
                    label(self,x,y,v,15,INK,j==2,"e" if j==2 else "w")
        if len(self.rows)>self.limit:
            self.size = max(26, (h-56)*self.limit/len(self.rows))
            self.thumb = 47+(h-56-self.size)*self.top/(len(self.rows)-self.limit)
            rect(self,w-10,47,6,h-56,"#edf0fa",3)
            rect(self,w-10,self.thumb,6,self.size,"#897bed",3)
        if not keys:
            label(self,w/2,(h+43)/2,"Нет записей",15,MUTED,False,"center")


class Trend(tk.Canvas):
    def __init__(self, parent):
        super().__init__(parent, width=340, bg=BG, highlightthickness=0)
        self.step, self.hover_index = 1, None
        self.update_days({})
        self.bind("<Configure>", self.paint)
        self.bind("<Motion>", self.hover)
        self.bind("<Leave>", lambda e: self.paint())
        self.bind("<Button-1>", self.turn)

    def update_days(self, values, first=None, last=None):
        self.values = values
        self.last = last or max(values, default=date.today())
        self.first = first or min(values, default=self.last)
        self.end = self.last
        if values:
            weeks = (self.last - max(values)).days // 7
            self.end -= timedelta(weeks=weeks)
        self.paint()

    def turn(self, e):
        if e.y > 44 or e.x < self.w-80:
            return
        week = timedelta(days=7)
        if e.x >= self.w-44:
            self.end += min(week, self.last-self.end)
        elif self.end-self.first >= week:
            self.end -= week
        self.paint()

    def hover(self, e):
        self.configure(cursor="hand2" if e.y < 44 and e.x >= self.w-80 else "")
        index = int((e.x-12)//self.step) if e.y >= 44 else None
        if index != self.hover_index:
            self.paint(index)

    def paint(self, event=None):
        w, h = self.winfo_width(), self.winfo_height()
        self.w = w
        if w<100 or h<90:
            return
        clear(self)
        rect(self,0,0,w,h,"white",16)
        icon(self,"chart",17,14)
        label(self,44,23,"Расходы по дням",16,INK,True)
        for x,way,active in [(w-60,-1,(self.end-self.first).days>=7),
                              (w-27,1,self.end<self.last)]:
            rect(self,x-13,10,26,26,"#f1efff",8)
            label(self,x,22,"‹" if way<0 else "›",21,BLUE if active else "#a4a8c2",True,"center")
        days = [self.end-timedelta(days=i) for i in range(min(6,(self.end-self.first).days),-1,-1)]
        vals = [self.values.get(day,0) for day in days]
        index = event if isinstance(event,int) and 0<=event<len(days) else None
        self.hover_index = index
        text = days[0].strftime("%d.%m.%Y")+"  /  "+days[-1].strftime("%d.%m.%Y")
        if index is not None:
            text = days[index].strftime("%d.%m.%Y")+"    "+rub(vals[index])+" ₽"
        label(self,18,53,text,14,BLUE if index is not None else MUTED,False)
        base = h-33
        height = max(3,base-90)
        self.step = (w-24)/len(days)
        for i in range(4):
            y = base-height*i/3
            self.create_line(14,y,w-14,y,fill="#e6eaf5",dash=(3,3))
        peak = max(vals)
        for i,day in enumerate(days):
            x = round(12+(i+.5)*self.step)
            size = 2*round(min(21,self.step*.29))
            top = base-round(height*vals[i]/max(peak,1))
            color = MINT if i==index else BLUE if vals[i]==peak else "#8b81ef"
            bar_height = max(3,base-top)
            color = color if vals[i] else "#d9deed"
            gradient(self,x-size//2,base-bar_height,size,bar_height,6,blend(color,"#ffffff",.09),color,True)
            label(self,x,h-16,day.strftime("%d.%m"),12,MUTED,False,"center")
            if vals[i] and h>200:
                amount = rub(vals[i]).removesuffix(",00")
                if len(amount)*7 < self.step:
                    label(self,x,top-12,amount,12,INK,True,"center")
        if not peak:
            label(self,w/2,(base+68)/2,"В эти дни покупок нет",14,MUTED,False,"center")

class CategoryPicker(tk.Canvas):
    """Список категорий в форме расхода."""
    def __init__(self, parent, choices, current, palette, row):
        super().__init__(parent, width=224, height=38, bg=BG,
                         highlightthickness=0, takefocus=True, cursor="hand2")
        self.row = row
        self.dragging = False
        self.names = list(choices)
        self.colors = [palette.get(n, COLORS[i%len(COLORS)]) for n,i in choices.items()]
        self.index = self.names.index(current) if current else 0
        self.measure = font.Font(family=FACE, size=-14, weight="bold")
        self.popup = None
        bind_events(self, "Button-1 space Return Down F4", self.open)
        bind_events(self, "FocusIn FocusOut", self.paint)
        self.paint()

    def get(self):
        return self.names[self.index]

    def paint(self, event=None):
        framed(self, self.popup or self.focus_get() == self)
        pill(self,7,19,self.get(),self.colors[self.index],176)
        rect(self,190,5,28,28,"#f0eeff",8)
        icon(self,"up" if self.popup else "down",195,10)

    def open(self, event=None):
        if self.popup:
            return self.close()
        win = self.winfo_toplevel()
        win.update_idletasks()
        self.before = (win.winfo_width(),win.winfo_height(),win.winfo_x(),win.winfo_y())
        self.limit = min(6,len(self.names))
        self.dragging = False
        self.cursor_row = self.index
        self.top = min(self.index,len(self.names)-self.limit)
        height = 12+38*self.limit
        # Открываем список внутри формы, чтобы он не оказался за окном.
        self.popup = view = canvas(win, height=height, width=220, takefocus=True, cursor="hand2")
        view.pack(after=self.row,fill="x",padx=22,pady=(0,14))
        view.bind("<Configure>",self.draw_rows)
        bind_events(view, "Motion Button-1", self.point)
        view.bind("<B1-Motion>",self.drag)
        wheel(view, self.scroll)
        for key,step in [("Up",-1),("Down",1),("Prior",-self.limit),("Next",self.limit),
                         ("Home",-len(self.names)),("End",len(self.names))]:
            view.bind("<"+key+">",lambda e,n=step:self.move(n))
        bind_events(view, "Return space", lambda e: self.close(True))
        bind_events(view, "Escape F4 Tab", lambda e: self.close())
        self.resize(height+14)
        win.update_idletasks()
        view.focus_set()
        self.paint()
        return "break"

    def resize(self, extra):
        win = self.winfo_toplevel()
        w, h, x, y = self.before
        pos = ""
        if x >= 0 and y >= 0:
            if extra:
                y = max(0, min(y, win.winfo_screenheight()-h-extra-80))
            pos = f"+{x}+{y}"
        win.geometry(f"{w}x{h+extra}{pos}")

    def draw_rows(self,event=None):
        view = self.popup
        if not view:
            return
        w,h = view.winfo_width(),view.winfo_height()
        if w<100:
            return
        clear(view)
        rect(view,0,0,w,h,"#d9deef",12)
        rect(view,1,1,w-2,h-2,"white",11)
        for i in range(self.top,self.top+self.limit):
            y = 25+(i-self.top)*38
            chosen = i==self.index
            if chosen or i==self.cursor_row:
                rect(view,6,y-17,w-22,34,"#edeaff" if chosen else "#f2f5fc",8)
            rect(view,19,y-6,12,12,self.colors[i],6)
            name = shorten(self.measure, self.names[i], w-105, 100)
            label(view,42,y,name,14,BLUE if chosen else INK,chosen)
            if chosen:
                rect(view,w-49,y-10,20,20,BLUE,10)
                icon(view,"check",w-48,y-9)
        if self.limit<len(self.names):
            self.thumb = max(26,round((h-18)*self.limit/len(self.names)))
            self.travel = h-18-self.thumb
            start = self.top*self.travel/(len(self.names)-self.limit)
            rect(view,w-11,9,5,h-18,"#ebedf7",2)
            rect(view,w-11,9+start,5,self.thumb,"#958bf3",2)

    def scroll(self,step):
        self.top = min(max(0,self.top+step),len(self.names)-self.limit)
        self.cursor_row = min(max(self.top,self.cursor_row),self.top+self.limit-1)
        self.draw_rows()
        return "break"

    def move(self,step):
        self.cursor_row = min(len(self.names)-1,max(0,self.cursor_row+step))
        self.top = min(self.cursor_row,max(self.top,self.cursor_row-self.limit+1))
        self.draw_rows()
        return "break"

    def close(self,accept=False):
        if accept:
            self.index = self.cursor_row
        view,self.popup = self.popup,None
        view.destroy()
        self.resize(0)
        self.focus_set()
        self.paint()
        return "break"

    def drag(self,event):
        if self.dragging and self.popup:
            n = len(self.names)-self.limit
            pos = (event.y-9-self.thumb/2)/self.travel
            self.scroll(round(n*pos)-self.top)

    def point(self,event):
        pressed = event.type==tk.EventType.ButtonPress
        if pressed:
            self.dragging = event.x>=self.popup.winfo_width()-16 and self.limit<len(self.names)
            if self.dragging:
                self.drag(event)
                return "break"
        row = (event.y-6)//38
        if 0<=row<self.limit and event.x<self.popup.winfo_width()-16:
            if self.cursor_row!=self.top+row:
                self.move(self.top+row-self.cursor_row)
            if pressed:
                return self.close(True)
