"""Decorations are vector paths rasterized at the physical display resolution."""
from functools import lru_cache
from math import pi, sin, cos
from PIL import Image, ImageDraw, ImageColor, ImageTk
import ctypes as ct
import tkinter as tk
import tkinter.font as fonts


def enable_dpi():
    # Must run before Tk creates any HWND.
    try:
        ct.windll.user32.SetProcessDpiAwarenessContext(ct.c_void_p(-4))
    except AttributeError:
        ct.windll.shcore.SetProcessDpiAwareness(1)


def scale_for(w):
    return (ct.windll.user32.GetDpiForWindow(w.winfo_id()) or 96) / 96


def titlebar(w, dark):
    # Opt into Windows 11's light/dark system frame.
    val=ct.c_int(int(dark))
    hwnd=ct.windll.user32.GetParent(w.winfo_id())
    ct.windll.dwmapi.DwmSetWindowAttribute(hwnd,20,ct.byref(val),ct.sizeof(val))


def blend(a,b,k):
    return tuple(round(x*(1-k)+y*k) for x,y in zip(a,b))


def gradient(size,a,b,horizontal=False):
    a,b=ImageColor.getrgb(a),ImageColor.getrgb(b)
    img=Image.new('RGB',(256,1) if horizontal else (1,256))
    img.putdata([blend(a,b,i/255) for i in range(256)])
    return img.resize(size)


@lru_cache(48)
def tile(kind,size):
    n=size*4
    u=n/48
    colors={'official':('#20C39B','#00836E'),'pro':('#5197FF','#2653E6'),
            'flash':('#A080FF','#6335E4'),'app':('#548FFF','#244FE5')}
    img=gradient((n,n),*colors.get(kind,('#7185A7','#415675'))).convert('RGBA')
    d=ImageDraw.Draw(img,'RGBA')
    def line(points,width=2):
        d.line([(round(x*u),round(y*u)) for x,y in points],fill='white',
               width=round(width*u),joint='curve')
    def poly(points,fill):
        d.polygon([(x*u,y*u) for x,y in points],fill=fill)
    if kind=='app':
        # Two folded routes make an S at small icon sizes.
        poly([(7,20),(17,10),(32,10),(27,16),(19,16),(15,20),(26,20),(20,26),(13,26)],'white')
        poly([(41,28),(31,38),(16,38),(21,32),(29,32),(33,28),(22,28),(28,22),(35,22)],'#BDEEFF')
        poly([(30,18),(36,11),(41,18)],'white')
        poly([(18,30),(12,37),(7,30)],'#BDEEFF')
    elif kind=='official':
        for i in range(6):
            a=i*pi/3
            pts=[]
            for j in range(65):
                t=2*pi*j/64
                x,y=8+7.8*cos(t),5.7*sin(t)
                pts.append((24+x*cos(a)-y*sin(a),24+x*sin(a)+y*cos(a)))
            line(pts,1.85)
    elif kind=='pro':
        for y,col in [(30,'#A9CCFF'),(24,'#D8EAFF'),(18,'white')]:
            poly([(9,y),(24,y-8),(39,y),(24,y+8)],col)
            if y!=18:
                linecol='#3872ED'
                d.line([(9*u,(y-5)*u),(24*u,(y+3)*u),(39*u,(y-5)*u)],fill=linecol,width=round(2*u))
        for y in [18,24]:
            d.line([(9*u,(y+1)*u),(24*u,(y+9)*u),(39*u,(y+1)*u)], fill='#3974EF',width=round(2*u))
    elif kind=='flash':
        poly([(27,8),(11,27),(23,27),(20,40),(37,20),(25,20),(29,8)],'white')
        poly([(23,27),(37,20),(20,40)],'#E3DAFF')
    else:
        line([(17,15),(8,24),(17,33)],2.6)
        line([(31,15),(40,24),(31,33)],2.6)
        line([(27,11),(21,37)],2.4)
    mask=Image.new('L',img.size,0)
    ImageDraw.Draw(mask).rounded_rectangle((0,0,n-1,n-1),radius=round(13*u),fill=255)
    img.putalpha(mask)
    return img.resize((size,size),Image.Resampling.LANCZOS)


