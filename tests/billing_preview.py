"""Only synthetic data in an isolated home. Capture the fixture windows only."""
from pathlib import Path
from tempfile import TemporaryDirectory
import time
import sys
from unittest.mock import patch
from preview import ROOT,Config,tk,Panel,capture
from billing import balance,Ledger
from layout import children
from i18n import tr
from collaboration import compose
import fluent


def exercise(tmp,lang,theme):
    c=Config(sys.executable,tmp/"demo",tmp/"local",lambda _:None)
    c.home.mkdir()
    c.path.write_text('model = "gpt-6.3-astra"')
    c.providers.save("flash",c.providers.all()["flash"],"preview-fixture")
    (c.root/"language").write_text(lang)
    (c.root/"theme").write_text(theme)
    body=dict(is_available=True,balance_infos=[
        dict(currency="CNY",total_balance="128.45",granted_balance="8.45",topped_up_balance="120.00"),
        dict(currency="USD",total_balance="16.20",granted_balance="0.00",topped_up_balance="16.20")])
    with patch("billing.api",return_value=body):
        balance(c)
    book=Ledger(c.root)
    with book.db() as db:
        for i,n in enumerate([48,70,31,58,82,42,66]):
            report=dict(input_tokens=n*1010,output_tokens=n*195,input_tokens_details=dict(cached_tokens=n*750))
            book.record(db,str(i),"deepseek","deepseek-flash",int(time.time())-86400*i,"mcp","completed",report)
    win=tk.Tk()
    errors=[]
    panel=Panel(win,c)
    win.report_callback_exception=lambda t,e,tb:errors.append(e)
    win.update()
    directory=ROOT/".lab"/"previews"
    directory.mkdir(exist_ok=True,parents=True)
    def save(w,name):
        w.update()
        assert not errors,errors
        capture(w,directory/(lang+"-"+name+".png"))
    save(win,"main")
    links=[b for b in children(win) if isinstance(b,tk.Button) and b["text"].strip()==tr("usage")]
    assert len(links)==2
    links[0].invoke()
    desk=panel.desk
    assert desk.model_filter==("deepseek","deepseek-v4-pro") and not desk.rows
    desk.set("days",30)
    assert not desk.rows and desk.stats["cost"] is None
    desk.set("days",7)
    desk.set("source","codex")
    links[1].invoke()
    assert panel.desk is desk and desk.source=="mcp" and desk.model_filter==("deepseek","deepseek-flash")
    assert desk.rows and all(r["model"]=="deepseek-flash" for r in desk.rows)
    save(desk.win,"dashboard")
    for key in ("details","rates"):
        desk.set("page",key)
        save(desk.win,key)
    desk.set("mini",True)
    save(desk.win,"mini")
    desk.set("mini",False)
    desk.settings()
    save(win.grab_current(),"settings")
    win.grab_current().destroy()
    desk.win.destroy()
    panel.guide()
    save(win.grab_current(),"draft")
    win.grab_current().destroy()
    live=tk.Toplevel(win)
    live.withdraw()
    result=[]
    compose(live,c,"pro","Public sample · 2 + 2","review",result)
    save(live,"consent")
    live.destroy()
    assert not result
    win.after(200,lambda:win.grab_current().destroy())
    assert not fluent.askokcancel("Test","Sample confirmation",parent=win)
    win.destroy()
    print("Billing preview passed",lang,theme)


if __name__=="__main__":
    for lang,theme in [("zh-CN","light"),("en-US","dark")]:
        with TemporaryDirectory() as d:exercise(Path(d),lang,theme)
