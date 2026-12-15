"""Isolated usage and wallet checks. Never contact a real provider."""
import json
import sys
import tempfile
import unittest
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch,MagicMock

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from config import Config
from vault import Problem
from billing import Ledger,balance,snapshot,parse_balance,tokens,summarize
from pricing import CN,quote,band_at
from providers import PRESETS,DEEP,api
from assistant_mcp import consult

WHEN=datetime(2026,12,15,10,0,tzinfo=CN)
MODEL=PRESETS["flash"]["model"]
DATA={"input_tokens":1000,"output_tokens":400,"input_tokens_details":{"cached_tokens":300}}
WALLET={"is_available":True,"balance_infos":[
    dict(currency="CNY",total_balance="40.13",granted_balance="5.13",topped_up_balance="35"),
    dict(currency="USD",total_balance="2.52",granted_balance="0",topped_up_balance="2.52")]}
KEY="isolated-wallet-example"
REPLY=dict(id="sample-response",status="completed",created_at=int(WHEN.timestamp()),model=MODEL,usage=DATA)


class BillingTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root=Path(tmp.name)
        self.c=Config(sys.executable,root/"test",root/"data",lambda _:None)
        self.c.providers.save("flash",PRESETS["flash"],KEY)
        self.book=Ledger(self.c.root)

    def test_wallet_get_only(self):
        opener=MagicMock()
        opener.open.return_value.__enter__.return_value.read.return_value=json.dumps(WALLET).encode()
        with patch("providers.request.build_opener",return_value=opener):
            cache=balance(self.c)
            balance(self.c)
            opener.open.assert_called_once()
            req=opener.open.call_args.args[0]
            self.assertEqual((req.get_method(),req.full_url,req.data),("GET",DEEP+"/user/balance",None))
            self.assertEqual(req.get_header("Authorization"),"Bearer "+KEY)
            self.assertEqual(cache["wallets"]["USD"][0],"2.52")
            self.assertEqual(cache["wallets"]["CNY"][2],"35")
            self.assertNotIn(KEY.encode(),(self.c.root/"wallet.dpapi").read_bytes())
            with self.assertRaises(Problem):api("https://invalid.example",KEY,balance=True)
            self.assertFalse(self.book.rows())

    def test_errors_and_rotation(self):
        with patch("billing.api",return_value=WALLET):
            old=balance(self.c)
        with patch("billing.api",side_effect=Problem("offline")):
            with self.assertRaises(Problem):balance(self.c,manual=True)
        self.assertEqual(snapshot(self.c),old)
        self.c.providers.save("pro",PRESETS["pro"],"replacement-only")
        self.assertIsNone(snapshot(self.c))
        with patch("billing.api") as send:
            with self.assertRaises(Problem):balance(self.c,expected=old["binding"])
            send.assert_not_called()

    def test_reject_wallet(self):
        for row in ({},None,dict(is_available=True,balance_infos=[]),
                    dict(is_available="false",balance_infos=WALLET["balance_infos"]),
                    dict(is_available=True,balance_infos=[dict(WALLET["balance_infos"][0],total_balance="NaN")])):
            with self.assertRaises(Problem):parse_balance(row)
        self.assertFalse(parse_balance(dict(WALLET,is_available=False))["available"])

    def test_time_bands(self):
        for hour,value in ((8,"off"),(9,"peak"),(12,"off"),(14,"peak"),(18,"off")):
            self.assertEqual(band_at(WHEN.replace(hour=hour)),value)
        self.assertEqual(band_at(WHEN.replace(day=19)),"off")
        self.assertEqual(band_at(datetime(2027,2,8,10,tzinfo=CN)),"off")
        self.assertIsNone(band_at(datetime(2028,1,4,10,tzinfo=CN)))

    def test_exact_quote(self):
        version,band,cost=quote("deepseek",MODEL,WHEN,(300,700,400))
        self.assertEqual(band,"peak")
        self.assertEqual(Decimal(cost["CNY"]),Decimal("0.004612"))
        self.assertEqual(Decimal(cost["USD"]),Decimal("0.0006918"))
        self.assertTrue(version)
        for who,when in (("openai",WHEN),("deepseek",WHEN.replace(day=14))):
            self.assertFalse(quote(who,MODEL,when,(300,700,400))[2])
        self.assertFalse(quote("deepseek",MODEL,WHEN,(None,None,400))[2])

    def test_tariff_history(self):
        table=[dict(provider="test",version=str(i),calendar="flat",start=f"2026-12-{i}T00:00:00+00:00",
                    rates={"model":{"USD":{"flat":("1",str(i),"3")}}}) for i in (10,16)]
        self.assertEqual(quote("test","model",WHEN,(0,10**6,0),table)[2]["USD"],"10")
        self.assertEqual(quote("test","model",WHEN.replace(day=17),(0,10**6,0),table)[2]["USD"],"16")

    def test_partial(self):
        self.assertEqual(tokens(DATA),(1000,400,300,700))
        for val in (-1,True,1001,None):
            usage=dict(DATA,input_tokens_details={"cached_tokens":val})
            self.assertEqual(tokens(usage),(1000,400,None,None))
        self.assertIsNone(summarize([],"USD")["cost"])

    def test_interrupted_failure_retry_duplicate(self):
        a=self.book.start(MODEL)
        self.assertEqual(self.book.rows()[0]["status"],"interrupted")
        self.book.finish(a,dict(status="failed"))
        for i in range(2):
            b=self.book.start(MODEL)
            self.book.finish(b,REPLY)
            self.book.finish(b,REPLY)
        r=self.book.rows()
        self.assertEqual(len(r),2)
        summary=summarize(r,"USD")
        self.assertEqual((summary["hit"],summary["miss"],summary["ratio"],summary["failures"]),(300,700,30,1))

    def test_stream_final_only(self):
        data=[dict(type="response.output_text.delta",delta=KEY),
              dict(type="response.completed",provider="deepseek",response=REPLY)]
        blob=b"\n".join(json.dumps(d).encode() for d in data)
        self.assertEqual(self.book.ingest(blob),1)
        self.assertEqual(self.book.ingest(blob),0)
        with patch("pricing.CATALOG",[]):
            self.assertEqual(Decimal(self.book.rows()[0]["costs"]["CNY"]),Decimal("0.004612"))
        self.assertNotIn(KEY.encode(),self.book.path.read_bytes())

    def test_codex_metadata_only(self):
        counts=dict(total_token_usage=dict(total_tokens=1400),
                    last_token_usage=dict(input_tokens=1000,cached_input_tokens=300,output_tokens=400))
        records=[dict(type="session_meta",payload=dict(id="private-id",cwd="private-path",model_provider="cms_deepseek")),
                 dict(type="turn_context",payload=dict(model=MODEL)),
                 dict(type="event_msg",timestamp=WHEN.isoformat(),payload=dict(type="token_count",info=counts))]
        blob=b"\n".join(json.dumps(d).encode() for d in records+records[-1:])
        self.assertEqual(self.book.ingest(blob),1)
        self.assertEqual(self.book.ingest(blob),0)
        self.assertNotIn(b"private-",self.book.path.read_bytes())
        self.assertEqual(self.book.rows()[0]["source"],"codex")

    def test_atomic_import(self):
        raw=json.dumps(dict(type="response.completed",provider="deepseek",response=REPLY)).encode()
        with self.assertRaises(Problem):self.book.ingest(raw+b"\n{")
        self.assertFalse(self.book.rows())

    def test_mcp_minimal(self):
        task=dict(task="compare",model="pro",text="private-fixture-prompt")
        with patch("assistant_mcp.api",return_value=dict(REPLY,output=[
            dict(type="message",content=[dict(type="output_text",text="private-fixture-result")])])):
            consult(self.c,task,lambda *_:"flash")
        row=self.book.rows()[0]
        self.assertEqual((row["model"],row["hit"],row["source"]),(MODEL,300,"mcp"))
        raw=self.book.path.read_bytes()
        for value in (KEY,"private-fixture","sample-response"):
            self.assertNotIn(value.encode(),raw)
