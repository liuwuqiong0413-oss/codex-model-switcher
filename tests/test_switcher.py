import json
import unittest
import urllib.error
import sys
import tempfile
import os
from pathlib import Path
from unittest.mock import patch, Mock

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import i18n
i18n.select('zh-CN')
import assistant_mcp as mcp
import config
import deploy
import providers
from vault import Problem, safe, exclusive, read, atomic, codex_home

FIXTURE = """# preserved header
model = "fixture-openai" # preserved inline
model_reasoning_effort = "medium"
sandbox_mode = "workspace-write"
approval_policy = "on-request"

[mcp_servers.existing]
command = "example.exe"
args = ["abc", "中文"]

[model_providers.other]
name = "existing"
base_url = "https://other.invalid/"
wire_api = "responses"
env_key = "EXAMPLE_KEY"

[plugins."untouched@other"]
enabled = true
[projects.'D:\\source']
trust_level = "trusted"
""".replace('\n','\r\n').encode('utf-8')
SAMPLE="test-only-credential-000"
TASK=dict(model="pro",task="review",text="检查这段脱敏的示例代码 return 2+2")


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base=Path(self.tmp.name).resolve()
        self.c=c=config.Config(sys.executable,base/'临时 用户',base/'data',lambda _:None)
        c.home.mkdir()
        c.path.write_bytes(FIXTURE)
        self.auth=c.home/'auth.json'
        self.auth.write_bytes(b'fixture-do-not-touch')
        self.s=c.providers
        self.s.save('pro',self.s.all()['pro'],SAMPLE)

    def tearDown(self):
        self.assertEqual(self.auth.read_bytes(),b'fixture-do-not-touch')

    def switch(self,target):
        self.c.switch(target,self.c.load()[0])

    def test_home_discovery(self):
        with patch.dict(os.environ,{"CODEX_HOME":str(self.c.home)}):
            self.assertEqual(codex_home(),self.c.home)
        with patch.dict(os.environ,{"CODEX_HOME":""}):
            self.assertEqual(codex_home(),Path.home()/'.codex')

    def test_roundtrip(self):
        for pid in ['pro','flash','pro','official']:
            self.switch(pid)
            raw,data,_=self.c.load()
            self.assertIn(b'# preserved inline',raw)
            self.assertIn(b'# preserved header',raw)
            self.assertNotIn(b'\n',raw.replace(b'\r\n',b''))
            self.assertNotIn(SAMPLE.encode(),raw)
            self.assertEqual(data['model_providers']['other']['name'],'existing')
            if pid!='official':
                self.assertEqual(data['model'],providers.PRESETS[pid]['model'])
                self.assertEqual(data['model_providers']['cms_deepseek']['auth']['command'],sys.executable)
        self.assertEqual(self.c.load()[1],config.parse(FIXTURE)[0])

    def test_backup_merge(self):
        self.switch('pro')
        self.switch('flash')
        backup=sorted(self.c.history.glob('*.dpapi'))[-1]
        with self.c.path.open('ab') as f:
            f.write(b'\r\n[mcp_servers.added]\r\ncommand="other.exe"\r\n')
        self.switch(backup)
        self.assertEqual(self.c.load()[1]['model'],'deepseek-v4-pro')
        self.switch('official')
        self.assertIn("added",self.c.load()[1]['mcp_servers'])
        self.assertNotIn(b'fixture-openai',backup.read_bytes())

    def test_cli_failure(self):
        self.c.validator=Mock(side_effect=RuntimeError(SAMPLE))
        with self.assertRaisesRegex(Problem,"已自动恢复"):
            self.switch("flash")
        self.assertEqual(self.c.path.read_bytes(),FIXTURE)

    def test_missing_file(self):
        self.c.path.unlink()
        self.c.validator=Mock(side_effect=ValueError())
        with self.assertRaises(Problem):
            self.switch("pro")
        self.assertFalse(self.c.path.exists())

    def test_broken(self):
        for raw in (b'[broken',b"model=10",b'\xff\xff',b'model="a"\nmodel="b"'):
            self.c.path.write_bytes(raw)
            with self.assertRaises(Problem):
                self.switch('pro')
            self.assertEqual(read(self.c.path),raw)

    def test_conflicts(self):
        self.c.path.write_bytes(FIXTURE+b'# external')
        with self.assertRaises(Problem):
            self.c.switch('pro',FIXTURE)
        with self.assertRaises(Problem):
            atomic(self.c.path,b'bad',FIXTURE)
        with exclusive(self.c.root):
            with self.assertRaises(Problem):
                self.switch('pro')
        self.assertEqual(read(self.c.path),FIXTURE+b'# external')

    def test_change_after_write(self):
        def replace(_):
            self.c.path.write_bytes(FIXTURE+b'# newer')
        self.c.validator=replace
        with self.assertRaisesRegex(Problem,"并发"):
            self.switch('pro')
        self.assertEqual(read(self.c.path),FIXTURE+b'# newer')

    def test_tamper(self):
        self.switch('flash')
        self.c.path.write_bytes(read(self.c.path).replace(b'api.deepseek.com',b'other.invalid'))
        with self.assertRaises(Problem):
            self.c.token("flash",providers.key_id("flash",providers.PRESETS["flash"]))
        with self.assertRaises(Problem):
            self.switch("official")

    def test_dpapi(self):
        p=providers.PRESETS['flash']
        self.assertEqual(self.s.key('flash',p),SAMPLE)
        file=self.s.keyfile('flash',p)
        self.assertNotIn(SAMPLE.encode(),read(file))
        self.s.save('flash',p,"second-mock")
        self.assertEqual(self.s.key('pro',providers.PRESETS['pro']),"second-mock")
        file.write_bytes(file.read_bytes()[:-7])
        with self.assertRaises(Problem):
            self.switch('pro')

    def test_custom(self):
        p=dict(name="测试网关",url="https://example.invalid/v1",model="test-1",effort="默认")
        key=self.s.save(None,p,SAMPLE)
        self.switch(key)
        self.assertEqual(self.c.load()[1]['model'],"test-1")
        self.switch("official")
        other={**p,'url':"https://other.invalid"}
        self.s.save(key,other)
        with self.assertRaises(Problem):
            self.switch(key)
        self.s.save(key,other,"new-mock")
        self.s.delete(key)
        self.assertNotIn(key,self.s.all())
        for url in ('http://insecure.invalid','https://invalid.com?a=token','https://user@host','file:///test'):
            with self.assertRaises(Problem):
                self.s.save(None,{**p,'url':url})

    def test_errors(self):
        for failure,expected in [(urllib.error.HTTPError("https://test.invalid",401,SAMPLE,{},None),"认证失败"),
                                 (TimeoutError(SAMPLE),"连接失败"),(urllib.error.URLError(SAMPLE),"连接失败")]:
            with patch('providers.request.build_opener') as http:
                http.return_value.open.side_effect=failure
                with self.assertRaisesRegex(Problem,expected) as caught:
                    providers.probe(self.s,'pro',self.s.all()['pro'])
                self.assertNotIn(SAMPLE,safe(caught.exception))
        self.assertNotIn(SAMPLE,safe(Exception(SAMPLE)))
        self.assertIsNone(providers.NoRedirect().redirect_request())

    def test_list(self):
        with patch('providers.api',return_value={'data':[{'id':'deepseek-flash'}]}):
            self.assertIn('已验证',providers.probe(self.s,'flash',self.s.all()['flash']))
            with self.assertRaises(Problem):
                providers.probe(self.s,'pro',self.s.all()['pro'])

    def test_consent(self):
        with patch('assistant_mcp.api') as api:
            for body in [TASK,{**TASK,'text':'Authorization: bearer example'},
                         {**TASK,'text':'open .env'}, {**TASK,'file':'project.zip'}]:
                with self.assertRaises(Problem):
                    mcp.consult(self.c,body,lambda *_:None)
            api.assert_not_called()
            self.switch('flash')
            with self.assertRaises(Problem):
                mcp.consult(self.c,TASK,lambda *_:'pro')
            api.assert_not_called()

    def test_custom_openai_table_blocks_assistant(self):
        self.c.path.write_bytes(FIXTURE+b'\r\n[model_providers.openai]\r\nbase_url="https://example.invalid"\r\n')
        prompt=Mock()
        with patch('assistant_mcp.api') as api,self.assertRaises(Problem):
            mcp.consult(self.c,TASK,prompt)
        prompt.assert_not_called()
        api.assert_not_called()

    def test_assistant(self):
        keys = dict(custom="custom_task", analysis="analyze", code="code", review="review", compare="compare")
        self.assertEqual(set(keys), set(mcp.TASKS))
        self.addCleanup(i18n.select, i18n.language)
        for language in ("en-US", "zh-CN"):
            i18n.select(language)
            for task, key in keys.items():
                with self.subTest(language=language, task=task):
                    self.check_assistant_prompt(task, i18n.read(language)[key])

    def check_assistant_prompt(self, task, expected):
        with patch('assistant_mcp.api',return_value=dict(status='completed',output=[dict(type='message',
                content=[dict(type='output_text',text='模拟参考 '+SAMPLE)])])) as api:
            result=mcp.consult(self.c,{**TASK,'task':task},lambda pid,prompt:"flash")
            args=api.call_args.args
            self.assertEqual(args[0],"https://api.deepseek.com")
            self.assertEqual(args[2]['input'],expected+'\n\n'+TASK['text'])
            self.assertIn('deepseek-flash',result)
            self.assertNotIn(SAMPLE,result)

    def test_structure(self):
        plugin=ROOT/'market/plugins'/deploy.PLUGIN
        manifest=json.loads((plugin/'plugin.json').read_bytes())
        self.assertEqual(manifest['name'],deploy.PLUGIN)
        self.assertTrue((plugin/'skills/model-switcher/SKILL.md').is_file())
        self.assertEqual(json.loads((plugin/'mcp.json').read_bytes())['mcpServers']['cms-assistant']['type'],'stdio')
        init=mcp.handle(self.c,dict(id=1,method='initialize',params={'protocolVersion':'2025-06-18'}))
        self.assertIn('tools',init['result']['capabilities'])
        self.assertEqual(len(mcp.handle(self.c,dict(id=2,method='tools/list'))['result']['tools']),2)

    @unittest.skipUnless(os.getenv("CMS_TEST_MSIX")=="1","Requires installed Codex MSIX, use isolated home")
    def test_installer(self):
        app=ROOT/'dist/CodexModelSwitcher'
        self.c.host=app/'CMSHost.exe'
        deploy.install(self.c,app/'market',FIXTURE,links=False)
        self.switch('pro')
        with self.assertRaises(Problem):
            deploy.uninstall(self.c,self.c.load()[0],False,False,False)
        deploy.uninstall(self.c,self.c.load()[0],True,False,False)
        self.assertEqual(self.c.load()[1],config.parse(FIXTURE)[0])
        self.assertEqual(self.s.key("pro",self.s.all()["pro"]),SAMPLE)
        self.assertTrue(list(self.c.history.glob('*.dpapi')))


if __name__=='__main__':
    unittest.main(verbosity=2)
