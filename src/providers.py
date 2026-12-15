from i18n import tr
import json
import re
import uuid
from time import perf_counter
from copy import deepcopy
from urllib.parse import urlsplit
from urllib import request, error
from vault import Problem, require, digest, seal, unseal, exclusive

DEEP = "https://api.deepseek.com"
PRESETS = {
    "pro": dict(name="DeepSeek Pro", model="deepseek-v4-pro", url=DEEP, effort="high"),
    "flash": dict(name="DeepSeek Flash", model="deepseek-flash", url=DEEP, effort="high")
}
EFFORTS = ("low", "medium", "high", "xhigh")
TEMPLATES = {
    "OpenAI API": "https://api.openai.com/v1",
    "OpenRouter": "https://openrouter.ai/api/v1",
}
PUBLIC_FIELDS = {"name","model","url","effort"}
SENSITIVE = re.compile(
    r"(?i)sk-[a-z0-9_-]{10,}|-----BEGIN .*PRIVATE KEY|(?:api[_ -]?key|password|passwd|secret|token|authorization|cookie|密码|密钥)[\s\"']*[:=]|"
    r"bearer\s+\S+|(?:ghp_|github_pat_|AKIA)[\w-]{12,}|eyJ[\w-]{10,}\.|\b[a-z0-9_+/=-]{48,}|(?:^|[/\\\s])(?:\.env\b|auth\.json|id_rsa|\.ssh\b)")


def validate(pid, p):
    require(isinstance(p,dict) and set(p)==PUBLIC_FIELDS and all(isinstance(v,str) for v in p.values()),tr('invalid_import'))
    require(pid in PRESETS or re.fullmatch(r"x[0-9a-f]{12}", pid), tr('unknown_id'))
    require(re.fullmatch(r"[\w .()\-]{1,42}", p['name']) and p['name'].strip(), tr('name_format'))
    require(re.fullmatch(r"[a-zA-Z0-9][\w./:-]{0,99}", p["model"]), tr('model_format'))
    require(p["effort"] in EFFORTS + ("max", 'default', '\u9ed8\u8ba4'), tr('effort_format'))
    url = p["url"]
    require(re.fullmatch(r"https://[A-Za-z0-9.-]+(?::[0-9]{1,5})?(?:/[\w.~/-]*)?", url)
            and ".." not in url and len(url) <= 200 and not any(SENSITIVE.search(v) for v in p.values()),
            tr('url_format'))
    try:
        u = urlsplit(url)
        require(u.hostname and (u.port is None or u.port > 0) and all(
            re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?',part)
            for part in u.hostname.split('.')), tr('bad_url'))
    except ValueError:
        raise Problem(tr('bad_url')) from None
    if pid in PRESETS:
        require(all(p[k] == PRESETS[pid][k] for k in ("name","model","url")), tr('preset'))
        require(p["effort"] in ("low","high","max") if pid=="flash" else p["effort"] in ("high","max"),
                tr('bad_level'))


def key_id(pid, p):
    group = "deepseek" if pid in PRESETS else pid
    return digest((group + "|" + p['url']).encode())


class Providers:
    def __init__(self, root):
        self.root = root
        self.file = root/'providers.dpapi'

    def all(self):
        values = unseal(self.file, deepcopy(PRESETS))
        for pid, p in values.items():
            validate(pid, p)
        return values

    def keyfile(self, pid, p):
        return self.root/'keys'/(key_id(pid, p)+'.dpapi')

    def key(self, pid, p):
        validate(pid, p)
        value = unseal(self.keyfile(pid, p))
        require(value and value["id"] == key_id(pid, p), tr('save_first'))
        return value["key"]

    def save(self, pid, p, key="", expected=None):
        pid = pid or "x"+uuid.uuid4().hex[:12]
        validate(pid, p)
        with exclusive(self.root):
            values = self.all()
            if expected is not None:
                require(expected == values.get(pid), tr('refresh_provider'))
            if key:
                require(re.fullmatch(r"[!-~]{8,4096}", key), tr('key_format'))
                seal(self.keyfile(pid,p), {"id":key_id(pid,p),"key":key})
            values[pid] = p
            seal(self.file,values)
        return pid

    def export(self):
        # Allowlist provider metadata only. Never serialize the vault or TOML.
        items=[{k:p[k] for k in sorted(PUBLIC_FIELDS)} for pid,p in self.all().items() if pid not in PRESETS]
        require(items,tr('no_presets'))
        return json.dumps({"version":1,"providers":items},ensure_ascii=False,indent=2).encode()

    def import_items(self,items):
        with exclusive(self.root):
            current=self.all()
            for p in items:
                pid='x'+uuid.uuid4().hex[:12]
                validate(pid,p)
                require(pid not in current,tr('invalid_import'))
                current[pid]=p
            seal(self.file,current)

    def delete(self, pid):
        require(pid not in PRESETS, tr('builtin'))
        with exclusive(self.root):
            values = self.all()
            old = values.pop(pid)
            seal(self.file, values)
            self.keyfile(pid, old).unlink(missing_ok=True)


