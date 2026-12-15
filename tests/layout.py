"""Exercise local layouts and controls on isolated fixtures."""
import tempfile, sys
from pathlib import Path
from unittest.mock import patch
from preview import Panel, Config, tk
from i18n import tr, NAMES


def children(w):
    yield w
    for child in w.winfo_children():
        yield from children(child)


def run(tmp,scale,locale):
    demo=Config(sys.executable,tmp/'demo',tmp/'data',lambda _:None)
    demo.home.mkdir()
    demo.path.write_text('model="gpt-6.3-astra"\n')
    demo.providers.save('flash',demo.providers.all()['flash'],'demo-only')
    demo.switch('flash',demo.load()[0])
    demo.providers.save(None,dict(name="一个特别特别长的供应商名称",model="custom-model-unique",url="https://example.invalid",effort="默认"))
    (demo.root/'language').write_text(locale,encoding='utf8')
    win=tk.Tk()
    win.report_callback_exception=sys.excepthook
    errors=[]
    with patch('ui.scale_for',return_value=scale):
        ui=Panel(win,demo)
        win.report_callback_exception=lambda t,e,tb: errors.append(e)
        win.geometry(f"{ui.px(856)}x{ui.px(570)}")
        def invoke(w,text):
            b=next(b for b in children(w) if isinstance(b,tk.Button) and b['text'].strip()==text)
            b.invoke()
            win.update()
        try:
            for _ in range(2):
                win.update()
                rows=next(w for w in children(win) if isinstance(w,tk.Canvas)).winfo_children()[0]
                assert len(rows.winfo_children())==4
                for idx,card in enumerate(rows.winfo_children()):
                    actions=[w for w in children(card) if isinstance(w,tk.Button) and w["text"].strip()==tr("usage")]
                    assert len(actions)==int(idx in (1,2)),(locale,idx)
                    left,mid,right=card.winfo_children()[1:]
                    assert left.winfo_x()+left.winfo_width()<mid.winfo_x(), ('left',scale,left.winfo_width(),mid.winfo_x())
                    assert mid.winfo_x()+mid.winfo_width()<right.winfo_x(), ('right',scale,mid.winfo_width(),right.winfo_x()-mid.winfo_x())
                invoke(win,tr('api'))
                dlg=win.grab_current()
                invoke(dlg,tr('max'))
                invoke(dlg,tr('cancel'))
                invoke(win,tr('history'))
                invoke(win.grab_current(),tr('close'))
                invoke(win,tr('light' if ui.dark else 'dark'))
                assert not errors,errors
        finally:
            win.destroy()
    print("layout PASS",scale,locale)

if __name__=='__main__':
    for locale in NAMES:
      for factor in ((1,1.25,1.5,2) if locale in ("zh-CN","en-US") else (1,)):
        with tempfile.TemporaryDirectory() as temp:
            run(Path(temp),factor,locale)
