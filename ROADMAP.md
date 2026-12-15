# Roadmap

## Release gate

Collect clean-runner CI results, sign and verify the Windows package, verify the external Visual C++ prerequisite, audit screenshots, verify a disposable desktop setup and have native speakers review key prompts. Track verified combinations by client and provider version.

## Next iterations

- Complete the eight preview catalogs. Add right-to-left testing before adding RTL languages.
- Test more providers against independent contracts for model list, streaming, tools and history. Extend the versioned catalog only with dated official tariffs and corresponding tests. Refresh the holiday calendar before 2028.
- Windows tray is feasible through [Shell_NotifyIcon](https://learn.microsoft.com/en-us/windows/win32/api/shellapi/nf-shellapi-shell_notifyiconw). It needs an explicit background lifecycle and an exit command. No tray process in this build.
- A [RegisterHotKey](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-registerhotkey) shortcut must handle collisions, opt-out and unregister on exit. Prefer opening the confirmation panel over silent provider changes.
- Quick changes within one provider depend on the native model picker. No documented plugin override of the active desktop thread. Retain explicit consent and new-chat guidance.
- Optional updates need signed metadata, trusted digest, signature checks, user confirmation, rollback and a preference to disable checks. No automatic network calls until those controls ship.

## Longer term

Abstract DPAPI, the launcher, shortcut registration and desktop discovery before targeting macOS and Linux. Consider reviewed community presets, narrowly scoped routing policies and richer comparison tools only after consent and data-boundary reviews.
