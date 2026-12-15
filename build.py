import subprocess
import sys
import shutil
from pathlib import Path

import os

from importlib import metadata

root = Path(__file__).resolve().parent
app = root/'dist'/'CodexModelSwitcher'
sys.path.insert(0,str(root/'tools'))
from package import package
from src.visuals import tile
for dep in (root/'requirements-build.txt').read_text('utf8').splitlines():
    if dep.strip():
        name,version=dep.split('==')
        if metadata.version(name)!=version:raise RuntimeError('Check pinned dependencies: '+name)

(root/'build').mkdir(exist_ok=True)
tile('app',256).save(root/'build/switcher.ico',sizes=[(s,s) for s in (16,24,32,48,64,128,256)])
subprocess.run([sys.executable,'-m','PyInstaller','--noconfirm','Switcher.spec'],cwd=root,check=True)

compiler=Path(os.environ['SystemRoot'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
bridge=app/'market/plugins/codex-model-switcher/CMSBridge.exe'
bridge.parent.mkdir(exist_ok=True,parents=True)
subprocess.run([compiler,'/nologo','/target:exe','/optimize+','/out:'+str(bridge),root/'src/Bridge.cs'],check=True)
for f in ('Install.cmd','Uninstall.cmd'):
    shutil.copy2(root/f,app/f)
for p in metadata.distribution('tomlkit').files:
    if p.name.startswith("LICENSE"):
        shutil.copy2(p.locate(),app/"tomlkit-LICENSE.txt")
shutil.copy2(Path(sys.base_prefix)/"LICENSE.txt", app/"Python-LICENSE.txt")
for p in metadata.distribution('pillow').files:
    if p.name.startswith("LICENSE"):
        shutil.copy2(p.locate(),app/"Pillow-LICENSE.txt")

for p in metadata.distribution("pyinstaller").files:
    if p.name=="COPYING.txt":
        shutil.copy2(p.locate(),app/"PyInstaller-COPYING.txt")
package(app)
