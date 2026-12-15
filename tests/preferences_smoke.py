"""Exercise the language picker and preference persistence on synthetic data."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
from tkinter import ttk
from layout import children, tk, Panel, Config
from preferences import welcome, preferences
import i18n


def choose_language(window):
    box=next(w for w in children(window) if isinstance(w,ttk.Combobox))
    box.current(list(i18n.NAMES).index("en-US"))
    box.event_generate("<<ComboboxSelected>>")
    window.update()
    next(w for w in children(window) if isinstance(w,ttk.Button) and
         w['text']==i18n.english["continue"]).invoke()


def run(tmp):
    config=Config(sys.executable,tmp/"demo",tmp/"data",lambda _:None)
    config.home.mkdir()
    window=tk.Tk()
    window.withdraw()
    window.after(300,lambda:choose_language(window))
    timer=window.after(7000,lambda:window.grab_current().destroy())
    assert welcome(window) and i18n.language=="en-US"
    window.after_cancel(timer)
    assert not config.path.exists()
    config.root.mkdir()
    (config.root/"language").write_text("en-US")
    panel=Panel(window,config)
    window.deiconify()
    window.update()
    preferences(panel)
    window.update()
    dialog=window.grab_current()
    lang,mode=[w for w in children(dialog) if isinstance(w,ttk.Combobox)]
    lang.current(list(i18n.NAMES).index("zh-CN"))
    mode.current(2)
    next(w for w in children(dialog) if isinstance(w,tk.Button) and
         w['text'].strip()==i18n.tr('save')).invoke()
    window.update()
    assert i18n.language=="zh-CN" and panel.dark
    assert (config.root/"language").read_text()=="zh-CN"
    assert (config.root/"theme").read_bytes()==b"dark"
    assert not config.path.exists()
    window.destroy()
    print("First-run language, live language change and preference persistence passed")


if __name__=="__main__":
    with TemporaryDirectory() as d:
        run(Path(d))
