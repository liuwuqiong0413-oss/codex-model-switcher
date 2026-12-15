"""System backdrop for the native frame. Opaque type on composited Tk surfaces."""
import ctypes as ct
import sys
import tkinter as tk
from tkinter import ttk
import winreg
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFilter, ImageTk
from i18n import tr
from visuals import Design, titlebar, scale_for, tile, surface, symbol

LIGHT=("#F1F5FC","#FFFFFF","#121F39","#536685","#DAE3F3","#345EE7","#E4EDFF","#95551A","#087966")
DARK=("#0E1421","#192235","#F3F6FE","#ABBEDB","#304058","#3467DD","#2B4165","#FFCE7A","#6AD9B6")
style={"dark":False,"glass":60,"blur":26}
owner=None


def supports_glass():
    try:
        if sys.getwindowsversion().build<22621:return False
        user=ct.windll.user32
        if user.GetSystemMetrics(0x1000):return False
        flags=(ct.c_uint*4)(16,0,0,0)
        if not user.SystemParametersInfoW(0x42,16,flags,0) or flags[1]&1:return False
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as key:
            return bool(winreg.QueryValueEx(key,"EnableTransparency")[0])
    except (AttributeError,OSError):
        return False


def material(w,dark,transient=False):
    titlebar(w,dark)
    try:
        hwnd=ct.windll.user32.GetParent(w.winfo_id())
        def attr(key,value):
            return ct.windll.dwmapi.DwmSetWindowAttribute(hwnd,key,ct.byref(ct.c_int(value)),4)
        attr(33,2)
        kind=(3 if transient else 2) if supports_glass() and style['glass'] else 1
        return attr(38,kind)==0 and kind!=1
    except (OSError,AttributeError):
        return False


def setup(win,dark,glass=60,blur=26):
    global owner
    owner=win
    style.update(dark=dark,glass=glass,blur=blur)
    win.iconphoto(True,*[ImageTk.PhotoImage(tile("app",i)) for i in (16,32,48)])
    win.update_idletasks()
    material(win,dark)
    controls(win,dark)


def controls(win,dark):
    bg,card,ink,sub,line,blue,tint,*_ = DARK if dark else LIGHT
    theme=ttk.Style(win)
    if theme.theme_use()!="clam":theme.theme_use("clam")
    theme.configure("TCombobox",background=card,fieldbackground=card,foreground=ink,
                    arrowcolor=sub,padding=5,bordercolor=line,darkcolor=line,lightcolor=card)
    theme.map("TCombobox",fieldbackground=[("readonly",card),("disabled",bg)],
              foreground=[("disabled",sub),("readonly",ink)],selectbackground=[("readonly",tint)],
              selectforeground=[("readonly",ink)],bordercolor=[("focus",blue)])
    theme.configure("TScrollbar",background=line,troughcolor=bg,arrowcolor=sub,borderwidth=0)
    win.option_add("*TCombobox*Listbox.background",card)
    win.option_add("*TCombobox*Listbox.foreground",ink)


@lru_cache(12)
def frost(width,height,dark,level,radius):
    base='#1C2944' if dark else '#EFF5FF'
    img=Image.new('RGB',(width,height),base)
    if level:
        layer=img.copy()
        d=ImageDraw.Draw(layer)
        for x,y,r,c in ((.71,.95,.19,'#4375EF'),(.97,.12,.16,'#9073FA'),(.49,0,.13,'#42CFDA')):
            d.ellipse(((x-r)*width,y*height-r*width,(x+r)*width,y*height+r*width),fill=c)
        layer=layer.filter(ImageFilter.GaussianBlur(radius))
        img=Image.blend(img,layer,level/260)
    return img