def parse_presets(raw):
    try:
        require(len(raw)<=262144,tr('invalid_import'))
        obj=json.loads(raw)
        require(isinstance(obj,dict) and set(obj)=={'version','providers'} and obj['version']==1,tr('invalid_import'))
        items=obj['providers']
        require(isinstance(items,list) and 1<=len(items)<=100,tr('invalid_import'))
        for p in items:
            validate("x000000000000",p)
        return items
    except (TypeError,ValueError,RecursionError):
        raise Problem(tr('invalid_import')) from None


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def api(url, key, payload=None, *, balance=False):
    # No ambient proxy credentials, HTTP redirects or server error bodies.
    require(not balance or (url==DEEP and payload is None),tr('check_url'))
    endpoint = "/user/balance" if balance else "/models" if payload is None else "/responses"
    req = request.Request(url+endpoint, data=None if payload is None else json.dumps(payload).encode(),
                          headers={"Authorization":"Bearer "+key, "Content-Type":"application/json"})
    try:
        with request.build_opener(request.ProxyHandler({}), NoRedirect()).open(req,timeout=15 if payload is None else 75) as response:
            data = response.read(2_000_001)
            require(len(data)<=2_000_000, tr('large'))
            return json.loads(data)
    except error.HTTPError as e:
        e.close()
        raise Problem({401:tr('unauthorized'),403:tr('denied'),
                       402:tr('balance'),429:tr('rate'),404:tr('not_found')}
                      .get(e.code, tr('http')%e.code)) from None
    except (OSError, error.URLError):
        raise Problem(tr('network')) from None
    except ValueError:
        raise Problem(tr('bad_json')) from None


def discover(store,pid,p):
    require(store.all().get(pid)==p,tr('check_url'))
    key=store.key(pid,p)
    start=perf_counter()
    result=api(p["url"],key)
    ms=round((perf_counter()-start)*1000)
    require(isinstance(result,dict) and isinstance(result.get("data"),list), tr('bad_list'))
    ids={x['id'] for x in result['data'] if isinstance(x,dict) and isinstance(x.get("id"),str)
         and re.fullmatch(r'[A-Za-z0-9][\w./:-]{0,99}',x['id']) and not SENSITIVE.search(x['id']) and key not in x['id']}
    return sorted(ids),ms


def probe(store, pid, p):
    ids,_=discover(store,pid,p)
    require(p['model'] in ids,tr('missing_model'))
    return tr('verified')


def catalog():
    models=[]
    for pid,p in PRESETS.items():
        levels = (["low"] if pid=="flash" else []) + ["high","max"]
        models.append(dict(slug=p['model'], display_name=p['name'], description="DeepSeek Responses API",
            default_reasoning_level="high", supported_reasoning_levels=[dict(effort=x,description=x) for x in levels],
            shell_type="shell_command", visibility="list", supported_in_api=True, priority=len(models)+1,
            base_instructions="You are a coding assistant. Follow the user's task and respect all permission and safety requirements.",
            default_reasoning_summary="none", support_verbosity=False, apply_patch_tool_type="freeform",
            truncation_policy=dict(mode="tokens",limit=10000), supports_parallel_tool_calls=True,
            context_window=1048576, experimental_supported_tools=[], input_modalities=["text","image"] if pid=="flash" else ["text"],
            prefer_websockets=False, use_responses_lite=False, node_repl_auto_review_required=True))
    return {"models":models}
