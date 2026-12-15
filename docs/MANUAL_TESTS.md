# Release acceptance checklist

Use a disposable Windows account. Keep personal projects and all live keys out of CI.

- [ ] Confirm the Microsoft Visual C++ x64 runtime is available on a clean Windows account.
- [ ] Verify both ZIP digests, extract the entire Windows archive and confirm SmartScreen and organization requirements. Never disable security checks.
- [ ] Confirm the bundled CLI version, install using Install.cmd, cancel and try again. Verify only the expected local marketplace and plugin are added. Verify the Start shortcut after approval.
- [ ] Test first-run Windows language detection and saved language on relaunch. Switch light, dark and system themes. Check the high-DPI display and a second monitor. Verify Tab, Enter, Escape and screen-reader access.
- [ ] In a disposable MSIX environment, run the isolated tests below. Compare the pre/post fixture including sandbox, project, MCP and dummy login data.
- [ ] Only with a separately authorized test key, confirm model discovery, latency, unsuccessful authorization, model selection, SSE and tool calls. Never run live tests on forks.
- [ ] Restart the test client after saving work. Verify the model in a new chat, observe Custom or named models, switch back to continue old threads. Do not infer runtime state from a file.
- [ ] With OpenAI primary, decline a DeepSeek request. Verify no request was sent. With separate approval send one non-sensitive public sentence and verify the independent summary.
- [ ] Export/import fake custom providers. Check the file for secrets. Add an unrelated setting and restore a backup. Uninstall while keeping data, then test removal with both wipe options on synthetic data only.

- [ ] Verify Ctrl+U, pinned mode, both themes, high contrast fallback, keyboard focus, display scaling and returning from the widget.
- [ ] With explicit live authorization compare each wallet, timestamps, thresholds and recharge destination. Confirm that closing the window stops new queries.
- [ ] Re-import a synthetic file, compare daily counts and currencies, change the key, check stale-cache behavior, then clear local usage.
- [ ] Inspect the full assistant request and decline. Verify that no pending charge appears in local usage.

Local isolated checks after building on a machine with Codex Desktop installed:

```powershell
$env:CMS_TEST_MSIX='1'
python -m unittest discover -s tests -p "test_*.py"
python tests/integration.py
```

The integration fixture starts a temporary loopback server, uses dummy credentials and overrides the model transport only for its isolated process. The user desktop must not be restarted by these tests.