@lru_cache(128)
def symbol(name,size,color):
    n=size*4
    img=Image.new('RGBA',(n,n))
    d=ImageDraw.Draw(img)
    def p(x): return round(x*n/24)
    def box(*coords):return tuple(map(p,coords))
    w=p(1.8)
    def line(*coords):
        d.line(box(*coords),fill=color,width=w,joint='curve')
        for x,y in (coords[:2],coords[-2:]):
            d.ellipse(box(x-.85,y-.85,x+.85,y+.85),fill=color)
    def ring(x,y,r):d.ellipse(box(x-r,y-r,x+r,y+r),outline=color,width=w)
    if name=='history':
        d.arc(box(2,2,22,22),-150,158,fill=color,width=w)
        line(2,3,2,8,7,8); line(12,7,12,12,15,14)
    elif name=='reload':
        d.arc(box(2,2,22,22),-40,235,fill=color,width=w)
        line(20,3,20,8,15,8)
    elif name=='moon':
        d.pieslice(box(2,2,22,22),0,360,fill=color)
        d.ellipse(box(9,-2,25,15),fill=(0,0,0,0))
        d.arc(box(4,4,20,20),20,253,fill=(0,0,0,0),width=p(8))
        d.ellipse(box(7,-2,25,17),fill=(0,0,0,0))
        d.arc(box(7,-2,25,17),60,200,fill=color,width=w)
    elif name=='sun':
        ring(12,12,5)
        for a in range(8):
            x,y=cos(a*pi/4),sin(a*pi/4)
            line(12+8*x,12+8*y,12+10*x,12+10*y)
    elif name=='add':
        line(12,4,12,20);line(4,12,20,12)
    elif name=='check':line(4,12,10,18,20,6)
    elif name=='info':
        ring(12,12,10);line(12,11,12,16);line(12,7.5,12,7.6)
    elif name=='file':
        line(14,2,5,2,5,22,19,22,19,7,14,2,14,7,19,7)
        line(9,12,15,12);line(9,16,13,16)
    elif name=='sliders':
        for y,x in [(7,15),(17,9)]:
            line(3,y,x-3,y);line(x+3,y,21,y);ring(x,y,3)
    elif name=='chart':
        line(5,18,5,12);line(11,18,11,5);line(17,18,17,9)
    elif name=='pulse':
        line(2,13,7,13,10,5,14,19,17,11,22,11)
    elif name=='layer':
        line(2,8,12,3,22,8,12,13,2,8);line(2,12,12,17,22,12);line(2,16,12,21,22,16)
    elif name=='dot':d.ellipse(box(5,5,19,19),fill=color)
    return img.resize((size,size),Image.Resampling.LANCZOS)


@lru_cache(6)
def ribbon(width,height,dark):
    """Fine, continuous contour lines using two phase-shifted curves."""
    n=3
    w,h=width*n,height*n
    left,right=('#1D2A44','#243A64') if dark else ('#EDF4FF','#DCEAFF')
    img=gradient((w,h),left,right,True)
    layer=Image.new('RGBA',(w,h))
    d=ImageDraw.Draw(layer)
    for group in range(2):
        for j in range(30):
            k=j/29
            pts=[]
            for i in range(361):
                x=i/360
                if not group:
                    y=.57+.21*cos(7*x+.6*k)+.14*sin(10*x-1.8*k)+.45*(k-.5)
                else:
                    y=.61+.28*sin(6.5*x+1.7*k)+.23*sin(4*x+.3)+.46*(k-.5)
                pts.append((round(x*w),round(y*h)))
            a,b=('#44C7FF','#9384FF') if dark else ('#3480FA','#6454E9')
            tone=blend(ImageColor.getrgb(a),ImageColor.getrgb(b),k if group else k*.45)
            d.line(pts,fill=(*tone,round((95 if dark else 78)+45*sin(k*pi))),
                   width=max(2,round(h/190)),joint='curve')
    fade=Image.new('L',(256,1))
    fade.putdata([round(255*min(1,(x/106)**2)) for x in range(256)])
    waves=Image.alpha_composite(img.convert('RGBA'),layer).convert('RGB')
    return Image.composite(waves,img,fade.resize((w,h))).resize((width,height),Image.Resampling.LANCZOS)


