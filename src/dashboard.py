"""Local usage dashboard. No traffic until a user approves a balance refresh."""
from datetime import datetime,timedelta
from decimal import Decimal,InvalidOperation
import queue
import threading
from time import time
import tkinter as tk
from tkinter import ttk,filedialog
import webbrowser
import i18n
from i18n import tr
import fluent as ui
from billing import CURRENCIES, Ledger, balance, snapshot, binding, summarize, TTL
from pricing import CATALOG
from providers import PRESETS
from vault import safe, require, seal, unseal

DEFAULTS=dict(currency="CNY",glass=60,blur=26,CNY="10",USD="2")
SOURCES=("mcp","codex","responses")
DAYS=(1,7,30,90)
INTERVALS=(0,5,15,30,60)
DEEPSEEK_MODELS={("deepseek",p["model"]):p["name"] for p in PRESETS.values()}


def options(c):
    try:return dict(DEFAULTS,**unseal(c.root/"display.dpapi",{}))
    except Exception:return DEFAULTS.copy()


def cached(c):
    try:return snapshot(c)
    except Exception:return None


def number(n):
    return i18n.number(n) if n is not None else "—"


def decimal(n):
    if n is None:return "—"
    value=format(Decimal(n),'f')
    if "." in value:
        whole,frac=value.split(".")
        value=whole+"."+frac.rstrip("0").ljust(2,"0")
    if i18n.language[:2] in ("de","fr","ru","pt","es"):value=value.replace(".",",")
    return value


def money(cost,currency):
    return currency+" "+decimal(cost) if cost is not None else "—"


def percent(n):
    return decimal(n.quantize(Decimal("0.1")))+"%" if n is not None else "—"


def stamp(ts):
    return i18n.timestamp(datetime.fromtimestamp(ts))


def wallets(cache):
    if not cache:return "—"
    return "   ·   ".join(money(v[0],k) for k,v in cache["wallets"].items())


def since(days):
    d=datetime.now().date()-timedelta(days=days-1)
    return int(datetime.combine(d,datetime.min.time()).timestamp())


def today(c):
    rows=[r for r in Ledger(c.root).rows(since(1)) if r["source"]=="mcp"]
    return summarize(rows,options(c)["currency"])


def open_desk(panel,mini=False,*,preset=None):
    instance=getattr(panel,"desk",None)
    if not instance or not instance.win.winfo_exists():
        instance=panel.desk=Desk(panel)
    instance.mini=mini
    if preset is not None:
        instance.source="mcp"
        instance.page="summary"
        instance.model_filter=("deepseek",PRESETS[preset]["model"])
    instance.draw()
    instance.show(grab=False)


