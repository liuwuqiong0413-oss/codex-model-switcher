"""Black-box smoke test for the packaged host and the MSIX Codex binary.
No real credentials or remote model requests. All writable paths are temporary.
"""
import os
import sys
import json
import tempfile
import queue
import threading
import ctypes
import time
import subprocess as sp
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import deploy
from config import Config
from client import client


def gui_smoke(app, home):
    """Start only our own isolated Windows UI and close it normally."""
    user=ctypes.windll.user32
    with sp.Popen([app/'Switcher.exe','--home',str(home)],cwd=app) as proc:
        deadline=time.monotonic()+8
        found=[]
        @ctypes.WINFUNCTYPE(ctypes.c_int,ctypes.c_void_p,ctypes.c_void_p)
        def check(hwnd,_):
            pid=ctypes.c_ulong()
            user.GetWindowThreadProcessId(hwnd,ctypes.byref(pid))
            if pid.value==proc.pid and user.IsWindowVisible(hwnd):
                s=ctypes.create_unicode_buffer(256)
                user.GetWindowTextW(hwnd,s,256)
                if s.value=="Codex Model Switcher" and user.FindWindowExW(hwnd,0,'TkChild',None):
                    found.append(hwnd)
                    user.PostMessageW(hwnd,0x10,0,0)
            return 1
        while time.monotonic()<deadline and not found and proc.poll() is None:
            time.sleep(.1)
            user.EnumWindows(check,0)
        if not found:
            proc.terminate()
            raise AssertionError("packaged GUI was not displayed")
        assert proc.wait(timeout=5)==0
        print("packaged GUI opened and closed")


def decline_fixture(app,c):
    """Close the isolated approval window without approving a request."""
    from i18n import load,tr
    load(c.root)
    assert not (c.root/"keys").exists()
    request=dict(id=1,jsonrpc="2.0",method="tools/call",params=dict(name="consult_deepseek",
        arguments=dict(model="flash",task="analysis",text="Local smoke test")))
    user=ctypes.windll.user32
    with sp.Popen([app/"CMSHost.exe","mcp",c.home],cwd=app,stdin=sp.PIPE,stdout=sp.PIPE,
                  stderr=sp.PIPE,creationflags=sp.CREATE_NO_WINDOW) as proc:
        proc.stdin.write(json.dumps(request).encode()+b"\n")
        proc.stdin.flush()
        found=[]
        @ctypes.WINFUNCTYPE(ctypes.c_int,ctypes.c_void_p,ctypes.c_void_p)
        def check(hwnd,_):
            pid=ctypes.c_ulong()
            user.GetWindowThreadProcessId(hwnd,ctypes.byref(pid))
            if pid.value==proc.pid and user.IsWindowVisible(hwnd):
                title=ctypes.create_unicode_buffer(256)
                user.GetWindowTextW(hwnd,title,256)
                if title.value==tr("consent"):
                    found.append(hwnd)
                    user.PostMessageW(hwnd,0x10,0,0)
            return 1
        until=time.monotonic()+10
        while not found and time.monotonic()<until and proc.poll() is None:
            time.sleep(.12)
            user.EnumWindows(check,0)
        if not found:proc.terminate()
        try:out,_=proc.communicate(timeout=6)
        except sp.TimeoutExpired:
            proc.kill()
            raise
        assert found and json.loads(out)["result"]["content"][0]["text"]==tr("declined")
        assert not (c.root/"usage.sqlite3").exists()
        print("packaged consent declined, no usage recorded")


class Stub(BaseHTTPRequestHandler):
    authorized=False
    received=[]
    def log_message(self,*args):
        pass

    def do_POST(self):
        assert self.path.endswith('/responses'),self.path
        Stub.authorized=self.headers.get("Authorization")=="Bearer fixture-only-123"
        raw=self.rfile.read(int(self.headers['Content-Length']))
        if self.headers.get("Content-Encoding")=="zstd":
            from compression import zstd
            raw=zstd.decompress(raw)
        Stub.received.append(json.loads(raw)['model'])
        self.send_response(200)
        self.send_header("Content-Type","text/event-stream")
        self.end_headers()
        item=dict(type="message",id="msg_fixture",role="assistant",status="completed",
                  content=[dict(type="output_text",text="mock-only",annotations=[])])
        for event in [
            dict(type="response.created",response={"id":"resp_fixture","status":"in_progress"}),
            dict(type="response.output_item.added",output_index=0,item={**item,"content":[]}),
            dict(type="response.output_text.delta",item_id="msg_fixture",output_index=0,content_index=0,delta="mock-only"),
            dict(type="response.output_item.done",output_index=0,item=item),
            dict(type="response.completed",response={"id":"resp_fixture","status":"completed","output":[item]})]:
            self.wfile.write(("event: "+event["type"]+"\ndata: "+json.dumps(event)+"\n\n").encode())


