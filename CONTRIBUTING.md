# Contributing

Use a Windows x64 development checkout, Microsoft Visual C++ x64 runtime and CPython 3.14.11 with Tk. Work in a virtual environment. Keep the build directory separate from any installed copy. Run these commands from the repository root.

```powershell
python -m pip install --only-binary=:all: -r requirements-build.txt ruff==0.14.10
ruff check --select F,E9 src tests tools build.py
python tools/check_locales.py
python tools/guard.py
python tools/package.py
python -m unittest discover -s tests -p "test_*.py" -v
python tests/layout.py
python tests/preferences_smoke.py
python tests/billing_preview.py
python build.py
python tools/guard.py --verify
```

Use fixture data only. The [manual checklist](docs/MANUAL_TESTS.md) covers the MSIX integration. Never use a contributor's actual home as a test fixture. A provider proposal needs official protocol evidence, a description of authorization and mock tests. Avoid bundling logos, catalogs, prompts or code without redistribution rights.

For translations see [the contributor guide](docs/TRANSLATING.md). Keep changes focused and explain what remains untested. Submit contributions under the project MIT license. Report vulnerabilities using [SECURITY.md](SECURITY.md).