class Desk(ui.Sheet):
    def __init__(self,panel):
        win=tk.Toplevel(panel.win)
        win.withdraw()
        super().__init__(win)
        self.host_panel=panel
        self.c=panel.c
        self.book=Ledger(self.c.root)
        self.opts=options(self.c)
        self.source="mcp"
        self.days=7
        self.page="summary"
        self.model_filter=None
        self.mini=False
        self.interval=0
        self.next_at=0
        self.auto_key=None
        self.error=""
        self.busy=False
        self.last=0
        self.result=queue.Queue()
        self.job=self.win.after(350,self.tick)
        win.bind("<Destroy>",lambda e:win.after_cancel(self.job) if e.widget==win else None)
        win.title(tr("usage"))
        win.resizable(False,False)
        win.bind("<F5>",lambda _:self.draw())

    def tick(self):
        if self.busy:
            try:
                self.error=self.result.get_nowait()
                self.busy=False
                self.draw()
            except queue.Empty:pass
        elif self.interval and time()>=self.next_at and not self.win.grab_current():
            if self.auto_key!=binding(self.c):
                self.interval=0
                self.error=tr("changed")
                self.draw()
            else:self.fetch(False)
        elif time()-self.last>30 and (self.mini or self.page=="summary") and not self.win.grab_current():
            self.draw()
        self.job=self.win.after(450,self.tick)

    def fetch(self,manual=True):
        if self.busy:return
        if manual and not ui.askokcancel(tr("wallet"),tr("wallet_confirm"),parent=self.win):return
        expected=binding(self.c)
        if not expected:
            self.interval=0
            self.error=tr("save_first")
            self.draw()
            return
        self.busy=True
        self.error=""
        self.next_at=time()+60*self.interval
        self.draw()
        def work():
            try:
                balance(self.c,manual,expected)
                self.result.put("")
            except Exception as exc:self.result.put(safe(exc))
        threading.Thread(target=work,daemon=True).start()

    def combo(self,parent,items,idx,change,width):
        b=ttk.Combobox(parent,values=items,state="readonly",width=width,font=self.font(13))
        b.current(idx)
        b.pack(side="left",padx=(0,self.px(10)))
        b.bind("<<ComboboxSelected>>",lambda _:change(b.current()))
        return b

    def set(self,key,value):
        setattr(self,key,value)
        if key=="source":self.model_filter=None
        self.draw()

    def draw(self):
        self.last=time()
        w=self.win
        self.glass=ui.material(w,self.dark,True)
        for child in w.winfo_children():
            if not isinstance(child,tk.Toplevel):child.destroy()
        self.cache=cached(self.c)
        self.currency=self.opts["currency"]
        self.rows=[r for r in self.book.rows(since(self.days)) if r["source"]==self.source]
        # Preserve a selected model even in an empty period. Never show another
        # model's usage as a fallback for a card with no matching records.
        models={(r["provider"],r["model"]) for r in self.rows}
        if self.source=="mcp":models.update(DEEPSEEK_MODELS)
        if self.model_filter:models.add(self.model_filter)
        self.models=sorted(models)
        if self.model_filter:
            self.rows=[r for r in self.rows if (r["provider"],r["model"])==self.model_filter]
        self.stats=summarize(self.rows,self.currency)
        heading=(DEEPSEEK_MODELS.get(self.model_filter,"DeepSeek")+" · "+tr("usage")
                 if self.source=="mcp" else tr("imported_usage"))
        w.title(heading)
        px=self.px
        w.attributes("-topmost",self.mini)
        wrap=self.frame(w)
        wrap.pack(fill="both",expand=True,padx=px(15 if self.mini else 22),pady=px(14))
        if self.mini:
            self.compact(wrap)
            return
        bar=self.row(wrap)
        self.icon(bar,"pulse",23,self.accent).pack(side="left",padx=(0,px(8)))
        self.label(bar,heading,21,self.ink,True).pack(side="left")
        self.action(bar,tr("mini"),lambda:self.set("mini",True),"line","layer").pack(side="right")
        self.action(bar,tr("billing_settings"),self.settings,"plain","sliders").pack(side="right",padx=px(8))
        nav=self.row(wrap,pady=px(12))
        for key in ("summary","details","rates"):
            self.action(nav,tr(key),lambda k=key:self.set("page",k),
                        "soft" if self.page==key else "text",height=32).pack(side="left",padx=(0,px(4)))
        filters=self.frame(nav)
        filters.pack(side="right")
        def currency(i):
            self.opts["currency"]=CURRENCIES[i]
            seal(self.c.root/"display.dpapi",self.opts)
            self.draw()
        self.combo(filters,[tr("src_"+s) for s in SOURCES],SOURCES.index(self.source),
                   lambda i:self.set("source",SOURCES[i]),17)
        self.combo(filters,[tr("days",n=n) for n in DAYS],DAYS.index(self.days),lambda i:self.set("days",DAYS[i]),9)
        self.combo(filters,CURRENCIES,CURRENCIES.index(self.currency),currency,5)
        frame=self.frame(wrap,width=px(880),height=px(422))
        frame.pack(fill="both",expand=True)
        frame.pack_propagate(False)
        if self.page=="summary":self.summary(frame)
        elif self.page=="details":self.details(frame)
        else:self.rates(frame)
        foot=self.row(wrap,pady=(px(10),0))
        choices=[None]+self.models
        self.combo(foot,[tr("ds_all" if self.source=="mcp" else "all_models")]+[
                       DEEPSEEK_MODELS.get(key," / ".join(key)) for key in self.models],
                   choices.index(self.model_filter),lambda i:self.set("model_filter",choices[i]),25)
        self.label(foot,tr("scope"),12,self.sub,wraplength=px(442)).pack(side="left")
        self.action(foot,tr("import_usage"),self.ingest,"line","file",height=32).pack(side="right")

    def alert(self):
        return self.cache and (not self.cache["available"] or any(
            Decimal(v[0])<Decimal(self.opts[k]) for k,v in self.cache["wallets"].items()))

    def info(self):
        if self.busy:return tr("working")
        if self.error:return self.error
        if not self.cache:return tr("never")
        stale=time()-self.cache["time"]>=TTL
        text=tr("stale_wallet" if stale else "as_of",date=stamp(self.cache["time"]))
        if self.alert():text=tr("low_wallet")+"  ·  "+text
        return text

    def compact(self,wrap):
        px=self.px
        bar=self.row(wrap)
        self.icon(bar,"pulse",18,self.accent).pack(side="left")
        self.label(bar,tr("src_"+self.source),14,self.ink,True).pack(side="left",padx=px(7))
        self.action(bar,tr("expand"),lambda:self.set("mini",False),"soft",height=30).pack(side="right")
        metric=self.row(wrap,pady=(px(10),0))
        metric.columnconfigure(0,weight=1)
        note=DEEPSEEK_MODELS.get(self.model_filter," / ".join(self.model_filter)) if self.model_filter else tr("priced",a=self.stats["priced"],b=self.stats["requests"])
        self.metric(metric,0,tr("days",n=self.days)+"  ·  "+tr("estimate"),money(self.stats["cost"],self.currency),note[:40])
        self.label(wrap,tr("compact_stats",count=number(self.stats["total"]),hit=percent(self.stats["ratio"])),
                   13,self.sub).pack(anchor="w",pady=px(6))
        edge,box=self.cardbox(wrap,12)
        edge.pack(fill="x")
        self.label(box,tr("wallet"),12,self.sub).pack(anchor="w")
        self.label(box,wallets(self.cache),16,self.gold if self.alert() else self.ink,True).pack(anchor="w")
        self.label(box,self.info(),12,self.gold if self.error else self.sub,wraplength=px(318)).pack(anchor="w")
        if self.error and self.cache:
            self.label(box,tr("stale_wallet",date=stamp(self.cache["time"])),12,self.sub).pack(anchor="w")
        self.action(wrap,tr("refresh_wallet"),self.fetch,"line","reload",width=329,height=32).pack(pady=(px(9),0))

    def summary(self,parent):
        px=self.px
        stats=self.stats
        band=self.row(parent)
        for i,(key,value,sub) in enumerate((
                ("estimate",money(stats["cost"],self.currency),tr("priced",a=stats['priced'],b=stats['requests'])),
                ("tokens",number(stats["total"]),tr("input_output",a=number(stats["inp"]),b=number(stats["out"]))),
                ("hit_rate",percent(stats["ratio"]),tr("hits",a=number(stats["hit"]),b=number(stats["miss"]))))):
            band.columnconfigure(i,weight=1,uniform="metrics")
            self.metric(band,i,tr(key),value,sub)
        lower=self.row(parent,pady=(px(7),0))
        edge,col=self.cardbox(lower)
        edge.pack(side="left",fill="both",expand=True,padx=(0,px(10)))
        self.label(col,tr("daily"),15,self.ink,True).pack(anchor="w")
        self.chart(col)
        self.label(col,tr("activity",n=stats["requests"],bad=stats["failures"]),13,self.sub).pack(anchor="w",pady=(px(7),0))
        edge,box=self.cardbox(lower,14)
        edge.pack(side="right",fill="both")
        self.label(box,tr("wallet"),14,self.ink,True).pack(anchor="w")
        if self.cache:
            for code,v in self.cache["wallets"].items():
                self.label(box,money(v[0],code),19,self.gold if self.alert() else self.green,True).pack(anchor="w")
                self.label(box,tr("wallet_parts",a=decimal(v[1]),b=decimal(v[2])),12,self.sub,wraplength=px(320)).pack(anchor="w")
            state=tr("available" if self.cache["available"] else "unavailable")
            self.label(box,state,12,self.green if self.cache["available"] else self.gold).pack(anchor="w")
        else:self.label(box,"—",24,self.sub).pack(anchor="w",pady=px(12))
        self.label(box,self.info(),12,self.gold if self.error or self.alert() else self.sub,
                   wraplength=px(316)).pack(anchor="w",pady=px(5))
        if self.error and self.cache:
            self.label(box,tr("stale_wallet",date=stamp(self.cache["time"])),12,self.sub).pack(anchor="w")
        buttons=self.row(box,pady=(px(7),0))
        self.action(buttons,tr("refresh_wallet"),self.fetch,"primary","reload",width=166,height=33).pack(side="left")
        self.action(buttons,tr("topup"),lambda:webbrowser.open("https://platform.deepseek.com/top_up"),
                    "line",width=142,height=33).pack(side="right",padx=(px(7),0))
        sample=self.row(parent,pady=(px(11),0))
        self.icon(sample,"info",15).pack(side="left",padx=(0,px(5)))
        self.label(sample,tr("partial"),12,self.sub,wraplength=px(810)).pack(side="left")

    def metric(self,band,i,title,value,sub):
        px=self.px
        c=tk.Canvas(band,width=px(282),height=px(115),bg=self.bg,highlightthickness=0)
        c.grid(row=0,column=i,sticky="ew",padx=(0,px(10) if not self.mini and i<2 else 0))
        def paint(e):
            if e.width<px(100):return
            c.delete("all")
            img=ui.metric_art(e.width,e.height,self.scale,self.dark,self.opts["glass"] if self.glass else 0,
                              self.opts["blur"],i,self.stats["ratio"] if i==2 else None)
            c.art=ui.ImageTk.PhotoImage(img)
            c.create_image(0,0,anchor="nw",image=c.art)
            def write(x,y,text,size,color,bold=False):
                obj=c.create_text(px(x),px(y),anchor="nw",text=text,font=self.font(size,bold),fill=color)
                while c.bbox(obj)[2]>e.width-px(8) and size>9:
                    size-=1
                    c.itemconfig(obj,font=self.font(size,bold))
            write(39,14,title,13,self.sub,True)
            write(15,36,value,23,self.accent if i==0 else self.ink,True)
            write(15,79,sub,12,self.sub)
        c.bind("<Configure>",paint)

    def chart(self,col):
        px=self.px
        end=datetime.now().date()
        start=end-timedelta(days=self.days-1)
        values=[None]*self.days
        for r in self.rows:
            i=(datetime.fromtimestamp(r["ts"]).date()-start).days
            if 0<=i<self.days and None not in (r["input"],r["output"]):
                values[i]=(values[i] or 0)+r["input"]+r["output"]
        w,h=px(420),px(155)
        c=tk.Canvas(col,width=w,height=h,highlightthickness=0,bg=self.card)
        c.pack(anchor="w",pady=px(6))
        peak=max((v for v in values if v is not None),default=None)
        if peak is None:
            c.create_text(w//2,h//2,text=tr("no_usage"),fill=self.sub,font=self.font(13),width=w-px(30),justify="center")
            return
        for j in range(4):
            y=px(12)+j*px(36)
            c.create_line(px(60),y,w,y,fill=self.line,dash=(3,4))
            c.create_text(px(56),y,text=number(round(peak*(3-j)/3)),anchor="e",font=self.font(10),fill=self.sub)
        step=(w-px(60))/len(values)
        for i,v in enumerate(values):
            x=px(60)+(i+.5)*step
            if v is not None:
                r=min(px(14),step*.34)
                c.create_rectangle(x-r,px(120)-px(108)*v/max(peak,1),x+r,px(120),fill=self.blue,outline="")
            if i%max(1,(self.days+6)//7)==0:
                c.create_text(x,px(140),text=(start+timedelta(days=i)).strftime("%m/%d"),font=self.font(10),fill=self.sub)

    def details(self,parent):
        px=self.px
        edge,col=self.cardbox(parent)
        edge.pack(fill="both",expand=True)
        style=ttk.Style(self.win)
        style.theme_use("clam")
        style.configure("Bill.Treeview",background=self.card,fieldbackground=self.card,foreground=self.ink,
                        rowheight=px(33),font=self.font(12),borderwidth=0)
        style.configure("Bill.Treeview.Heading",background=self.tint,foreground=self.ink,font=self.font(12,True))
        wrap=self.frame(col)
        wrap.pack(fill="both",expand=True)
        columns=("date","model","status_usage","in_t","out_t","cache","miss_tokens","estimate","version_rate","provider_usage","source_usage")
        t=ttk.Treeview(wrap,show="headings",columns=columns,style="Bill.Treeview",height=10)
        for k,size in zip(columns,(183,164,108,92,92,90,98,143,152,120,150)):
            t.heading(k,text=tr(k))
            t.column(k,width=px(size),stretch=False)
        for axis,side in (("x","bottom"),("y","right")):
            scroll=ttk.Scrollbar(wrap,orient="horizontal" if axis=="x" else "vertical",command=getattr(t,axis+"view"))
            scroll.pack(side=side,fill=axis)
            t.configure(**{axis+"scrollcommand":scroll.set})
        t.pack(fill="both",expand=True)
        for r in self.rows[:1000]:
            t.insert("","end",values=(stamp(r["ts"]),r["model"],tr("state_"+r["status"]),number(r["input"]),
              number(r["output"]),number(r["hit"]),number(r["miss"]),money(r["costs"].get(self.currency),self.currency),
              (r["version"] or "—")+" "+(tr(r["band"]) if r["band"] else ""),r["provider"],tr("src_"+r["source"])))
        self.label(col,tr("row_limit"),12,self.sub).pack(anchor="w",pady=px(6))

    def rates(self,parent):
        px=self.px
        v=CATALOG[-1]
        edge,col=self.cardbox(parent,22)
        edge.pack(fill="both",expand=True)
        self.label(col,"DeepSeek   ·   "+v["version"]+"   ·   "+self.currency,18,self.ink,True).pack(anchor="w")
        self.label(col,tr("rate_basis",date=v["updated"]),13,self.sub).pack(anchor="w",pady=px(10))
        table=self.frame(col)
        table.pack(fill="x",pady=px(8))
        data=[[tr(k) for k in ("model","time_band","cache","miss_tokens","out_t")]]
        for model,pricing in v["rates"].items():
            for band,rates in pricing[self.currency].items():
                data.append([model,tr(band),*(decimal(rate) for rate in rates)])
        for i,row in enumerate(data):
            for j,value in enumerate(row):
                table.columnconfigure(j,weight=1)
                self.label(table,value,14,self.ink if i else self.accent,not i).grid(row=i,column=j,sticky="w",pady=px(7))
        self.label(col,tr("rate_rule"),13,self.sub,wraplength=px(774)).pack(anchor="w",pady=px(9))
        self.action(col,tr("rate_link"),lambda:webbrowser.open(v["sources"][self.currency]),"soft").pack(anchor="w")

    def ingest(self):
        if not ui.askokcancel(tr("import_usage"),tr("read_file"),parent=self.win):return
        name=filedialog.askopenfilename(parent=self.win,filetypes=[("JSON Lines","*.jsonl")])
        if not name:return
        try:
            require(name.lower().endswith(".jsonl"),tr("bad_usage"))
            with open(name,"rb") as f:raw=f.read(16*1024*1024+1)
            n=self.book.ingest(raw)
            self.model_filter=None
            self.source="responses" if b'"response.completed"' in raw and b'"session_meta"' not in raw else "codex"
            self.draw()
            ui.showinfo(tr("import_usage"),tr("added_usage",n=n),parent=self.win)
        except Exception as e:ui.showerror(tr("usage"),safe(e),parent=self.win)

    def settings(self):
        if self.busy:return ui.showinfo(tr("wallet"),tr("working"),parent=self.win)
        w=tk.Toplevel(self.win)
        w.withdraw()
        w.title(tr("billing_settings"))
        s=ui.Sheet(w)
        px=s.px
        edge,box=s.cardbox(w,21)
        edge.pack(padx=px(10),pady=px(10))
        s.label(box,tr("billing_settings"),18,s.ink,True).pack(anchor="w")
        s.label(box,tr("auto_note"),13,s.sub,wraplength=px(435)).pack(anchor="w",pady=px(10))
        row=s.row(box)
        picker=self.combo(row,[tr("off_auto")]+[tr("minutes",n=n) for n in INTERVALS[1:]],
                          INTERVALS.index(self.interval),lambda _:None,17)
        s.label(box,tr("threshold"),13,s.sub).pack(anchor="w",pady=px(10))
        row=s.row(box)
        values={}
        for code in CURRENCIES:
            s.label(row,code).pack(side="left",padx=(0,px(6)))
            entry=tk.Entry(row,width=10,font=s.font(),bg=s.bg,fg=s.ink,insertbackground=s.ink,relief="flat")
            entry.insert(0,self.opts[code])
            entry.pack(side="left",padx=(0,px(16)))
            values[code]=entry
        for key,limit in (("glass",100),("blur",56)):
            s.label(box,tr(key),13,s.sub).pack(anchor="w",pady=(px(10),0))
            values[key]=tk.Scale(box,from_=0,to=limit,orient="horizontal",bg=s.card,fg=s.ink,highlightthickness=0,
                                 troughcolor=s.tint,activebackground=s.accent,bd=0,sliderrelief="flat",relief="flat",
                                 width=px(9),sliderlength=px(19))
            values[key].set(self.opts[key])
            values[key].pack(fill="x")
        s.label(box,tr("material_note"),12,s.sub,wraplength=px(425)).pack(anchor="w",pady=px(8))
        def erase():
            if ui.askokcancel(tr("erase_usage"),tr("erase_note"),parent=w):
                with self.book.db() as db:db.execute("DELETE FROM calls")
                (self.c.root/"wallet.dpapi").unlink(missing_ok=True)
                self.interval=0
                w.destroy()
                self.draw()
        def save():
            interval=INTERVALS[picker.current()]
            if interval and not binding(self.c):return ui.showwarning(tr("wallet"),tr("save_first"),parent=w)
            if interval and not ui.askokcancel(tr("wallet"),tr("wallet_confirm"),parent=w):return
            opts=dict(self.opts)
            try:
                for k,v in values.items():
                    if k in CURRENCIES:
                        n=Decimal(v.get().strip().replace(",","."))
                        if not n.is_finite() or not 0<=n<=10**9:raise InvalidOperation
                        opts[k]=str(n)
                    else:opts[k]=v.get()
            except InvalidOperation:return ui.showwarning(tr("wallet"),tr("number_error"),parent=w)
            seal(self.c.root/"display.dpapi",opts)
            self.opts=opts
            self.auto_key=binding(self.c)
            self.interval=interval
            self.next_at=time()+1
            w.destroy()
            ui.style.update(glass=opts["glass"],blur=opts["blur"])
            self.host_panel.render()
            self.draw()
        row=s.row(box,pady=(px(6),0))
        s.action(row,tr("erase_usage"),erase,"danger").pack(side="left")
        s.action(row,tr("save"),save,"primary",width=95).pack(side="right")
        s.action(row,tr("cancel"),w.destroy).pack(side="right")
        s.show(self.win)
