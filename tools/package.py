from pathlib import Path
import hashlib
import zipfile
import shutil
from guard import ROOT, VERSION, BASE, RELEASE, scan, verify, history

ROOT_FILES="LICENSE README.md README.zh-CN.md VERSION CHANGELOG.md THIRD_PARTY_NOTICES.md SECURITY.md PRIVACY.md".split()
DOCS="""PROJECT_AUDIT.md SECURITY_AUDIT.md ARCHITECTURE.md FEASIBILITY.md TEST_REPORT.md
USER_GUIDE.md COMPATIBILITY.md TRANSLATING.md RELEASE.md RELEASE_NOTES.md MANUAL_TESTS.md
icon.png light.png dark.png settings.png en.png en-dark.png
USAGE_BILLING.md usage.png usage-dark.png collaboration.png widget.png""".split()
MARKET=[".agents/plugins/marketplace.json"]+["plugins/codex-model-switcher/"+s for s in (
    "mcp.json","plugin.json","skills/model-switcher/SKILL.md")]
ENTRIES=["Install.cmd","Uninstall.cmd"]
SHARED=ROOT_FILES+ENTRIES+['docs/'+f for f in DOCS]+['market/'+f for f in MARKET]+[
    "CONTRIBUTING.md","CODE_OF_CONDUCT.md","ROADMAP.md","notices/expat.txt","notices/OpenSSL.txt"]


def source():
    names=SHARED+"""build.py Switcher.spec requirements-build.txt .gitignore .gitattributes
src/Bridge.cs .github/PULL_REQUEST_TEMPLATE.md .github/ISSUE_TEMPLATE/bug.yml
.github/ISSUE_TEMPLATE/feature.yml .github/workflows/windows.yml""".split()
    for pattern in ('src/*.py','tests/*.py','tools/*.py','locales/*.json'):
        names.extend(p.relative_to(ROOT).as_posix() for p in ROOT.glob(pattern))
    for name in sorted(names):
        path=ROOT/name
        assert path.resolve().is_relative_to(ROOT) and not path.is_symlink()
        scan(name,path.read_bytes())
        yield path


def package(app):
    history()
    RELEASE.mkdir(parents=True,exist_ok=True)
    for name in SHARED:
        target=app/name
        target.parent.mkdir(exist_ok=True,parents=True)
        shutil.copy2(ROOT/name,target)
    hashes=[]
    for kind,paths,base,folder in [('source',source(),ROOT,'codex-model-switcher'),
                                   ('win-x64',sorted(app.rglob('*')),app,app.name)]:
        out=RELEASE/(BASE+'-'+kind+'.zip')
        with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
            for path in paths:
                if path.is_file():
                    assert path.resolve().is_relative_to(base) and not path.is_symlink()
                    z.write(path,Path(folder)/path.relative_to(base))
        hashes.append(hashlib.sha256(out.read_bytes()).hexdigest()+'  '+out.name)
    (RELEASE/'SHA256SUMS.txt').write_text('\n'.join(hashes)+'\n','ascii')
    shutil.copy2(ROOT/'docs/RELEASE_NOTES.md',RELEASE/'RELEASE_NOTES.md')
    verify()
    print("Release candidate",VERSION,RELEASE.name)


if __name__=='__main__':
    print("Checked",len(list(source())),"source files")
