import json
import tempfile
import unittest
import sys
from pathlib import Path
from datetime import datetime
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import i18n
from providers import Providers, parse_presets, discover, TEMPLATES
from vault import Problem


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(i18n.select,i18n.language)
        self.root=Path(temp.name)
        self.store=Providers(self.root)
        self.p=dict(name="OpenAI API",url=TEMPLATES["OpenAI API"],model="sample",effort="default")

    def test_fallback(self):
        i18n.select('de-DE')
        self.assertEqual(i18n.tr('switch'),'Wechseln')
        self.assertEqual(i18n.tr('encrypt'),i18n.english['encrypt'])
        i18n.select('../../private')
        self.assertEqual(i18n.language,"en-US")
        self.assertIn("abc",i18n.tr("connect_body",v0='abc'))

    def test_preference(self):
        (self.root/'language').write_text("ru-RU")
        i18n.load(self.root)
        self.assertIn('модели',i18n.plural('models',22))
        self.assertNotEqual(i18n.number(1200),'1,200')
        for code in i18n.NAMES:
            i18n.select(code)
            self.assertTrue(i18n.timestamp(datetime(2026,12,14,21,20)))
            self.assertIn('5',i18n.plural("models",5))

    def test_exchange(self):
        self.store.save(None,self.p,"sample-only-credential")
        raw=self.store.export()
        self.assertNotIn(b'sample-only',raw)
        fresh=Providers(self.root/'new')
        fresh.import_items(parse_presets(raw))
        pid=next(k for k in fresh.all() if k.startswith('x'))
        self.assertEqual(fresh.all()[pid],self.p)
        with self.assertRaises(Problem):
            fresh.key(pid,self.p)

    def test_invalid_imports(self):
        for patch_data in [{"token":"secret"},{"url":"http://localhost"},{"url":"https://user@evil.invalid"},{"model":"bad name"},{"name":"A\nB"}]:
            raw=json.dumps(dict(version=1,providers=[dict(self.p,**patch_data)])).encode()
            with self.assertRaises(Problem):
                parse_presets(raw)
        with self.assertRaises(Problem):
            parse_presets(b'x'*262145)

    def test_discovery(self):
        key="local-test-only"
        pid=self.store.save(None,self.p,key)
        rows=[{"id":v} for v in ["sample",key,"bad\nline","sample"]]
        with patch("providers.api",return_value={"data":rows}) as api:
            ids,ms=discover(self.store,pid,self.p)
            self.assertEqual(ids,["sample"])
            self.assertGreaterEqual(ms,0)
            api.assert_called_once_with(self.p['url'],key)
            with self.assertRaises(Problem):
                discover(self.store,pid,dict(self.p,url=TEMPLATES['OpenRouter']))
            self.assertEqual(api.call_count,1)

    def test_version(self):
        v=(ROOT/"VERSION").read_text().strip()
        plugin=ROOT/"market/plugins/codex-model-switcher/plugin.json"
        self.assertEqual(json.loads(plugin.read_bytes())["version"],v)
        self.assertIn(v,(ROOT/'src/assistant_mcp.py').read_text('utf8'))
