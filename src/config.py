from i18n import tr
import json
import re
import tomllib
import tomlkit
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from client import validate_startup
from providers import Providers, PRESETS, catalog, validate, key_id
from vault import (Problem, read, require, seal, unseal, digest, exclusive,
                   atomic, check_version, data_dir, codex_home)

FIELDS = ("model", "model_provider", "model_reasoning_effort", "model_catalog_json")


def parse(raw):
    try:
        text = (raw or b'').decode("utf-8")
        data = tomllib.loads(text)
        doc = tomlkit.parse(text)
        require(isinstance(data.get("model_providers",{}),dict) and
                all(isinstance(data.get(k,""),str) for k in FIELDS), tr('field_type'))
        return data, doc
    except Problem:
        raise
    except Exception:
        raise Problem(tr('toml')) from None


def fields(data):
    return {k:data[k] for k in FIELDS if k in data}


def provider_id(pid):
    return "cms_deepseek" if pid in PRESETS else "cms_"+pid


def without_managed(data, ids):
    other=deepcopy(data)
    for k in FIELDS:
        other.pop(k,None)
    for k in ids:
        other.get("model_providers",{}).pop(k,None)
    if not other.get("model_providers"):
        other.pop("model_providers",None)
    return other


class Config:
    def __init__(self, host, home=None, root=None, validator=validate_startup):
        self.host = Path(host).resolve()
        self.home = home or codex_home()
        self.root = root or data_dir(self.home)
        self.path = self.home/"config.toml"
        self.providers = Providers(self.root)
        self.history = self.root/'history'
        self.ledger = self.root/'records.dpapi'
        self.validator = validator

    def load(self):
        require(not self.path.is_symlink() and (not self.path.exists() or self.path.stat().st_nlink==1),
                tr('link'))
        raw = read(self.path)
        return raw, *parse(raw)

    def records(self):
        return unseal(self.ledger, {"known":{}, "initial":None, "official":None})

    def snapshot(self, data, rec):
        found = []
        for name, table in data.get("model_providers",{}).items():
            if not re.fullmatch(r"cms_(?:deepseek|x[0-9a-f]{12})",name):
                continue
            signature = digest(json.dumps(table,sort_keys=True,default=str).encode())
            entry = rec['known'].get(signature)
            require(entry and provider_id(entry["id"])==name,tr('conflict'))
            found.append(entry)
        require(len(found)<=1, tr('conflict'))
        return dict(fields=fields(data), entry=found[0] if found else None)

    def backup(self, raw, label):
        name = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        path = self.history/(name+'.dpapi')
        seal(path, {"label":label, "raw":None if raw is None else raw.decode("utf-8")})
        return path

    def read_backup(self, path):
        require(path.parent == self.history and path.suffix == '.dpapi', tr('bad_backup'))
        snap = unseal(path)
        require(snap is not None, tr('gone'))
        return snap['label'],parse((snap['raw'] or "").encode())[0]

    def original(self, path):
        return self.read_backup(path)[1]

    def definition(self, pid, p):
        validate(pid,p)
        return dict(name="DeepSeek" if pid in PRESETS else p['name'],base_url=p['url']+"/",
                    wire_api="responses",auth={"command":str(self.host),
                        "args":["token",str(self.home),pid,key_id(pid,p)],
                        "timeout_ms":10000,"refresh_interval_ms":60000})

    def catalog_path(self):
        raw=json.dumps(catalog(),indent=2).encode()
        path=self.root/("models-"+digest(raw)[:12]+".json")
        if read(path)!=raw:
            atomic(path, raw)
        return str(path)

    def token(self, pid, fingerprint):
        data=self.load()[1]
        entry=self.snapshot(data,self.records())["entry"]
        require(entry and entry['id']==pid and data.get('model_provider')==provider_id(pid),tr('conflict'))
        p=entry["p"]
        require(key_id(pid,p)==fingerprint and
                data['model_providers'][provider_id(pid)]==self.definition(pid,p), tr('conflict'))
        return self.providers.key(pid,p)

    def switch(self, target, expected, preview=None):
        with exclusive(self.root):
            raw, data, doc = self.load()
            require(raw==expected, tr('stale'))
            rec = self.records()
            current = self.snapshot(data,rec)
            if rec['initial'] is None:
                rec['initial'] = current
            if data.get('model_provider','openai')=='openai' and not current['entry']:
                rec['official']=current
            if target=="initial":
                selection=rec['initial']
                label=tr('initial')
            elif target=="official":
                selection=rec["official"] or {"fields":{"model_provider":"openai"},"entry":None}
                label=tr('official')
            elif isinstance(target,Path):
                selection=self.snapshot(self.original(target),rec)
                label=tr('undo')
            else:
                p=self.providers.all()[target]
                require(preview is None or preview==p,tr('provider_changed'))
                values=dict(model_provider=provider_id(target),model=p['model'])
                if p['effort'] not in ('default','\u9ed8\u8ba4'):
                    values['model_reasoning_effort']=p["effort"]
                selection=dict(fields=values,entry=dict(id=target,p=p))
                label=tr('switch_to')+p['name']
            wanted=dict(selection['fields'])
            entry=selection["entry"]
            if wanted.get("model_provider","openai")=="openai":
                require(not data.get('openai_base_url') and "openai" not in data.get("model_providers",{}),
                        tr('override'))
            ids=set()
            if current['entry']:
                old=provider_id(current['entry']['id'])
                ids.add(old)
                del doc["model_providers"][old]
                if not doc["model_providers"] and not entry:
                    del doc["model_providers"]
            if entry:
                pid,p=entry['id'],entry['p']
                name=provider_id(pid)
                self.providers.key(pid,p)
                require(self.host.is_file(), tr('helper'))
                require(self.providers.all().get(pid)==p, tr('edited'))
                if pid in PRESETS:
                    wanted['model_catalog_json']=self.catalog_path()
                table=self.definition(pid,p)
                rec['known'][digest(json.dumps(table,sort_keys=True).encode())]=entry
                ids.add(name)
                if "model_providers" not in doc:
                    doc["model_providers"]=tomlkit.table(True)
                doc["model_providers"][name]=table
            for k in FIELDS:
                if k in wanted:
                    if doc.get(k)!=wanted[k]:
                        doc[k]=wanted[k]
                elif k in doc:
                    del doc[k]
            text=tomlkit.dumps(doc)
            # tomlkit separates newly appended tables with an extra blank line.
            # Avoid accumulating separators on each round trip.
            if raw:
                original=raw.decode('utf-8')
                tail=original[len(original.rstrip('\r\n')):]
                text=text.rstrip('\r\n')+tail
            if raw and b'\r\n' in raw and b'\n' not in raw.replace(b'\r\n',b''):
                text=text.replace('\r\n','\n').replace('\n','\r\n')
            new=text.encode()
            after=parse(new)[0]
            require(fields(after)==wanted and without_managed(after, ids)==without_managed(data,ids)
                    and self.snapshot(after,rec)['entry']==entry, tr('diff'))
            if new==raw:
                return
            self.backup(raw,label)
            seal(self.ledger,rec)
            atomic(self.path,new,raw)
            try:
                check_version(self.path,new)
                parse(read(self.path))
                self.validator(new)
                check_version(self.path,new)
            except Exception:
                if read(self.path)!=new:
                    raise Problem(tr('concurrent')) from None
                if raw is None:
                    self.path.unlink()
                else:
                    atomic(self.path,raw,new)
                raise Problem(tr('reverted')) from None


def initialize(config):
    raw,data,_=config.load()
    rec=config.records()
    snap=config.snapshot(data,rec)
    rec["initial"]=snap
    if data.get('model_provider','openai')=="openai" and not snap['entry']:
        rec['official']=snap
    seal(config.ledger,rec)
    config.backup(raw,tr('before'))