@lru_cache(100)
def surface(width,height,radius,fill,border,stroke):
    # Only supersample the corners. Straight edges stay snapped to pixels.
    img=Image.new('RGBA',(width,height),fill)
    d=ImageDraw.Draw(img)
    if border:
        d.rectangle((0,0,width-1,height-1),outline=border,width=stroke)
    r=min(radius,width//2,height//2)
    if r:
        corner=Image.new('RGBA',(r*8,r*8))
        ImageDraw.Draw(corner).ellipse((0,0,r*8-1,r*8-1),fill=fill,outline=border,width=stroke*4)
        corner=corner.resize((r*2,r*2),Image.Resampling.LANCZOS)
        for x in [0,1]:
            for y in [0,1]:
                img.paste(corner.crop((x*r,y*r,(x+1)*r,(y+1)*r)),((width-r)*x,(height-r)*y))
    return img


class Design:
    def px(self,v):
        return round(v*self.scale)

    def font(self,size=14,bold=False,family=None):
        return (family or "Microsoft YaHei UI",-self.px(size),"bold" if bold else "normal")

    def icon(self,parent,name,size=17,color=None):
        image=ImageTk.PhotoImage(symbol(name,self.px(size),color or self.sub))
        w=tk.Label(parent,image=image,bd=0,bg=parent['bg'])
        w.image=image
        return w

    def panel(self,parent,fill,border=None,radius=14,hero=False,**kw):
        w=tk.Frame(parent,bg=parent['bg'],bd=0,**kw)
        bg=tk.Label(w,bd=0,bg=parent['bg'])
        bg.place(x=0,y=0,relwidth=1,relheight=1)
        def paint(e):
            width,height=e.width,e.height
            if min(width,height)<4:return
            img=surface(width,height,self.px(radius),fill,border,self.px(1) if border else 0)
            if hero:
                img=img.copy()
                rw=round(width*.59)
                from fluent import frost,style,supports_glass
                art=ribbon(rw,height,self.dark)
                if supports_glass() and style["glass"]:
                    layer=frost(rw,height,self.dark,style["glass"],self.px(style["blur"]))
                    art=Image.blend(art,layer,.53)
                alpha=img.getchannel("A")
                img.paste(art,(width-rw,0))
                img.putalpha(alpha)
            bg.image=ImageTk.PhotoImage(img)
            bg.config(image=bg.image)
        w.bind('<Configure>',paint)
        return w

    def action(self,parent,text,fn,style='text',icon=None,width=None,size=13,height=36):
        px=self.px
        base=parent['bg']
        fg=self.sub
        fill,hover,border=base,self.tint,None
        if style=='primary':
            fg,fill,hover='white',self.blue,'#3053DA'
        elif style=='line':
            fg,fill,border=self.ink,self.card,self.line
        elif style=='soft':
            fg,fill,hover=self.accent,self.tint,self.line
        elif style=='danger':
            fg='#FF9595' if self.dark else '#B52D43'
        elif style=='plain':
            fg=self.ink
        font=self.font(size)
        f=fonts.Font(font=font)
        pad=px(22) if icon else 0
        prefix=' '*round(pad/max(1,f.measure(' ')))
        tw=f.measure(prefix+text)
        width=max(px(width),tw+px(12)) if width else tw+px(22)
        def skin(selected=False,focused=False,override=None):
            img=surface(width,px(height),px(9),override or (hover if selected else fill),
                        self.accent if focused else border,max(1,round(self.scale*.8))).copy()
            if icon:
                glyph=symbol(icon,px(17),fg)
                img.alpha_composite(glyph,((width-tw)//2,(px(height)-glyph.height)//2))
            background=Image.new('RGB',img.size,base)
            background.paste(img,mask=img.getchannel('A'))
            return ImageTk.PhotoImage(background)
        images=(skin(),skin(True),skin(True,True))
        b=tk.Button(parent,text=prefix+text,image=images[0],compound='center',command=fn,
                    padx=0,pady=0,bd=0,relief='flat',highlightthickness=0,takefocus=True,
                    bg=base,activebackground=base,fg=fg,activeforeground=fg,font=font,cursor='hand2')
        b.images=images
        def transition(target):
            if getattr(b,'motion',None):
                b.after_cancel(b.motion)
                b.motion=None
            enabled=ct.c_int()
            if (target<2 and not ct.windll.user32.GetSystemMetrics(0x1000)
                    and ct.windll.user32.SystemParametersInfoW(0x1042,0,ct.byref(enabled),0) and enabled.value):
                if not hasattr(b,"half"):
                    a=ImageColor.getrgb(fill)
                    z=ImageColor.getrgb(hover)
                    midpoint='#%02x%02x%02x'%blend(a,z,.5)
                    b.half=skin(True,False,midpoint)
                b.config(image=b.half)
                def finish():
                    b.motion=None
                    b.config(image=images[target])
                b.motion=b.after(55,finish)
            else:b.config(image=images[target])
        b.bind('<Enter>',lambda _:transition(1))
        b.bind('<Leave>',lambda _:transition(2 if b.focus_get()==b else 0))
        b.bind('<FocusIn>',lambda _:transition(2))
        b.bind('<FocusOut>',lambda _:transition(0))
        b.bind('<Return>',lambda _:b.invoke())
        return b
