**Windows x64 · Pre-release · Unsigned**

Switch the default provider for new Codex chats, ask DeepSeek for an independent review, and see what the local assistant used. This is the first public preview of Codex Model Switcher, an independent community project.

## Highlights

- Restore the OpenAI configuration while preserving unrelated edits. Keep ChatGPT sign-in separate from third-party keys.
- Choose DeepSeek Pro or Flash for a second opinion. Review the outgoing text and approve or decline each request.
- Open **Usage & billing** on either DeepSeek card for that model’s local records. Pro and Flash share a DeepSeek wallet. Only DeepSeek supports balance checks.
- Review token counts, cache hits and local CNY or USD estimates, or pin the compact widget. Imports require an explicit file selection.
- Switch between light, dark and system themes. English and Simplified Chinese are complete. Eight other language previews fall back to English.

## Install or upgrade

1. Download **CodexModelSwitcher-1.3.0-rc.1-win-x64.zip** and **SHA256SUMS.txt**. The separate **CodexModelSwitcher-1.3.0-rc.1-source.zip** contains the source and build instructions.
2. Use Windows x64 with Store/MSIX Codex and the [Microsoft Visual C++ x64 runtime](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist). Python is bundled. Check the ZIP with PowerShell before extraction.

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath .\CodexModelSwitcher-1.3.0-rc.1-win-x64.zip
```

3. If upgrading, restore the original provider, close Codex and run **Uninstall.cmd** from the old folder. Keep encrypted data if desired. Extract the new archive to a permanent, trusted folder and open **Install.cmd**.
4. Confirm the location, configure separate API keys in the local panel and restart Codex after switching. Verify the actual model in a new chat.

## Preview limits

Tested locally with MSIX Codex 26.1209.5187.0 and bundled CLI 0.177.4 using isolated configuration and simulated model responses. No real account or paid inference was tested. Existing threads do not migrate between providers. OpenAI API and OpenRouter templates remain experimental.

Local cost estimates start with the December 15, 2026 price snapshot and are separate from official bills. No automatic project upload or telemetry. Selecting a third-party primary lets Codex send subsequent task context to that service.

[English guide](https://github.com/liuwuqiong0413-oss/codex-model-switcher/blob/v1.3.0-rc.1/README.md) · [中文指南](https://github.com/liuwuqiong0413-oss/codex-model-switcher/blob/v1.3.0-rc.1/README.zh-CN.md) · [Privacy](https://github.com/liuwuqiong0413-oss/codex-model-switcher/blob/v1.3.0-rc.1/PRIVACY.md) · [Report a problem](https://github.com/liuwuqiong0413-oss/codex-model-switcher/issues/new/choose)
