"""Render only our own fixture window using PrintWindow. No screen capture."""
import ctypes as c
import os
import sys
import tempfile
import tkinter as tk
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from ui import Panel
from config import Config

def capture(w,path):
    w.update_idletasks()
    w.update()
    hwnd=w.winfo_id()
    user,gdi=c.windll.user32,c.windll.gdi32
    width,height=w.winfo_width(),w.winfo_height()
    src=user.GetDC(hwnd)
    dst=gdi.CreateCompatibleDC(src)
    bitmap=gdi.CreateCompatibleBitmap(src,width,height)
    old=gdi.SelectObject(dst,bitmap)
    assert user.PrintWindow(hwnd,dst,3)
    data=c.create_string_buffer(width*height*4)
    assert gdi.GetBitmapBits(bitmap,len(data),data)
    image=Image.frombytes("RGB",(width,height),data.raw,"raw","BGRX")
    gdi.SelectObject(dst,old)
    gdi.DeleteObject(bitmap)
    gdi.DeleteDC(dst)
    user.ReleaseDC(hwnd,src)
    image.save(path)

if __name__=='__main__':
    out=ROOT/'.lab'
    out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        demo=Config(sys.executable,Path(d)/'demo',Path(d)/'data')
        demo.home.mkdir()
        demo.path.write_text('model = "gpt-6.3-astra"\n')
        demo.providers.save("flash",demo.providers.all()["flash"],"preview-only")
        demo.validator=lambda _:None
        demo.switch('flash',demo.load()[0])
        (demo.root/'language').write_text(os.getenv('CMS_PREVIEW_LOCALE','en-US'),encoding='utf8')
        (demo.root/'theme').write_bytes(b'light')
        win=tk.Tk()
        ui=Panel(win,demo)
        win.update()
        for theme in ('light','dark'):
            # Use a neutral sample path in distributable screenshots.
            for frame in win.winfo_children():
                for field in frame.winfo_children():
                    if isinstance(field,tk.Label) and field.cget('text').startswith(str(demo.home)[:15]):
                        field.configure(text=r'C:\Users\Demo\.codex\config.toml')
            win.after(220,win.quit)
            win.mainloop()
            capture(win,out/f'{theme}.png')
            ui.theme()
        for name,show in [('settings',lambda:ui.edit('flash')),('custom',lambda:ui.edit(None)),
                          ('history',ui.history),('uninstall',ui.remove)]:
            show()
            win.update()
            modal=win.grab_current()
            capture(modal,out/(name+'.png'))
            modal.destroy()
        win.destroy()
