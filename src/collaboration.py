"""Draft locally in the panel. Only the live MCP approval can authorize a POST."""
import tkinter as tk
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText
from decimal import Decimal
from datetime import datetime,timezone
import fluent as ui
from providers import PRESETS,SENSITIVE
from dashboard import cached,options,money,wallets,stamp
from preferences import apply_theme
from pricing import quote
from i18n import tr
from visuals import enable_dpi

MODES=("analysis","review","compare","custom","code")


def consent(c,pid,text,task):
    enable_dpi()
    w=tk.Tk()
    w.withdraw()
    root=ui.Sheet(w)
    root.c=c
    apply_theme(root)
    opts=options(c)
    ui.setup(w,root.dark,opts["glass"],opts["blur"])
    result=[]
    compose(w,c,pid,text,task,result)
    w.after(55000,w.destroy)
    w.mainloop()
    return result[0] if result else None


def draft(panel):
    w=tk.Toplevel(panel.win)
    w.withdraw()
    compose(w,panel.c,"flash","","analysis",None,panel)


def compose(w,c,pid,text,task,result,panel=None):
    live=result is not None
    w.title(tr("consent" if live else "collab"))
    s=ui.Sheet(w)
    px=s.px
    w.resizable(True,True)
    outer=s.frame(w)
    outer.pack(fill="both",expand=True,padx=px(19),pady=px(15))
    head=s.row(outer)
    s.icon(head,"layer",22,s.accent).pack(side="left")
    s.label(head,w.title(),20,s.ink,True).pack(side="left",padx=px(9))
    config=c.load()[1]
    name=config.get("model",tr("default"))
    provider=config.get("model_provider","openai")
    if config.get("openai_base_url") or "openai" in config.get("model_providers",{}):provider=tr("unverified")
    s.label(outer,tr("lead",model=provider+" / "+name),13,s.sub,wraplength=px(657)).pack(anchor="w",pady=px(7))
    edge,box=s.cardbox(outer,14)
    edge.pack(fill="x")
    row=s.row(box)
    s.label(row,tr("aux"),13,s.sub).pack(side="left")
    selected=tk.StringVar(w,value=pid)
    buttons={}
    key=c.providers.keyfile(pid,PRESETS[pid]).exists()
    status=s.label(row,"",13,s.sub)
    status.pack(side="right")
    def select(k):
        selected.set(k)
        for code,b in buttons.items():
            b.config(fg=s.accent if code==k else s.sub,text=("✓  " if code==k else "    ")+PRESETS[code]["name"])
        status.config(text=(getattr(panel,"status",{}).get(k,tr("untested")) if key else tr("no_key")))
        estimate()
    for k,p in PRESETS.items():
        b=s.action(row,p["name"],lambda k=k:select(k),"soft",width=155)
        b.pack(side="left",padx=(px(9),0))
        buttons[k]=b
    row=s.row(box,pady=(px(11),0))
    mode=ttk.Combobox(row,values=[tr("mode_"+k) for k in MODES],font=s.font(13),
                      state="disabled" if live else "readonly",width=21)
    mode.current(MODES.index(task))
    mode.pack(side="left")
    cache=cached(c)
    last=" · "+stamp(cache["time"]) if cache else ""
    s.label(row,tr("wallet")+"  "+wallets(cache)+last,12,s.sub,wraplength=px(402)).pack(side="right")
    s.label(outer,tr("inspect" if live else "draft_help"),13,s.ink,True,wraplength=px(654)).pack(anchor="w",pady=px(9))
    controls=s.row(outer,side="bottom",pady=(px(8),0))
    hint=s.label(outer,tr("destination" if live else "draft_note"),12,s.gold,wraplength=px(650))
    hint.pack(side="bottom",anchor="w",pady=px(4))
    rates=s.row(outer,side="bottom",pady=px(6))
    s.label(rates,tr("budget"),12,s.sub).pack(side="left")
    entries=[]
    for _ in range(2):
        field=tk.Entry(rates,width=8,relief="flat",bg=s.card,fg=s.ink,insertbackground=s.ink,font=s.font(14))
        field.pack(side="left",padx=px(5),ipady=px(4))
        entries.append(field)
    estimate_label=s.label(rates,"",12,s.accent,True)
    estimate_label.pack(side="right")
    currency=options(c)["currency"]
    def estimate(*_):
        amount=None
        if all(e.get().isascii() and e.get().isdigit() and len(e.get())<=7 for e in entries):
            inp,out=[int(e.get()) for e in entries]
            _,_,prices=quote("deepseek",PRESETS[selected.get()]["model"],datetime.now(timezone.utc),(0,inp,out))
            if currency in prices:amount=Decimal(prices[currency])
        estimate_label.config(text=tr("estimate")+"  "+money(amount,currency))
    for e in entries:e.bind("<KeyRelease>",estimate)
    select(pid)
    editor=ScrolledText(outer,wrap="word",width=77,height=9,bd=0,relief="flat",bg=s.card,fg=s.ink,
                        insertbackground=s.ink,padx=px(14),pady=px(11),font=s.font(14))
    editor.pack(fill="both",expand=True)
    editor.insert("1.0",text)
    if live:editor.config(state="disabled")
    editor.bind("<Tab>",lambda e:(controls.winfo_children()[-1].focus_set(),"break")[1])
    def accept():
        if live:
            result.append(selected.get())
            w.destroy()
            return
        body=editor.get("1.0","end-1c")
        if not body.strip() or len(body)>12000 or SENSITIVE.search(body) or not all(
                x.isprintable() or x in "\n\r\t" for x in body):
            return ui.showwarning(tr("collab"),tr("redact"),parent=w)
        request=tr("instruction",model=selected.get(),task=MODES[mode.current()],text=body)
        if not ui.askokcancel(tr("copy_draft"),tr("copy_note"),parent=w):return
        w.clipboard_clear()
        w.clipboard_append(request)
        hint.config(text=tr("copied"))
    s.action(controls,tr("send" if live else "copy_draft"),accept,"primary",width=178).pack(side="right")
    decline=s.action(controls,tr("reject" if live else "cancel"),w.destroy,"line",width=110)
    decline.pack(side="right",padx=px(10))
    s.label(controls,tr("once" if live else "local_draft"),12,s.sub).pack(side="left")
    s.show(panel.win if panel else None,grab=not live)
    decline.focus_set()
