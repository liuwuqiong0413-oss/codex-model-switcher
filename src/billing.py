"""Minimal accounting records. No prompts, file paths, API keys or response bodies."""
import json
import re
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from decimal import Decimal
from time import time
from i18n import tr
from pricing import quote
from providers import DEEP, PRESETS, SENSITIVE, api
from vault import Problem, require, digest, read, seal, unseal

UTC=timezone.utc
CURRENCIES=("CNY","USD")
STATUSES=("completed","failed","interrupted","incomplete","observed")
TTL=300


def parse_balance(body):
    err=tr("bad_balance")
    require(isinstance(body,dict) and type(body.get("is_available")) is bool,err)
    rows=body.get("balance_infos")
    require(isinstance(rows,list) and 0<len(rows)<=2,err)
    wallets={}
    for row in rows:
        require(isinstance(row,dict),err)
        code=row.get("currency")
        require(code in CURRENCIES and code not in wallets,err)
        values=[]
        for k in ("total_balance","granted_balance","topped_up_balance"):
            v=row.get(k)
            require(isinstance(v,str) and re.fullmatch(r"-?\d{1,16}(?:\.\d{1,12})?",v),err)
            values.append(v)
        wallets[code]=values
    return dict(available=body["is_available"],wallets=wallets)


def binding(c):
    path=c.providers.keyfile("pro",PRESETS["pro"])
    raw=read(path)
    return digest(raw) if raw else None


def snapshot(c):
    cache=unseal(c.root/"wallet.dpapi")
    if cache and cache.get("binding")==binding(c) and cache.get("binding"):
        return cache


def balance(c,manual=False,expected=None):
    stamp=binding(c)
    require(stamp and (not expected or stamp==expected),tr("save_first"))
    try:old=snapshot(c)
    except Problem:old=None
    if not manual and old and 0<=time()-old["time"]<TTL:return old
    key=c.providers.key("pro",PRESETS["pro"])
    require(binding(c)==stamp,tr("changed"))
    result=parse_balance(api(DEEP,key,balance=True))
    require(binding(c)==stamp,tr("changed"))
    result.update(time=int(time()),binding=stamp)
    seal(c.root/"wallet.dpapi",result)
    return result


def tokens(usage):
    if not isinstance(usage,dict):usage={}
    def count(n):
        return n if type(n) is int and 0<=n<10**12 else None
    inp=count(usage.get("input_tokens"))
    out=count(usage.get("output_tokens"))
    detail=usage.get("input_tokens_details")
    hit=count(detail.get("cached_tokens")) if isinstance(detail,dict) else None
    if inp is None or (hit is not None and hit>inp):hit=None
    miss=inp-hit if hit is not None else None
    return inp,out,hit,miss


def fingerprint(value):
    return digest(value.encode()) if isinstance(value,str) and value else None


