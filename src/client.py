from i18n import tr
import os
import json
import subprocess as sp
import tempfile
import re
from functools import lru_cache
from pathlib import Path
from vault import Problem, require

PS = Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"


def run(argv, home, timeout=30):
    try:
        result = sp.run(argv, cwd=home, env={**os.environ, 'CODEX_HOME':str(home)},
                        stdin=sp.DEVNULL, capture_output=True, creationflags=sp.CREATE_NO_WINDOW,
                        timeout=timeout)
        require(result.returncode==0, tr('cli_reject'))
        return result.stdout.decode("utf-8",errors="replace").strip()
    except (OSError,sp.TimeoutExpired):
        raise Problem(tr('timeout')) from None


@lru_cache(maxsize=1)
def client():
    base = run([PS,'-NoProfile','-NonInteractive','-Command',
                '(Get-AppxPackage -Name OpenAI.Codex | Select-Object -First 1).InstallLocation'],
               Path(tempfile.gettempdir()))
    exe = Path(base)/'app/resources/codex.exe'
    require(base and exe.is_file(), tr('no_msix'))
    with tempfile.TemporaryDirectory() as tmp:
        version = run([exe,"--version"],tmp)
        match = re.search(r"(\d+)\.(\d+)\.(\d+)",version)
        require(match and tuple(map(int,match.groups())) >= (0,177,4),
                tr('update'))
        for command in (['plugin','marketplace','add'],['plugin','add'],['plugin','remove']):
            run([exe,*command,'--help'],tmp)
    return exe


def validate_startup(raw):
    # A disposable home avoids loading login files or starting a chat.
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp)/"config.toml").write_bytes(raw)
        out = run([client(), "app-server","--print-startup-config"], tmp)
        require(json.loads(out).get("appServerVersion"), tr('startup'))
