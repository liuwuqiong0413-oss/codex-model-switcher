"""Local catalogs only. Data and protocol identifiers never use translated labels."""
import ctypes as ct
import json
import sys
from pathlib import Path

BASE = (Path(sys._MEIPASS) if getattr(sys, "frozen", False) else Path(__file__).resolve().parents[1]) / "locales"
NAMES = {"en-US":"English","zh-CN":"简体中文","zh-TW":"繁體中文","ja-JP":"日本語",
         "ko-KR":"한국어","de-DE":"Deutsch","fr-FR":"Français","es-ES":"Español",
         "ru-RU":"Русский","pt-BR":"Português (Brasil)"}


def read(code):
    return json.loads((BASE / (code + ".json")).read_text("utf8"))


def detect():
    buf=ct.create_unicode_buffer(85)
    if sys.platform=="win32":
        k=ct.windll.kernel32
        k.LCIDToLocaleName(k.GetUserDefaultUILanguage(),buf,85,0)
    tag=buf.value
    if tag in ("zh-HK","zh-MO","zh-Hant"): return "zh-TW"
    return next((c for c in NAMES if tag[:2]==c[:2]),"en-US")


english=read("en-US")
language="en-US"
messages=english


def select(code):
    global language,messages
    language=code if code in NAMES else "en-US"
    try:
        messages=read(language)
    except (OSError,ValueError):
        messages=english


def load(root):
    try:
        select((root/"language").read_text("utf8").strip())
    except (OSError,ValueError):
        select(detect())


def tr(key,**values):
    text=messages.get(key) or english[key]
    return text.format_map(values)


def number(n):
    sep={"de":"." ,"fr":"\u202f","pt":".","ru":"\u00a0","es":"."}.get(language[:2],",")
    return format(int(n),",").replace(",",sep)


def plural(key,n):
    lang=language[:2]
    form="one" if n==1 or (n==0 and lang in ("fr","pt")) else "other"
    if lang=="ru":
        form=("one" if n%10==1 and n%100!=11 else "few" if 2<=n%10<=4 and not 12<=n%100<=14 else "many")
    if lang in ("zh","ja","ko"):form="other"
    selected=key+"."+form
    return tr(selected if selected in messages else key+".other",count=number(n))


def timestamp(dt):
    if sys.platform=="win32":
        fields=(ct.c_ushort*8)(dt.year,dt.month,0,dt.day,dt.hour,dt.minute,dt.second,0)
        date,time=ct.create_unicode_buffer(80),ct.create_unicode_buffer(80)
        if ct.windll.kernel32.GetDateFormatEx(language,1,fields,None,date,80,None) and ct.windll.kernel32.GetTimeFormatEx(language,0,fields,None,time,80):
            return date.value+" "+time.value
    return dt.isoformat(sep=" ",timespec="seconds")


select(detect())