class Ledger:
    def __init__(self,root):
        self.path=root/"usage.sqlite3"

    @contextmanager
    def db(self):
        self.path.parent.mkdir(exist_ok=True,parents=True)
        conn=sqlite3.connect(self.path,timeout=3)
        try:
            conn.row_factory=sqlite3.Row
            with conn:
                conn.execute("""CREATE TABLE IF NOT EXISTS calls (
                    attempt TEXT PRIMARY KEY, receipt TEXT UNIQUE, ts INTEGER NOT NULL,
                    provider TEXT, model TEXT, source TEXT, session TEXT, project TEXT,
                    status TEXT, input INTEGER, output INTEGER, hit INTEGER, miss INTEGER,
                    version TEXT, band TEXT, costs TEXT)""")
                conn.execute("CREATE INDEX IF NOT EXISTS calls_by_date ON calls(ts)")
                yield conn
        finally:
            conn.close()

    def start(self,model):
        attempt=uuid.uuid4().hex
        with self.db() as db:
            self.record(db,attempt,"deepseek",model,int(time()),"mcp","interrupted")
        return attempt

    def record(self,db,attempt,provider,model,ts,source,status,usage=None,
               receipt=None,session=None,project=None):
        require(status in STATUSES and source in ("mcp","codex","responses"),tr("bad_usage"))
        for field in (model,provider):
            require(isinstance(field,str) and re.fullmatch(r"[A-Za-z0-9][\w./:-]{0,99}",field)
                    and not SENSITIVE.search(field),tr("bad_usage"))
        inp,out,hit,miss=tokens(usage)
        version,band,costs=quote(provider,model,datetime.fromtimestamp(ts,UTC),(hit,miss,out))
        rid=fingerprint(provider+"\0"+receipt) if isinstance(receipt,str) and receipt else None
        cursor=db.execute("""INSERT OR IGNORE INTO calls VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (attempt,rid,ts,provider,model,source,fingerprint(session),fingerprint(project),
             status,inp,out,hit,miss,version,band,json.dumps(costs)))
        return cursor.rowcount

    def finish(self,attempt,reply):
        if not isinstance(reply,dict):reply={}
        status=reply.get("status","failed")
        if status not in STATUSES:status="interrupted"
        with self.db() as db:
            old=db.execute("SELECT * FROM calls WHERE attempt=?",(attempt,)).fetchone()
            if not old or old["status"]!="interrupted" or old["receipt"]:return
            db.execute("DELETE FROM calls WHERE attempt=?",(attempt,))
            self.record(db,attempt,old["provider"],old["model"],old["ts"],old["source"],
                        status,reply.get("usage"),reply.get("id"))

    def rows(self,since=0):
        if not self.path.exists():return []
        with self.db() as db:
            return [dict(r,costs=json.loads(r["costs"])) for r in db.execute(
                "SELECT * FROM calls WHERE ts>=? ORDER BY ts DESC,rowid DESC",(since,))]

    def ingest(self,raw):
        # Explicitly selected local JSONL only. Fold final events, never token deltas.
        err=tr("bad_usage")
        require(len(raw)<=16*1024*1024,err)
        try:
            added=seen=0
            session=project=provider=model=None
            previous={}
            with self.db() as db:
                for line in raw.splitlines():
                    if not line.strip():continue
                    obj=json.loads(line)
                    typ=obj.get("type")
                    p=obj.get("payload",{})
                    if typ=="session_meta":
                        session=p["id"]
                        provider=p.get("model_provider")
                        project=p.get("cwd")
                        model=None
                    elif typ=="turn_context":
                        model=p.get("model")
                        project=p.get("cwd",project)
                    elif typ=="event_msg" and p.get("type")=="token_count":
                        info=p.get("info") or {}
                        last=info.get("last_token_usage")
                        total=info.get("total_token_usage")
                        if not last or not total:continue
                        require(isinstance(session,str) and session and model and provider,err)
                        timestamp=datetime.fromisoformat(obj["timestamp"])
                        require(timestamp.tzinfo is not None,err)
                        n=total["total_tokens"]
                        require(type(n) is int and n>=0,err)
                        if n<=previous.get(session,0):continue
                        if type(last.get("total_tokens")) is int and n-previous.get(session,0)<last["total_tokens"]:
                            continue
                        previous[session]=n
                        usage=dict(input_tokens=last.get("input_tokens"),output_tokens=last.get("output_tokens"),
                                   input_tokens_details=dict(cached_tokens=last.get("cached_input_tokens")))
                        if tokens(usage)[0] is None:continue
                        key=fingerprint("codex:"+session+":"+str(n))
                        provider_id="deepseek" if provider=="cms_deepseek" else provider
                        added+=self.record(db,key,provider_id,model,int(timestamp.timestamp()),
                                           "codex","observed",usage,session=session,project=project)
                        seen+=1
                    elif typ in ("response.completed","response.incomplete","response.failed"):
                        response=obj["response"]
                        rid=response["id"]
                        require(isinstance(rid,str) and rid and type(response["created_at"]) is int,err)
                        service=obj["provider"]
                        added+=self.record(db,fingerprint("response:"+service+":"+rid),service,
                            response["model"],response["created_at"],"responses",typ.split(".")[1],
                            response.get("usage"),rid)
                        seen+=1
                require(seen,err)
            return added
        except (AttributeError,ValueError,TypeError,KeyError,RecursionError,OverflowError,OSError):
            raise Problem(err) from None


def summarize(rows,currency):
    costs=[Decimal(r["costs"][currency]) for r in rows if currency in r["costs"]]
    def count(k):
        values=[r[k] for r in rows if r[k] is not None]
        return sum(values) if values else None
    hit,miss=count("hit"),count("miss")
    ratio=Decimal(100)*hit/(hit+miss) if hit is not None and hit+miss else None
    inp,out=count("input"),count("output")
    return dict(requests=len(rows),priced=len(costs),cost=sum(costs) if costs else None,
                inp=inp,out=out,hit=hit,miss=miss,ratio=ratio,
                total=inp+out if None not in (inp,out) else None,
                failures=sum(r["status"] not in ("completed","observed") for r in rows))
