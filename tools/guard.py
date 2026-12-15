"""Offline release guard. Only path names and rule names are reported."""
import hashlib
import re
import subprocess
import sys
import zipfile
from pathlib import Path, PurePosixPath

if not __debug__:
    raise RuntimeError("Release checks require Python assertions enabled")
ROOT=Path(__file__).resolve().parents[1]
VERSION=(ROOT/'VERSION').read_text().strip()
BASE='CodexModelSwitcher-'+VERSION
RELEASE=ROOT/'dist'/VERSION
assert re.fullmatch(r'\d+\.\d+\.\d+(?:-(?:alpha|beta|rc)\.\d+)?',VERSION)
RULES={
    "API credential":rb'(?i)(?:sk-(?:proj-)?[a-z0-9_-]{16,}|gh[pousr]_[a-z0-9]{20,}|github_pat_[a-z0-9_]{18,}|AKIA[A-Z0-9]{16}|Bearer\s+[a-z0-9._-]{20,})',
    "private key":rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',
    "assigned secret":rb'''(?i)(?:api[_-]?key|access[_-]?token|refresh[_-]?token|client_secret|experimental_bearer_token)["']?\s*[:=]\s*["'][^\s'"]{10,}''',
    "personal path":rb'(?i)(?:[a-z]:[/\\]+users[/\\]+(?!demo[/\\]|public[/\\]|<)[^\\/\s]{2,}[/\\]|/home/[a-z0-9_-]+/|[a-z]:[/\\]+codexdata\b)',
}
PATTERNS={k:re.compile(v) for k,v in RULES.items()}
# OpenSSL contains NUL-terminated PSK cipher names. Limit this exception
# to the exact cipher grammar in libssl, not the rest of that DLL.
CIPHER=re.compile(rb'PSK-(?:(?:(?:AES|ARIA)(?:128|256)-(?:CBC|GCM)|CAMELLIA(?:128|256))-SHA(?:256|384)|CHACHA20-POLY1305)(?=\x00)')
FORBIDDEN=re.compile(r'(?i)(?:^|/)(?:\.lab|\.git|\.env[^/]*|\.codex|auth\.json|config\.toml|credentials(?:\..*)?|secrets|__pycache__)(?:/|$)|\.(?:dpapi|sqlite\d*|pem|key|pfx|log|bak|lnk|db)$')


def scan(name,data,binary=False):
    path=PurePosixPath(name)
    private_file=(path.name.lower() in {'hosts.yml','token.json','tokens.json','providers.json',
                  'accounts.json','billing.json','usage.json','wallet.json','.netrc','.npmrc'}
                  or path.suffix.lower() in {'.jsonl','.ndjson','.csv','.tsv','.xlsx','.p12','.har','.dmp','.token'}
                  or re.search(r'(?i)\.(?:sqlite\d*|db)-(?:wal|journal|shm)$',name))
    if path.is_absolute() or '..' in path.parts or '\\' in name or ':' in name or FORBIDDEN.search(name) or private_file:
        raise ValueError('Prohibited release path: '+path.name)
    if name.endswith('.png'):return
    if binary and path.name=="libssl-3.dll":
        data=CIPHER.sub(b'',data)
    for rule in PATTERNS:
        if PATTERNS[rule].search(data):
            raise ValueError(f"{name}: {rule} (value withheld)")


def git(*args):
    return subprocess.check_output(['git',*args],cwd=ROOT)


def history():
    if not (ROOT/'.git').exists():
        print("No local Git metadata. History scan not applicable.")
        return
    files=git("ls-files","-z").decode().split("\0")
    for name in filter(None,files):
        if (ROOT/name).is_file():
            scan(name,(ROOT/name).read_bytes())
        scan(name,git("show",":"+name))
    if not git("rev-list","--all","--max-count=1").strip():
        print("Git index checked. No reachable commits.")
        return
    count=0
    for line in git('rev-list','--objects','--all').decode().splitlines():
        oid,_,name=line.partition(' ')
        kind=git('cat-file','-t',oid).strip()
        if kind==b'blob':
            scan(name,git('cat-file','blob',oid))
            count+=1
        elif kind in (b'commit',b'tag'):
            scan(oid,git('cat-file','-p',oid))
    print("Git blobs checked",count)


def check_zip(path):
    with zipfile.ZipFile(path) as archive:
        names=archive.namelist()
        assert len(set(x.casefold() for x in names))==len(names)
        assert archive.testzip() is None
        for name in names:
            scan(name,archive.read(name),name.endswith(('.exe','.pyd','.dll','.zip')))
        assert any(n.endswith('/LICENSE') for n in names)
        if 'win-x64' in path.name:
            assert not any(PurePosixPath(n).name.lower().startswith(
                ('vcruntime','msvcp','ucrtbase','api-ms-win-','concrt','vcomp')) for n in names)
            for notice in ('Python-LICENSE.txt','Pillow-LICENSE.txt','tomlkit-LICENSE.txt',
                           'PyInstaller-COPYING.txt','notices/expat.txt','notices/OpenSSL.txt'):
                assert "CodexModelSwitcher/"+notice in names,notice
            for f in ['Switcher.exe','CMSHost.exe','Install.cmd','Uninstall.cmd','market/plugins/codex-model-switcher/CMSBridge.exe','_internal/locales/en-US.json','_internal/locales/zh-CN.json']:
                assert "CodexModelSwitcher/"+f in names,f


def verify():
    sums=(RELEASE/'SHA256SUMS.txt').read_text('ascii').splitlines()
    expected={BASE+'-source.zip',BASE+'-win-x64.zip'}
    for line in sums:
        sha,file=line.split('  ')
        expected.remove(file)
        path=RELEASE/file
        if hashlib.sha256(path.read_bytes()).hexdigest()!=sha:raise ValueError('Digest mismatch')
        check_zip(path)
    assert not expected
    print('Both archives passed SHA-256, CRC and content checks.')


if __name__=='__main__':
    history()
    if '--verify' in sys.argv:verify()