class RPC:
    def __init__(self,home,port):
        env={k:v for k,v in os.environ.items() if not k.upper().startswith(("OPENAI","CODEX","DEEPSEEK"))}
        env.update(CODEX_HOME=str(home),HTTP_PROXY="http://127.0.0.1:1",HTTPS_PROXY="http://127.0.0.1:1",
                   NO_PROXY="localhost,127.0.0.1",RUST_LOG="error")
        assert home.is_relative_to(Path(os.environ["LOCALAPPDATA"]).parent)
        self.proc=sp.Popen([client(),"app-server","--stdio","-c",f'model_providers.cms_deepseek.base_url="http://127.0.0.1:{port}"'],cwd=home,env=env,
                           stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,creationflags=sp.CREATE_NO_WINDOW)
        self.q=queue.Queue()
        self.n=0
        self.log=[]
        def collect():
            for line in self.proc.stdout:
                self.q.put(json.loads(line))
            self.q.put(None)
        threading.Thread(target=collect,daemon=True).start()
        threading.Thread(target=lambda:self.log.extend(self.proc.stderr),daemon=True).start()

    def __enter__(self):
        self.call('initialize',clientInfo=dict(name="cms_test",title="CMS",version="1.0.0"))
        self.write(dict(method="initialized",params={}))
        return self

    def write(self,data):
        self.proc.stdin.write(json.dumps(dict(jsonrpc="2.0",**data)).encode()+b'\n')
        self.proc.stdin.flush()

    def call(self,method,**kwargs):
        self.n+=1
        self.write(dict(id=self.n,method=method,params=kwargs))
        while True:
            msg=self.q.get(timeout=25)
            if msg is None:
                raise RuntimeError("server exited")
            if msg.get('id')!=self.n:
                continue
            if 'error' in msg:
                raise RuntimeError(msg["error"])
            return msg["result"]

    def __exit__(self,*args):
        self.proc.stdin.close()
        try:
            self.proc.wait(timeout=4)
        except sp.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        if args[0]:
            print("Isolated server diagnostics suppressed",len(self.log))


def smoke(tmp):
    app=ROOT/'dist/CodexModelSwitcher'
    home=tmp/'codex home'
    home.mkdir()
    c=Config(app/'CMSHost.exe',home)
    c.path.write_text('model = "gpt-6.3-astra"\n# retained\n[features]\njs_repl = true\n',encoding='utf-8')
    deploy.install(c,app/'market',c.load()[0],False)
    print("marketplace and plugin added")
    gui_smoke(app,home)
    decline_fixture(app,c)
    c.providers.save("pro",c.providers.all()["pro"],"fixture-only-123")
    c.switch('pro',c.load()[0])
    stub=ThreadingHTTPServer(("127.0.0.1",0),Stub)
    threading.Thread(target=stub.serve_forever,daemon=True).start()
    with RPC(home,stub.server_port) as server:
        providers=server.call('modelProvider/list')
        print("default",providers['defaultProviderId'])
        assert providers['defaultProviderId']=="cms_deepseek"
        models=server.call("model/list")['data']
        print("catalog",[m['id'] for m in models][:4])
        assert {'deepseek-flash','deepseek-v4-pro'}<={m['id'] for m in models}
        plugins=server.call("plugin/installed")
        assert deploy.PLUGIN in json.dumps(plugins)
        stats=server.call('mcpServerStatus/list')
        print("MCP",[(m['name'],list(m['tools'])) for m in stats['data']])
        assert "consult_deepseek" in json.dumps(stats)
        assert "open_switcher" in json.dumps(stats)
        thread=server.call('thread/start',cwd=str(home))
        assert thread['model']=='deepseek-v4-pro' and thread['modelProvider']=='cms_deepseek'
        print("thread created")
        tid=thread['thread']['id']
        rejected=server.call('mcpServer/tool/call',threadId=tid,server='cms-assistant',tool='consult_deepseek',
                             arguments={'text':'fixture','model':'pro','task':'analysis'})
        assert rejected["isError"] and "OpenAI" in rejected["content"][0]["text"]
        for model in ("deepseek-v4-pro","deepseek-flash"):
            server.call('turn/start',threadId=tid,model=model,input=[dict(type="text",text="loopback smoke test")])
            while True:
                msg=server.q.get(timeout=18)
                if msg.get("method")=="turn/completed":
                    assert msg["params"]["turn"]["status"]=="completed",msg['params']['turn'].get('error')
                    break
        print("models actually sent to loopback",Stub.received)
        assert Stub.received[:2]==["deepseek-v4-pro","deepseek-flash"]
        assert Stub.authorized
        print("DPAPI helper and local SSE completed")
    c.switch("flash",c.load()[0])
    with RPC(home,stub.server_port) as server:
        thread=server.call("thread/start",cwd=str(home),ephemeral=True)
        assert thread["model"]=="deepseek-flash"
        print("after isolated restart",thread['model'])
        resumed=server.call('thread/resume',threadId=tid,modelProvider='cms_deepseek')
        assert resumed['thread']['id']==tid
        print("same-provider resume",resumed['model'])
    with RPC(home,stub.server_port) as server:
        try:
            server.call("thread/resume",threadId=tid,modelProvider="openai")
        except RuntimeError as failure:
            assert failure.args[0]["code"]==-32600
            print("cross-provider resume refused (-32600)")
        else:
            raise AssertionError("unexpected cross-provider resume")
    stub.shutdown()
    stub.server_close()
    c.switch('official',c.load()[0])
    deploy.uninstall(c,c.load()[0],True,True,True)
    assert 'js_repl = true' in c.path.read_text() and 'cms-windows-local' not in c.path.read_text()
    print("restored, uninstalled")


if __name__=='__main__':
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        root=Path(d).resolve()
        os.environ['LOCALAPPDATA']=str(root/'appdata')
        smoke(root)
