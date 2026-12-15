import i18n
from i18n import tr
from datetime import datetime
from preferences import apply_theme, preferences, welcome, system_dark
from visuals import Design, enable_dpi, scale_for, titlebar, tile, ImageTk
enable_dpi()
import sys
import queue
import threading
import tkinter as tk
from tkinter import ttk, font
import fluent as mb
from dashboard import open_desk, options, today, money, number
from collaboration import draft
from pathlib import Path
import deploy
from config import Config, provider_id
from vault import safe, require, atomic
from providers import PRESETS, EFFORTS, discover, TEMPLATES

TITLE="Codex Model Switcher"
FONT="Microsoft YaHei UI"
BASE=Path(sys.executable).parent if getattr(sys,"frozen",False) else Path(__file__).resolve().parents[1]


def short(s, n=38):
    return s if len(s)<=n else s[:n-1]+"…"


class Panel(Design):
    def __init__(self,win,c):
        self.win,self.c=win,c
        self.scale=scale_for(win)
        i18n.load(c.root)
        apply_theme(self)
        opts=options(c)
        mb.setup(win,self.dark,opts["glass"],opts["blur"])
        self.pending=False
        self.status={}
        self.busy=False
        win.title(TITLE)
        win.bind("<Control-u>",lambda _:open_desk(self) if not win.grab_current() else None)
        win.minsize(self.px(856),self.px(570))
        win.geometry(f"{self.px(952)}x{min(self.px(708),win.winfo_screenheight()-self.px(90))}")
        win.protocol("WM_DELETE_WINDOW",lambda:None if self.busy else win.destroy())
        win.report_callback_exception=lambda _,err,tb:mb.showerror(TITLE,safe(err),parent=win)
        self.render()
        self.theme_job=self.win.after(2500,self.sync_theme)
        win.bind('<Destroy>',lambda event:win.after_cancel(self.theme_job) if event.widget==win else None)
        win.bind('<Control-comma>',lambda _:preferences(self) if not self.win.grab_current() else None)
        win.bind('<Configure>',self.monitor)
        win.bind('<F5>',lambda e:self.refresh() if e.widget.winfo_toplevel()==win and not win.grab_current() else None)

    def sync_theme(self):
        if self.mode=="system" and not self.busy and not self.win.grab_current() and system_dark()!=self.dark:
            apply_theme(self)
            self.render()
        self.theme_job=self.win.after(2500,self.sync_theme)

    def monitor(self,event):
        if event.widget!=self.win or self.busy or self.win.grab_current():return
        ratio=scale_for(self.win)
        if ratio!=self.scale:
            self.scale=ratio
            self.win.minsize(self.px(890),self.px(570))
            self.win.after_idle(self.render)

    def frame(self,parent,bg=None,**kw):
        return tk.Frame(parent,bg=bg or self.card,**kw)

    def label(self,parent,text,size=13,fg=None,bold=False,family=None,**kw):
        return tk.Label(parent,text=text,fg=fg or self.ink,bg=parent.cget('bg'),bd=0,padx=0,pady=0,
                        font=self.font(size,bold,family),**kw)

    def button(self,parent,text,command,main=False,flat=False):
        return self.action(parent,text,command,'primary' if main else 'danger' if tr('delete') in text else 'text' if flat else 'line',
                           width=max(88,len(text)*14+32),height=38)

    def badge(self,parent,kind,size):
        img=ImageTk.PhotoImage(tile(kind,self.px(size)))
        w=tk.Label(parent,image=img,bg=parent['bg'],bd=0)
        w.image=img
        return w

    def render(self,note=None):
        raw,data,_=self.c.load()
        presets=self.c.providers.all()
        for widget in self.win.winfo_children():
            if not isinstance(widget,tk.Toplevel):widget.destroy()
        px=self.px
        self.bg,self.card,self.ink,self.sub,self.line,self.blue,self.tint,self.gold,self.green=mb.DARK if self.dark else mb.LIGHT
        self.accent='#9BB8FF' if self.dark else '#315BD5'
        self.win.config(bg=self.bg)
        if mb.style["dark"]!=self.dark:mb.controls(self.win,self.dark)
        mb.style.update(dark=self.dark)
        mb.material(self.win,self.dark)
        desk=getattr(self,"desk",None)
        if desk and desk.win.winfo_exists():
            if desk.dark!=self.dark:
                desk.win.destroy()
            else:
                desk.draw()
        self.raw=raw
        self.active=data.get("model_provider","openai")
        self.model=data.get("model",tr('auto_model'))
        self.pid=next((k for k,p in presets.items() if self.active==provider_id(k) and self.model==p["model"]),None)
        official=(self.active=="openai" and not data.get("openai_base_url")
                  and "openai" not in data.get("model_providers",{}))
        if official:self.pid="official"
        saved=self.c.records().get("official")
        selected=(saved or {}).get("fields",{}).get("model",tr('auto_model'))
        self.all={"official":dict(name="OpenAI Official",model=self.model if official else selected),**presets}

        header=self.frame(self.win,height=px(70),padx=px(30))
        header.pack(fill="x")
        header.pack_propagate(False)
        self.badge(header,"app",35).pack(side="left",padx=(0,px(12)))
        self.label(header,TITLE,20, family="Segoe UI Semibold").pack(side="left")
        self.frame(header,self.line,width=1,height=px(17)).pack(side='left',padx=px(14))
        self.action(header,tr('settings'),lambda:preferences(self),'plain','sliders').pack(side='right')
        for name,icon,fn in [(tr('light') if self.dark else tr('dark'),"sun" if self.dark else "moon",self.theme),
                             (tr('refresh'),"reload",self.refresh),(tr('history'),"history",self.history)]:
            self.action(header,name,fn,'plain',icon).pack(side="right",padx=px(3))
        self.frame(self.win,self.line,height=1).pack(fill="x")

        foot=self.frame(self.win,self.bg,height=px(52),padx=px(30))
        foot.pack(side="bottom",fill="x")
        foot.pack_propagate(False)
        self.frame(self.win,self.line,height=1).pack(side="bottom",fill="x",padx=px(30))
        self.icon(foot,'file',16).pack(side="left",padx=(0,px(8)))
        self.label(foot,tr('panel')+"  ·  config.toml",13,self.sub,family="Segoe UI").pack(side="left")
        for name,fn in [(tr('uninstall'),self.remove),(tr('guide'),self.guide),(tr('picker'),self.picker)]:
            if name!=tr('uninstall'):
                self.frame(foot,self.line,width=1,height=px(13)).pack(side="right",padx=px(4))
            self.action(foot,name,fn,height=30).pack(side="right")

        body=self.frame(self.win,self.bg)
        body.pack(fill="both",expand=True,padx=px(30),pady=(px(22),0))
        hero_bg='#1D2A44' if self.dark else '#EDF4FF'
        hero=self.panel(body,hero_bg,radius=18,hero=True,height=px(130))
        hero.pack(fill='x')
        hero.pack_propagate(False)
        box=self.frame(hero,hero_bg)
        box.pack(side='left',padx=px(25))
        title=self.frame(box,hero_bg)
        title.pack(anchor='w')
        self.icon(title,'layer',17,self.accent).pack(side='left',padx=(0,px(6)))
        self.label(title,tr('configured'),13,self.accent,True).pack(side='left')
        model=self.frame(box,hero_bg)
        model.pack(anchor='w',pady=(px(4),px(7)))
        self.label(model,short(self.all.get(self.pid,{}).get("name",self.active),17),27,
                   family="Segoe UI Semibold").pack(side="left")
        self.label(model,short(self.model,28),14,self.sub,family="Consolas").pack(side="left",padx=px(13),pady=(px(6),0))
        info=self.frame(box,hero_bg)
        info.pack(anchor='w')
        self.icon(info,'dot',12,"#E39A2B").pack(side='left',padx=(0,px(6)))
        self.label(info,tr('reload' if self.pending else 'unknown'),13,self.sub).pack(side='left')

        bar=self.frame(body,self.bg,height=px(74))
        bar.pack(fill="x")
        bar.pack_propagate(False)
        self.label(bar,tr('providers'),18,bold=True).pack(side="left")
        self.action(bar,tr('add'),lambda:self.edit(None),"line","add",122).pack(side="right")
        try:
            summary=today(self.c)
            if summary["requests"]:
                line=tr("today_usage",n=number(summary["total"]),cost=money(summary["cost"],options(self.c)["currency"]))
                self.label(bar,short(line,60),12,self.sub).pack(side="right",padx=(0,px(16)))
        except Exception:pass
        hint=self.frame(body,self.bg,height=px(47))
        hint.pack(side="bottom",fill="x")
        hint.pack_propagate(False)
        self.icon(hint,'info',16).pack(side='left',padx=(0,px(8)))
        self.note=self.label(hint,note or tr('hint'),13,
                             self.green if note else self.sub,anchor="w")
        self.note.pack(side="left",fill="x")
        region=self.frame(body,self.bg)
        region.pack(fill="both",expand=True)
        canvas=tk.Canvas(region,bg=self.bg,highlightthickness=0)
        scroll=ttk.Scrollbar(region,command=canvas.yview)
        canvas.config(yscrollcommand=scroll.set)
        scroll.pack(side="right",fill="y")
        canvas.pack(side="left",fill="both",expand=True)
        rows=self.frame(canvas,self.bg)
        item=canvas.create_window(0,0,window=rows,anchor="nw")
        def fit(_):
            canvas.itemconfig(item,width=canvas.winfo_width())
            canvas.configure(scrollregion=canvas.bbox("all"))
            if rows.winfo_reqheight()>canvas.winfo_height():
                scroll.pack(side="right",fill="y",before=canvas)
            else:
                scroll.pack_forget()
                canvas.yview_moveto(0)
        canvas.bind("<Configure>",fit)
        rows.bind("<Configure>",fit)
        self.win.bind("<MouseWheel>",lambda e:canvas.yview_scroll(-int(e.delta/120),'units')
                      if rows.winfo_reqheight()>canvas.winfo_height() else None)
        for i,(k,p) in enumerate(self.all.items()):
            self.provider_row(rows,k,p,i)
        self.win.after_idle(lambda:titlebar(self.win,self.dark))

    def provider_row(self,rows,k,p,i):
        px=self.px
        active=k==self.pid
        official=k=='official'
        fill=('#202E48' if self.dark else '#F5F8FF') if active else self.card
        edge=('#648FFF' if self.dark else '#82A6FB') if active else self.line
        row=self.panel(rows,fill,edge,15,height=px(94))
        row.pack(fill='x',pady=(px(12) if i else 0,0))
        row.pack_propagate(False)
        def group(**position):
            sub=self.frame(row,fill)
            sub.place(rely=.5,**position)
            return sub
        left=group(x=px(21),anchor='w')
        self.badge(left,k,46).pack(side="left",padx=(0,px(15)))
        col=self.frame(left,fill)
        col.pack(side='left')
        line=self.frame(col,fill)
        line.pack(anchor='w')
        self.label(line,short(p['name'],16 if k in PRESETS or official else 8),17,
                   family="Segoe UI Semibold").pack(side='left')
        if active:
            chip=self.panel(line,self.tint,radius=10,width=px(79),height=px(23))
            chip.pack(side='left',padx=(px(9),0))
            check=self.icon(chip,'check',13,self.accent)
            check.config(bg=self.tint)
            check.place(x=px(7),rely=.5,anchor='w')
            tag=self.label(chip,tr('selected'),12,self.accent)
            tag.config(bg=self.tint)
            tag.place(x=px(23),rely=.5,anchor='w')
        if k in PRESETS:
            detail=self.frame(col,fill)
            detail.pack(anchor="w",pady=(px(4),0))
            self.label(detail,p["model"],12,self.sub,family="Consolas",anchor="w",
                       width=max(len(item["model"]) for item in PRESETS.values())).pack(side="left")
            icon="chart" if font.Font(font=self.font(12)).measure(tr("usage"))<=px(70) else None
            self.action(detail,tr("usage"),lambda:open_desk(self,preset=k),
                        "soft",icon,width=94,size=12,height=26).pack(side="left",padx=(px(9),0))
        else:
            self.label(col,short(p['model'],26),13,self.sub,family='Consolas').pack(anchor="w",pady=(px(6),0))
        middle=group(relx=.408,anchor='w')
        if official:
            auth,status=tr('login'),tr('managed')
        else:
            level={"low":tr('low'),"medium":tr('medium'),"high":tr('high'),"xhigh":tr('xhigh'),"max":tr('max')}.get(p['effort'],tr('default'))
            auth=tr('effort_prefix')+level
            status=self.status.get(k,tr('untested') if self.c.providers.keyfile(k,p).exists() else tr('no_key'))
        self.label(middle,auth,13).pack(anchor='w')
        s=self.frame(middle,fill)
        s.pack(anchor='w',pady=(px(6),0))
        dot={tr('verified'):self.green,tr('failed'):'#EE6571',tr('no_key'):'#E59D34'}.get(status,'#95A1B4')
        self.icon(s,'dot',11,dot).pack(side='left',padx=(0,px(4)))
        self.label(s,status,12,self.sub).pack(side='left')
        right=group(relx=1,x=-px(20),anchor='e')
        if official:
            self.action(right,tr('login_info'),lambda:mb.showinfo(TITLE,tr('login_help'))).pack(side='left')
        else:
            self.action(right,tr('api'),lambda:self.edit(k),'text','sliders',88).pack(side='left')
            self.action(right,tr('test'),lambda:self.test(k),'text','pulse',92).pack(side='left')
        caption=tr('restore') if official else tr('reapply') if active else tr('switch')
        self.action(right,caption,lambda:self.switch(k),'soft' if active else 'line' if official else 'primary',
                    width=94,height=38).pack(side='left',padx=(px(10),0))

    def theme(self):
        self.dark=not self.dark
        self.mode="dark" if self.dark else "light"
        atomic(self.c.root/"theme",b"dark" if self.dark else b"light")
        self.render()

    def refresh(self):
        self.status.clear()
        self.render()

    def run(self,fn,finish):
        if self.busy:
            return
        self.busy=True
        self.note.config(text=tr('working'),fg=self.sub)
        self.win.attributes("-disabled",True)
        results=queue.Queue()
        def work():
            try:
                results.put((True,fn()))
            except Exception as exc:
                results.put((False,safe(exc)))
        def wait():
            if results.empty():
                return self.win.after(60,wait)
            self.busy=False
            self.win.attributes("-disabled",False)
            self.win.lift()
            ok,value=results.get()
            if ok:
                finish(value)
            else:
                mb.showerror(TITLE,value,parent=self.win)
                self.render()
        threading.Thread(target=work,daemon=True).start()
        wait()

    def switch(self,k):
        if k=="official":
            change=tr('restore_body')
        elif isinstance(k,Path):
            data=self.c.original(k)
            change=tr('rollback_to')+data.get("model_provider","openai")+" / "+data.get("model",tr('default'))
            if data.get("model_provider","openai")!="openai":
                provider=data.get("model_providers",{}).get(data["model_provider"],{})
                change+=tr('third_party')+provider.get("base_url",tr('old_provider'))+tr('charges')
        else:
            p=self.all[k]
            self.c.providers.key(k,p)
            change=tr('switch_body',v0=p['name'],v1=p['model'],v2=p['url'])
        if mb.askokcancel(tr('confirm_switch'),change+tr('backup_note',v0=self.c.path),default="cancel"):
            def finished(_):
                self.pending=True
                self.render(tr('pending'))
            self.run(lambda:self.c.switch(k,self.raw,self.all.get(k)),finished)

    def test(self,k):
        p=self.all[k]
        self.c.providers.key(k,p)
        if not mb.askokcancel(tr('connect'),tr('connect_body',v0=p['url']),default="cancel"):
            return
        def work():
            try:
                return discover(self.c.providers,k,p)
            except Exception as exc:
                return safe(exc)
        def done(value):
            listed=isinstance(value,tuple) and p['model'] in value[0]
            self.status[k]=tr('verified') if listed else tr('failed')
            self.render()
            if not isinstance(value,tuple):
                mb.showerror(tr('list_test'),value)
                return
            ids,ms=value
            w=self.modal(tr('list_test'))
            self.label(w,tr('verified' if listed else 'missing_model'),14,self.green if listed else self.gold).pack(anchor='w')
            self.label(w,i18n.plural("models",len(ids))+"   ·   "+tr("latency",ms=i18n.number(ms)),13,self.sub).pack(anchor='w',pady=10)
            models=tk.Listbox(w,width=52,height=10,font=self.font(14),bg=self.bg,fg=self.ink,bd=0)
            scroll=ttk.Scrollbar(w,command=models.yview)
            models.config(yscrollcommand=scroll.set)
            models.insert('end',*ids) if ids else None
            scroll.pack(side="right",fill="y")
            models.pack(fill="both")
        self.run(work,done)

    def modal(self,title):
        px=self.px
        w=tk.Toplevel(self.win,bg=self.card,padx=px(26),pady=px(22))
        w.withdraw()
        w.title(title)
        w.transient(self.win)
        w.resizable(False,False)
        def center():
            w.update_idletasks()
            x=self.win.winfo_rootx()+(self.win.winfo_width()-w.winfo_reqwidth())//2
            y=self.win.winfo_rooty()+(self.win.winfo_height()-w.winfo_reqheight())//2
            w.geometry(f"+{x}+{y}")
            w.deiconify()
            mb.material(w,self.dark,True)
            w.grab_set()
        w.after_idle(center)
        w.bind("<Escape>",lambda _:w.destroy())
        self.label(w,title,18,bold=True).pack(anchor="w",pady=(0,px(16)))
        return w

    def edit(self,k):
        p=self.all.get(k,{})
        built=k in PRESETS
        px=self.px
        w=self.modal(p['name']+tr('api_title') if k else tr('new'))
        fields={}
        if not k:
            self.label(w,tr('template'),13,self.sub).pack(anchor='w')
            template=ttk.Combobox(w,values=[tr('custom'),*TEMPLATES],state='readonly',font=self.font(14))
            template.current(0)
            template.pack(fill='x',pady=(4,8))
            def fill_template(_):
                service=template.get()
                for field in fields.values():
                    field.delete(0,'end')
                if service in TEMPLATES:
                    fields["name"].insert(0,service)
                    fields["url"].insert(0,TEMPLATES[service])
                fields['model'].focus_set()
            template.bind('<<ComboboxSelected>>',fill_template)
        for title,name in [(tr('name'),"name"),(tr('model'),"model"),(tr('url'),"url"),(tr('key'),"key")]:
            self.label(w,title,13,self.sub).pack(anchor="w")
            static=built and name!="key"
            fill=self.bg if static else self.card
            wrapper=self.panel(w,fill,self.line,9,height=px(39),width=px(426))
            wrapper.pack(fill="x",pady=(px(5),px(12)))
            box=tk.Entry(wrapper,font=self.font(14),bd=0,relief="flat",bg=fill,fg=self.ink,insertbackground=self.ink,
                         readonlybackground=self.bg,show="●" if name=="key" else "",exportselection=False)
            box.insert(0,p.get(name,""))
            if static:
                box.config(state="readonly")
            box.place(x=px(12),rely=.5,relwidth=1,width=-px(24),anchor='w')
            fields[name]=box
        self.label(w,tr('effort'),13,self.sub).pack(anchor="w")
        choices=(("low","high","max") if k=="flash" else ("high","max")) if built else ('default',*EFFORTS)
        effort=tk.StringVar(value=p['effort'] if p.get("effort") in choices else 'default')
        selector=self.frame(w)
        selector.pack(fill="x",pady=(px(6),px(14)))
        levels={code:tr(code) for code in choices}
        def choose(value):
            effort.set(value)
            for child in selector.winfo_children():
                child.destroy()
            for code in choices:
                selected=code==value
                btn=self.action(selector,levels.get(code,code),lambda code=code:choose(code),
                                'soft' if selected else 'line', 'check' if selected else None,76,13,33)
                btn.pack(side='left',padx=(0,px(7)))
        choose(effort.get())
        msg=tr('shared') if built else tr('experimental')
        self.label(w,msg+tr('dpapi_hint'),12,self.sub,justify="left",wraplength=px(430)).pack(anchor="w")
        def save():
            val={n:b.get().strip() for n,b in fields.items()}
            key=val.pop("key")
            val["url"]=val["url"].rstrip("/")
            val["effort"]=effort.get()
            if k==self.pid and val["url"]!=p["url"]:
                return mb.showwarning(TITLE,tr('address_lock'),parent=w)
            if key and not mb.askokcancel(TITLE,tr('store_key')+val["url"],parent=w,default="cancel"):
                return
            self.c.providers.save(k,val,key,p if k else None)
            w.destroy()
            self.refresh()
        def delete():
            require(self.c.load()[1].get("model_provider")!=provider_id(k),tr('delete_lock'))
            if mb.askyesno(tr('delete_provider'),tr('delete_body'),parent=w,default="no"):
                self.c.providers.delete(k)
                w.destroy()
                self.refresh()
        row=self.frame(w)
        row.pack(fill="x",pady=(px(18),0))
        self.button(row,tr('save'),save,True).pack(side="right")
        self.button(row,tr('cancel'),w.destroy,flat=True).pack(side="right",padx=6)
        if k and not built:
            self.button(row,tr('delete_provider'),delete).pack(side="left")

    def history(self):
        w=self.modal(tr('backups'))
        self.label(w,tr('backup_help'),13,self.sub,wraplength=self.px(560),justify='left').pack(anchor="w")
        paths=sorted(self.c.history.glob("*.dpapi"),reverse=True)
        row=self.frame(w)
        row.pack(fill="x",pady=16)
        style=ttk.Style(w)
        style.theme_use("clam")
        style.configure("CMS.Treeview",font=self.font(13),rowheight=self.px(38),
                        background=self.card,fieldbackground=self.card,foreground=self.ink,borderwidth=0)
        style.map("CMS.Treeview",background=[("selected",self.tint)],foreground=[("selected",self.accent)])
        style.configure("CMS.Treeview.Heading",font=self.font(12,True),background=self.bg,foreground=self.sub,
                        padding=self.px(8),borderwidth=0,relief="flat")
        style.map("CMS.Treeview.Heading",background=[("active",self.bg)])
        box=ttk.Treeview(row,columns=('time','model','action'),height=max(3,min(8,len(paths))),style="CMS.Treeview",
                         show='headings',selectmode='browse')
        for key,title,width in [('time',tr('date'),179),('model',tr('previous'),189),('action',tr('action'),210)]:
            box.heading(key,text=title,anchor="w")
            box.column(key,width=self.px(width),anchor="w")
        scroll=ttk.Scrollbar(row,command=box.yview)
        box.config(yscrollcommand=scroll.set)
        if len(paths)>8:
            scroll.pack(side="right",fill="y")
        box.pack(fill="x")
        for path in paths:
            name=path.stem
            label,info=self.c.read_backup(path)
            stamp=i18n.timestamp(datetime.strptime(name,"%Y%m%d-%H%M%S-%f"))
            box.insert("",'end',values=("  "+stamp,"  "+short(info.get('model',tr('default')),21),"  "+short(label,22)))
        if paths:
            box.selection_set(box.get_children()[0])
        def rollback():
            if box.selection():
                path=paths[box.index(box.selection()[0])]
                w.destroy()
                self.switch(path)
        self.button(w,tr('rollback'),rollback,True).pack(side="right")
        self.button(w,tr('close'),w.destroy,flat=True).pack(side="right")

    def guide(self):
        draft(self)

    def picker(self):
        mb.showinfo(tr('menu'),
            tr('menu_help'))

    def remove(self):
        desk=getattr(self,"desk",None)
        if desk and desk.win.winfo_exists():
            if desk.busy:return mb.showinfo(TITLE,tr("working"))
            desk.win.destroy()
        w=self.modal(tr('uninstall_title'))
        self.label(w,tr('remove_body')+str(self.c.path),13,self.sub,justify="left").pack(anchor="w",pady=8)
        choices=[]
        for i,text in enumerate([tr('original'),tr('erase_keys'),tr('erase_history'),tr('erase_usage')]):
            v=tk.BooleanVar(value=i==0)
            choices.append(v)
            tk.Checkbutton(w,text=text,variable=v,font=self.font(14),bg=self.card,fg=self.ink,selectcolor=self.bg,
                           activebackground=self.card,activeforeground=self.ink).pack(anchor="w",pady=7)
        def proceed():
            opts=[v.get() for v in choices]
            if not mb.askokcancel(TITLE,tr('irreversible'),parent=w,default="cancel"):
                return
            w.destroy()
            def end(_):
                mb.showinfo(TITLE,tr('removed'))
                self.win.destroy()
            self.run(lambda:deploy.uninstall(self.c,self.raw,*opts),end)
        self.button(w,tr('remove'),proceed,True).pack(side="right",pady=(14,0))
        self.button(w,tr('cancel'),w.destroy,flat=True).pack(side="right",pady=(14,0))


def main():
    win=tk.Tk()
    win.withdraw()
    try:
        args=sys.argv[1:]
        home=Path(args[1]).resolve() if len(args)==2 and args[0]=="--home" else None
        c=Config(BASE/"CMSHost.exe",home)
        i18n.load(c.root)
        opts=options(c)
        mb.setup(win,system_dark(),opts["glass"],opts["blur"])
        raw=c.load()[0]
        info=deploy.registered(c)
        remove="--uninstall" in args
        if not info:
            require(not remove,tr('no_record'))
            if not welcome(win):return
            if not mb.askokcancel(tr('install'),
                tr('install_body',v0=c.path,v1=BASE),default="cancel"):
                return
            mb.showinfo(TITLE,deploy.install(c,BASE/'market',raw))
            atomic(c.root/'language',i18n.language.encode())
        else:
            require(Path(info["host"])==c.host,tr('launch')+str(Path(info['host']).parent))
        panel=Panel(win,c)
        win.deiconify()
        if remove:
            panel.remove()
        win.mainloop()
    except Exception as exc:
        mb.showerror(TITLE,safe(exc))


if __name__=="__main__":
    main()
