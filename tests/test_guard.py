"""Synthetic secrets, local objects only. No real repository or credentials."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import guard

DUMMY=b'sk-'+b'0'*28


class GuardTests(unittest.TestCase):
    def test_cipher_exception(self):
        name="runtime/libssl-3.dll"
        cipher=b"PSK-"+b"AES128-GCM-SHA256\x00"
        guard.scan(name,cipher,True)
        with self.assertRaises(ValueError) as error:
            guard.scan(name,cipher+DUMMY,True)
        self.assertNotIn(DUMMY.decode(),str(error.exception))

    def test_paths(self):
        for name in ("home/auth.json","sub/config.toml","../bad","a/.env","data.dpapi",
                     "usage.sqlite3-wal","account/usage.json","private.jsonl","wallet.json","hosts.yml","report.csv"):
            with self.assertRaises(ValueError):
                guard.scan(name,b"")

    def test_history(self):
        # Use Git plumbing so no user hooks, signing, network or working-tree
        # registration are needed. The old blob must still be detected.
        with tempfile.TemporaryDirectory() as tmp,patch.object(guard,"ROOT",Path(tmp)):
            clean={k:v for k,v in os.environ.items() if not k.upper().startswith("GIT_")}
            clean.update(GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL=os.devnull)
            clean["GIT_DIR"]=str(Path(tmp)/".git")
            env=patch.dict(os.environ,clean,clear=True)
            env.start()
            self.addCleanup(env.stop)
            def run(*args,data=b''):
                return subprocess.check_output(["git","-c","user.name=Fixture",
                    "-c","user.email=fixture@example.invalid","-c","commit.gpgsign=false",
                    *args],input=data,cwd=tmp).strip()
            run("init","--quiet")
            parent=[]
            for contents in (DUMMY,b"public"):
                blob=run("hash-object","-w","--stdin",data=contents)
                tree=run("mktree",data=b"100644 blob "+blob+b"\tfile.txt\n")
                head=run("commit-tree",tree.decode(),*parent,data=b"test\n").decode()
                parent=["-p",head]
            run("update-ref","refs/heads/fixture",head)
            with self.assertRaisesRegex(ValueError,"API credential"):
                guard.history()
