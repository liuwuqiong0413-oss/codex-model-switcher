"""Local-only preferences. Installation prompts appear after language selection."""
import tkinter as tk
import winreg
from tkinter import ttk, filedialog
import fluent as mb
from pathlib import Path
import i18n
from i18n import tr
from vault import atomic,read,require,safe
from providers import parse_presets


def system_dark():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as key:
            return not winreg.QueryValueEx(key,'AppsUseLightTheme')[0]
    except OSError:
        return False


def apply_theme(panel):
    mode=read(panel.c.root/"theme")
    panel.mode=mode.decode() if mode in (b'light',b'dark') else "system"
    panel.dark=system_dark() if panel.mode=="system" else panel.mode=="dark"


def language_field(parent):
    box=ttk.Combobox(parent,state='readonly',values=list(i18n.NAMES.values()),font=('Segoe UI',11))
    box.current(list(i18n.NAMES).index(i18n.language))
    box.pack(fill="x",pady=8)
    return box


def welcome(win):
    dialog=tk.Toplevel(win)
    dialog.withdraw()
    dialog.title("Codex Model Switcher")
    dialog.resizable(False,False)
    sheet=mb.Sheet(dialog)
    edge,body=sheet.cardbox(dialog,23)
    edge.pack(padx=sheet.px(11),pady=sheet.px(11))
    head=sheet.row(body,pady=(0,sheet.px(12)))
    sheet.icon(head,"layer",24,sheet.accent).pack(side="left",padx=(0,sheet.px(9)))
    sheet.label(head,"Codex Model Switcher",19,sheet.ink,True).pack(side="left")
    box=language_field(body)
    desc=sheet.label(body,"",14,sheet.sub,wraplength=sheet.px(409))
    desc.pack(fill='x',pady=12)
    accepted=[]
    def accept():
        accepted.append(True)
        dialog.destroy()
    theme=ttk.Style(dialog)
    theme.configure("Continue.TButton",foreground="white",background=sheet.blue,borderwidth=0,padding=10)
    theme.map("Continue.TButton",background=[("active","#264BBD")])
    theme.configure("Cancel.TButton",foreground=sheet.ink,background=sheet.card,borderwidth=0,padding=10)
    ok=ttk.Button(body,command=accept,style="Continue.TButton")
    ok.pack(side="right")
    no=ttk.Button(body,command=dialog.destroy,style="Cancel.TButton")
    no.pack(side="right",padx=10)
    def refresh(*_):
        i18n.select(list(i18n.NAMES)[box.current()])
        desc.config(text=tr('welcome')+('\n\n'+tr('preview') if i18n.language not in ('en-US','zh-CN') else ''))
        ok.config(text=tr('continue'))
        no.config(text=tr('cancel'))
    box.bind("<<ComboboxSelected>>",refresh)
    refresh()
    dialog.bind("<Escape>",lambda _:dialog.destroy())
    sheet.show(win)
    box.focus_set()
    win.wait_window(dialog)
    return bool(accepted)


def preferences(panel):
    w=panel.modal(tr('settings'))
    panel.label(w,tr('language')).pack(anchor='w')
    languages=language_field(w)
    info=panel.label(w,"",12,panel.sub)
    info.pack(anchor="w")
    def review(*_):
        code=list(i18n.NAMES)[languages.current()]
        info.config(text=i18n.read(code)['preview'] if code not in ("zh-CN","en-US") else "")
    languages.bind('<<ComboboxSelected>>',review)
    review()
    panel.label(w,tr('theme')).pack(anchor='w',pady=(12,0))
    modes=("system","light","dark")
    theme=ttk.Combobox(w,values=[tr(k) for k in modes],state='readonly',font=('Segoe UI',11))
    theme.current(modes.index(panel.mode))
    theme.pack(fill="x",pady=8)
    panel.label(w,tr("files"),13,panel.sub,wraplength=panel.px(408),justify='left').pack(anchor='w',pady=12)
    def exchange(export):
        try:
            if export:
                raw=panel.c.providers.export()
                name=filedialog.asksaveasfilename(parent=w,defaultextension=".json",filetypes=[("JSON","*.json")])
                if not name:return
                path=Path(name)
                require(path.suffix.lower()=='.json' and path.name.lower()!='auth.json'
                        and not path.resolve().is_relative_to(panel.c.home)
                        and not path.resolve().is_relative_to(panel.c.root),tr("bad_backup"))
                atomic(path,raw)
            else:
                name=filedialog.askopenfilename(parent=w,filetypes=[("JSON","*.json")])
                if not name:return
                path=Path(name)
                require(path.suffix.lower()=='.json' and path.name.lower()!='auth.json',tr('invalid_import'))
                with path.open('rb') as stream:
                    items=parse_presets(stream.read(262145))
                if not mb.askokcancel(tr('import'),tr('import_body',count=i18n.number(len(items))),parent=w,default='cancel'):return
                panel.c.providers.import_items(items)
            w.destroy()
            panel.render(tr('exported' if export else 'imported'))
        except Exception as exc:
            mb.showerror(tr('settings'),safe(exc),parent=w)
    row=panel.frame(w)
    row.pack(fill="x")
    for key in ("import","export"):
        panel.action(row,tr(key),lambda key=key:exchange(key=='export'),'line').pack(side='left',padx=(0,10))
    def save():
        code=list(i18n.NAMES)[languages.current()]
        atomic(panel.c.root/'language',code.encode())
        atomic(panel.c.root/'theme',modes[theme.current()].encode())
        i18n.select(code)
        apply_theme(panel)
        w.destroy()
        panel.refresh()
    bar=panel.frame(w)
    bar.pack(fill='x',pady=(20,0))
    panel.button(bar,tr('save'),save,True).pack(side='right')
    panel.button(bar,tr('cancel'),w.destroy,flat=True).pack(side='right',padx=8)