@lru_cache(48)
def metric_art(w,h,scale,dark,level,radius,kind,ratio):
    bg,card,ink,sub,line,*_=DARK if dark else LIGHT
    def px(v):return round(v*scale)
    r=px(16)
    layer=surface(w,h-px(5),r,card,line,px(1)).copy()
    alpha=layer.getchannel("A")
    tint=("#5075FF","#0CB6AB","#8655EB")[kind]
    if level:
        art=Image.new("RGBA",layer.size)
        draw=ImageDraw.Draw(art)
        draw.ellipse((w-px(104),-px(64),w+px(110),px(98)),fill=tint+format(round(level*.75),"02x"))
        draw.ellipse((w-px(59),px(41),w+px(38),h+px(3)),fill="#53D7FF"+format(round(level*.7),"02x"))
        layer=Image.alpha_composite(layer,art.filter(ImageFilter.GaussianBlur(px(radius))))
        layer.putalpha(alpha)
    img=Image.new("RGB",(w,h),bg)
    shadow=Image.new("RGBA",img.size)
    ImageDraw.Draw(shadow).rounded_rectangle((px(5),px(6),w-px(5),h-px(3)),radius=r,fill="#13326424")
    shadow=shadow.filter(ImageFilter.GaussianBlur(px(3)))
    img.paste(shadow,mask=shadow.getchannel("A"))
    img.paste(layer,mask=alpha)
    icon=symbol(("layer","pulse","check")[kind],px(17),("#91AFFF","#64DECF","#C1ABFF")[kind] if dark else tint)
    img.paste(icon,(px(15),px(15)),icon)
    if kind==2 and ratio is not None:
        d=ImageDraw.Draw(img)
        box=(w-px(67),px(19),w-px(17),px(69))
        d.ellipse(box,outline=line,width=px(5))
        d.arc(box,-90,-90+float(ratio)*3.6,fill="#AB90FF" if dark else tint,width=px(5))
    return img


class Sheet(Design):
    def __init__(self,w):
        self.win=w
        self.dark=style["dark"]
        self.scale=scale_for(w)
        self.bg,self.card,self.ink,self.sub,self.line,self.blue,self.tint,self.gold,self.green=DARK if self.dark else LIGHT
        self.accent="#A3BDFF" if self.dark else "#3056C4"
        w.config(bg=self.bg)
        w.update_idletasks()
        self.glass=material(w,self.dark,True)
        w.bind("<Escape>",lambda e:w.destroy())

    def frame(self,parent,color=None,**opts):
        return tk.Frame(parent,bg=color or parent['bg'],bd=0,**opts)

    def label(self,parent,text,size=13,color=None,bold=False,**opts):
        return tk.Label(parent,text=text,anchor='w',justify='left',font=self.font(size,bold),
                        padx=0,pady=0,bd=0,bg=parent['bg'],fg=color or self.ink,**opts)

    def row(self,parent,**opts):
        row=self.frame(parent)
        row.pack(fill="x",**opts)
        return row

    def cardbox(self,parent,pad=16,hero=False):
        edge=self.panel(parent,self.card,self.line,16,hero=hero)
        inside=self.frame(edge,self.card)
        inside.pack(padx=self.px(pad),pady=self.px(pad),fill="both",expand=True)
        return edge,inside

    def show(self,parent=None,grab=True):
        w=self.win
        w.update_idletasks()
        x=(w.winfo_screenwidth()-w.winfo_reqwidth())//2
        y=(w.winfo_screenheight()-w.winfo_reqheight())//2
        if parent and parent.winfo_viewable():
            w.transient(parent)
            x=parent.winfo_rootx()+(parent.winfo_width()-w.winfo_reqwidth())//2
            y=parent.winfo_rooty()+(parent.winfo_height()-w.winfo_reqheight())//2
        w.geometry(f"+{max(0,x)}+{max(0,y)}")
        w.deiconify()
        self.glass=material(w,self.dark,True)
        if grab:w.grab_set()
        w.lift()


def prompt(title,message,parent=None,ask=False,error=False,**_):
    parent=parent or owner or tk._default_root
    w=tk.Toplevel(parent)
    w.withdraw()
    w.title(title)
    w.resizable(False,False)
    s=Sheet(w)
    px=s.px
    edge,box=s.cardbox(w,22)
    edge.pack(fill="both",expand=True,padx=px(10),pady=px(10))
    top=s.row(box)
    s.icon(top,"info" if not ask else "layer",22,s.gold if error else s.accent).pack(side="left",padx=(0,px(9)))
    s.label(top,title,17,s.ink,True,wraplength=px(395)).pack(side="left")
    s.label(box,message,14,s.sub,wraplength=px(422)).pack(anchor="w",pady=px(18))
    bar=s.row(box)
    accepted=[]
    def yes():
        accepted.append(True)
        w.destroy()
    button=s.action(bar,tr("confirm" if ask else "close"),yes,"primary",width=96)
    button.pack(side="right")
    if ask:
        button=s.action(bar,tr('cancel'),w.destroy,"line",width=88)
        button.pack(side="right",padx=px(10))
    prev=parent.grab_current()
    s.show(parent)
    button.focus_set()
    parent.wait_window(w)
    if prev and prev.winfo_exists():prev.grab_set()
    return bool(accepted)


def askokcancel(title,message,**kw):return prompt(title,message,ask=True,**kw)
askyesno=askokcancel
showinfo=prompt


def showerror(title,message,**kw):return prompt(title,message,error=True,**kw)
showwarning=showerror
