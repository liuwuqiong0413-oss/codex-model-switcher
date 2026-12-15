# -*- mode: python ; coding: utf-8 -*-
# Two bootloaders share one Python runtime.
a=Analysis(['src/ui.py','src/host.py'],pathex=['src'],binaries=[],datas=[('locales/*.json','locales')],hiddenimports=[],
           excludes=['numpy','PIL._avif','PIL._webp','PIL._imagingft','PIL._imagingcms','pytest','IPython','matplotlib','pandas','scipy','setuptools'])
# Windows provides UCRT and API sets. Use the separately installed Microsoft
# Visual C++ x64 runtime instead of redistributing developer-machine DLLs.
a.binaries=[entry for entry in a.binaries if not entry[0].lower().split('/')[-1].startswith(
    ('vcruntime','msvcp','ucrtbase','api-ms-win-','concrt','vcomp'))]
pyz=PYZ(a.pure)
scripts=a.scripts[:-2]
ui=EXE(pyz,scripts+[a.scripts[-2]],[],exclude_binaries=True,name='Switcher',icon='build/switcher.ico',console=False,upx=False,disable_windowed_traceback=True)
host=EXE(pyz,scripts+[a.scripts[-1]],[],exclude_binaries=True,name='CMSHost',console=True,upx=False)
dist=COLLECT(ui,host,a.binaries,a.datas,strip=False,upx=False,name='CodexModelSwitcher')
