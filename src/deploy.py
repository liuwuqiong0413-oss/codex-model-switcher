from i18n import tr
"""Portable Windows install. Codex owns marketplace registration and its cache."""
import json
from copy import deepcopy
from pathlib import Path
from client import run, client, PS
from config import initialize
from vault import atomic, require, exclusive, check_version, seal, unseal

MARKET="cms-windows-local"
PLUGIN="codex-model-switcher"
SELECTOR=PLUGIN+"@"+MARKET


def stage(c, template):
    root=c.root/'market'
    plugin=Path('plugins')/PLUGIN
    for name in (Path(".agents/plugins/marketplace.json"),plugin/"plugin.json",plugin/"CMSBridge.exe",
                 plugin/"skills/model-switcher/SKILL.md",plugin/"mcp.json"):
        content=(template/name).read_bytes()
        if name.name=='mcp.json':
            config=json.loads(content)
            item=config['mcpServers']['cms-assistant']
            item.update(args=[str(c.host),str(c.home)])
            content=json.dumps(config,ensure_ascii=False,indent=2).encode()
        atomic(root/name,content)
    return root


def unrelated(data):
    other=deepcopy(data)
    for section,key in (('plugins',SELECTOR),('marketplaces',MARKET)):
        if section in other:
            other[section].pop(key,None)
            if not other[section]:
                other.pop(section)
    return other


def marker(c):
    return c.root/'installed.dpapi'


def registered(c):
    return unseal(marker(c))


def shortcut(c, delete=False):
    # Use a .lnk rather than writing to the registry or changing PATH.
    ps = """$ErrorActionPreference='Stop'
    $name=Join-Path ([Environment]::GetFolderPath('Programs')) 'Codex Model Switcher.lnk'
    $link=(New-Object -ComObject WScript.Shell).CreateShortcut($name)
    $target='""" + str(c.host.with_name("Switcher.exe")).replace("'","''") + """'
    if ((Test-Path -LiteralPath $name) -and $link.TargetPath -ne $target) {exit 2}
    """
    ps += "if(Test-Path -LiteralPath $name){Remove-Item -LiteralPath $name}" if delete else (
        "$link.TargetPath=$target\n$link.WorkingDirectory=Split-Path $target\n$link.Save()")
    run([PS,"-NoProfile","-NonInteractive","-Command",ps],c.home)


def owned(data, root):
    source=data.get("marketplaces",{}).get(MARKET,{}).get('source','')
    return Path(source.removeprefix("\\\\?\\")).resolve()==root.resolve()


def install(c, template, expected, links=True):
    exe=client()
    require(c.host.is_file() and c.host.with_name("Switcher.exe").is_file() and
            (template/'plugins'/PLUGIN/'CMSBridge.exe').is_file() and
            any((c.host.parent/'_internal').glob('python3*.dll')),
            tr('extract'))
    with exclusive(c.root):
        raw,data,_=c.load()
        check_version(c.path,expected)
        require(not registered(c) and MARKET not in data.get('marketplaces',{}) and
                SELECTOR not in data.get('plugins',{}), tr('duplicate'))
        c.home.mkdir(parents=True,exist_ok=True)
        c.validator(raw or b'')
        initialize(c)
        root=stage(c,template)
        check_version(c.path,raw)
        try:
            run([exe,'plugin','marketplace','add',root,'--json'],c.home)
            mid,new,_=c.load()
            require(owned(new,root) and unrelated(new)==unrelated(data)
                    and SELECTOR not in new.get("plugins",{}), tr('install_conflict'))
            check_version(c.path,mid)
            run([exe,'plugin','add',SELECTOR,'--json'],c.home)
            done,after,_=c.load()
            require(owned(after,root) and after.get("plugins",{}).get(SELECTOR,{}).get('enabled')
                    and unrelated(after)==unrelated(data),tr('registration'))
            c.validator(done)
            seal(marker(c),{"host":str(c.host),"links":links})
        except Exception:
            latest=c.load()[1]
            if owned(latest,root):
                if SELECTOR in latest.get('plugins',{}) and unrelated(latest)==unrelated(data):
                    run([exe,'plugin','remove',SELECTOR],c.home)
                if SELECTOR not in c.load()[1].get('plugins',{}):
                    run([exe,'plugin','marketplace','remove',MARKET],c.home)
            raise
    if links:
        try:
            shortcut(c)
        except Exception:
            return tr('no_link')
    return tr('installed')


def uninstall(c, expected, restore, keys, history, usage=False):
    exe=client()
    info=registered(c)
    require(info and Path(info["host"])==c.host, tr('wrong_dir'))
    raw,data,_=c.load()
    require(raw==expected, tr('confirm_again'))
    root=c.root/'market'
    require(MARKET not in data.get('marketplaces',{}) or owned(data,root), tr('market_changed'))
    if restore:
        c.switch("initial",raw)
    else:
        require(not c.snapshot(data,c.records())['entry'], tr('in_use'))
    with exclusive(c.root):
        raw,data,_=c.load()
        require(not c.snapshot(data,c.records())['entry'], tr('restore_first'))
        c.backup(raw,tr('before_remove'))
        if SELECTOR in data.get("plugins",{}):
            check_version(c.path,raw)
            run([exe,'plugin','remove',SELECTOR],c.home)
        mid,updated,_=c.load()
        if MARKET in updated.get('marketplaces',{}):
            require(owned(updated,root) and unrelated(updated)==unrelated(data),tr('remove_conflict'))
            check_version(c.path,mid)
            run([exe,'plugin','marketplace','remove',MARKET],c.home)
        final,after,_=c.load()
        require(SELECTOR not in after.get("plugins",{}) and MARKET not in after.get("marketplaces",{})
                and unrelated(after)==unrelated(data), tr('remove_check'))
        c.validator(final or b'')
        if info["links"]:
            try:
                shortcut(c,True)
            except Exception:
                pass
        if keys:
            for file in (c.root/"keys").glob("*.dpapi"):
                file.unlink()
            c.providers.file.unlink(missing_ok=True)
        (c.root/"wallet.dpapi").unlink(missing_ok=True)
        if usage:
            for suffix in ("","-journal","-shm","-wal"):
                (c.root/("usage.sqlite3"+suffix)).unlink(missing_ok=True)
            (c.root/"display.dpapi").unlink(missing_ok=True)
        if history:
            for file in c.history.glob("*.dpapi"):
                file.unlink()
            c.ledger.unlink(missing_ok=True)
        for file in c.root.glob("models-*.json"):
            file.unlink()
        for file in [root/".agents/plugins/marketplace.json", root/'plugins'/PLUGIN/'mcp.json',root/'plugins'/PLUGIN/'CMSBridge.exe',
                     root/'plugins'/PLUGIN/'plugin.json',root/'plugins'/PLUGIN/'skills/model-switcher/SKILL.md']:
            file.unlink(missing_ok=True)
        marker(c).unlink()
