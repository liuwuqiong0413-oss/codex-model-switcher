from i18n import tr, load
import json
import sys
import subprocess as sp
from providers import PRESETS, SENSITIVE, api
from vault import require, safe
from billing import Ledger

TASKS={"custom":tr("custom_task"),"analysis" :tr('analyze'),
       "code":tr('code'),
       "review":tr('review'),
       "compare":tr('compare')}
TOOLS=[
    dict(name="open_switcher",description=tr('open_tool'),
         inputSchema={"type":"object","properties":{},"additionalProperties":False}),
    dict(name="consult_deepseek",description=tr('ask_tool'),
         inputSchema={"type":"object","properties":{"model":{"type":"string","enum":list(PRESETS)},
                      "task":{"type":"string","enum":list(TASKS)},"text":{"type":"string","maxLength":12000}},
                      "required":["model","task","text"],"additionalProperties":False})
]


def consult(c,args,ask=None):
    require(set(args)=={"model","task","text"} and args["model"] in PRESETS and args["task"] in TASKS, tr('invalid'))
    text=args["text"]
    require(isinstance(text,str) and 0<len(text)<=12000 and text.strip() and
            not SENSITIVE.search(text) and all(x.isprintable() or x in '\n\t\r' for x in text),
            tr('redact'))
    raw,config,_=c.load()
    require(config.get("model_provider","openai")=="openai" and not config.get('openai_base_url')
            and 'openai' not in config.get('model_providers',{}),
            tr('primary'))
    prompt=tr({"analysis":"analyze","custom":"custom_task"}.get(args["task"],args["task"]))+"\n\n"+text
    if ask is None:
        from collaboration import consent
        pid=consent(c,args["model"],prompt,args["task"])
    else:
        pid=ask(args["model"],prompt)
    require(pid in PRESETS, tr('declined'))
    require(c.load()[0]==raw, tr('changed'))
    p=c.providers.all()[pid]
    key=c.providers.key(pid,p)
    require(key not in prompt, tr('secret'))
    body={"model":p["model"],"input":prompt,"reasoning":{"effort":p["effort"]},"max_output_tokens":4096}
    book=Ledger(c.root)
    attempt=book.start(p["model"])
    try:
        reply=api(p["url"],key,body)
    except Exception:
        book.finish(attempt,{"status":"failed"})
        raise
    book.finish(attempt,reply)
    require(reply.get('status')=='completed',tr('incomplete'))
    output="\n".join(part["text"] for item in reply.get("output",[]) if item.get("type")=="message"
                    for part in item.get("content",[]) if part.get("type")=="output_text")
    require(output.strip(),tr('empty'))
    return tr('untrusted',v0=p['model'])+output.replace(key,tr('hidden'))[:24000]


def handle(c,msg):
    method=msg.get("method")
    if 'id' not in msg:
        return
    base={"id":msg["id"],"jsonrpc":"2.0"}
    params=msg.get("params",{})
    if method=="initialize":
        version=params.get("protocolVersion")
        result=dict(protocolVersion=version if version in ("2024-11-05","2025-03-26","2025-06-18","2025-11-25") else "2025-06-18",
                    capabilities={"tools":{}},serverInfo={"name":"cms-assistant","version":"1.3.0-rc.1"})
    elif method=="ping":
        result={}
    elif method=="resources/list":
        result={"resources":[]}
    elif method=="resources/templates/list":
        result={"resourceTemplates":[]}
    elif method=="tools/list":
        result=dict(tools=[dict(tool,description=tr(key)) for tool,key in zip(TOOLS,("open_tool","ask_tool"))])
    elif method=="tools/call":
        failed=False
        try:
            if params["name"]=="open_switcher":
                sp.Popen([c.host.with_name("Switcher.exe"),"--home",str(c.home)],cwd=c.host.parent,
                         stdin=sp.DEVNULL,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
                answer=tr('opened')
            else:
                require(params["name"]=="consult_deepseek",tr('no_tool'))
                answer=consult(c,params.get("arguments",{}))
        except Exception as exc:
            failed=True
            answer=safe(exc)
        result=dict(content=[dict(type="text",text=answer)],isError=failed)
    else:
        return {**base,"error":{"code":-32601,"message":"Method not found"}}
    return {**base,"result":result}


def serve(c):
    while True:
        line=sys.stdin.buffer.readline(1024*1024+1)
        if not line or len(line)>1024*1024:return
        try:
            load(c.root)
            answer=handle(c,json.loads(line))
        except Exception:
            answer={"jsonrpc":"2.0","id":None,"error":{"code":-32600,"message":"Invalid request"}}
        if answer:
            sys.stdout.buffer.write(json.dumps(answer,ensure_ascii=False).encode()+b"\n")
            sys.stdout.buffer.flush()
