<p align="center">
  <img src="docs/icon.png" width="88" height="88" alt="Codex Model Switcher">
</p>
<h1 align="center">Codex Model Switcher</h1>
<p align="center"><strong>Switch smarter. Collaborate across models. Stay in control.</strong></p>
<p align="center">
  <a href="README.md">English</a> &nbsp;·&nbsp; <a href="README.zh-CN.md">简体中文</a>
</p>
<p align="center">
  <a href="https://github.com/liuwuqiong0413-oss/codex-model-switcher/stargazers"><img src="https://img.shields.io/github/stars/liuwuqiong0413-oss/codex-model-switcher?style=flat-square&amp;color=526ff2" alt="Stars"></a>
  <a href="https://github.com/liuwuqiong0413-oss/codex-model-switcher/releases"><img src="https://img.shields.io/github/v/release/liuwuqiong0413-oss/codex-model-switcher?include_prereleases&amp;style=flat-square&amp;color=5667d8" alt="Release"></a>
  <a href="https://github.com/liuwuqiong0413-oss/codex-model-switcher/releases"><img src="https://img.shields.io/github/downloads/liuwuqiong0413-oss/codex-model-switcher/total?style=flat-square&amp;color=138471" alt="Downloads"></a>
  <a href="https://github.com/liuwuqiong0413-oss/codex-model-switcher/blob/main/LICENSE"><img src="https://img.shields.io/github/license/liuwuqiong0413-oss/codex-model-switcher?style=flat-square&amp;color=116b62" alt="MIT License"></a>
  <a href="https://github.com/liuwuqiong0413-oss/codex-model-switcher/releases/tag/v1.3.0-rc.1"><img src="https://img.shields.io/badge/Windows-x64-0078d4?style=flat-square" alt="Windows x64"></a>
  <a href="https://github.com/liuwuqiong0413-oss/codex-model-switcher/actions/workflows/windows.yml"><img src="https://github.com/liuwuqiong0413-oss/codex-model-switcher/actions/workflows/windows.yml/badge.svg?branch=main" alt="Windows CI"></a>
</p>

An open-source, privacy-first model switcher for Codex on Windows, featuring DeepSeek integration, multi-model collaboration, usage analytics, billing estimates, and a modern multilingual Fluent UI.

<p align="center">
  <a href="https://github.com/liuwuqiong0413-oss/codex-model-switcher/releases/download/v1.3.0-rc.1/CodexModelSwitcher-1.3.0-rc.1-win-x64.zip"><img src="https://img.shields.io/badge/Download%20Windows%20x64-v1.3.0--rc.1-345EE7?style=for-the-badge" alt="Download Windows x64"></a>
  <br>
  <a href="https://github.com/liuwuqiong0413-oss/codex-model-switcher/releases/tag/v1.3.0-rc.1">Public preview</a> · <a href="https://github.com/liuwuqiong0413-oss/codex-model-switcher/releases/download/v1.3.0-rc.1/SHA256SUMS.txt">SHA-256</a> · <a href="https://github.com/liuwuqiong0413-oss/codex-model-switcher/releases/download/v1.3.0-rc.1/CodexModelSwitcher-1.3.0-rc.1-source.zip">Source ZIP</a>
</p>

[Compatibility](docs/COMPATIBILITY.md) · [Security](SECURITY.md) · [Release checklist](docs/MANUAL_TESTS.md)

**Independent community project. No affiliation, endorsement or partnership with OpenAI or DeepSeek.** Release candidate 1.3.0-rc.1 is unsigned.

![English panel with simulated provider data](docs/en.png)

[Dark theme](docs/en-dark.png) · [Chinese panel](docs/light.png)

## What you can do

- **Choose a default for new chats.** Switch between the built-in provider, DeepSeek Pro or Flash, and custom HTTPS services. The panel backs up settings before switching.
- **Get an independent review.** Keep OpenAI as the primary model. Choose the excerpt, the task and the DeepSeek assistant, then review the outgoing text before each request.
- **Keep credentials local.** Protect saved keys with Windows DPAPI, restore model settings without replacing later edits, and choose a language and theme.

## Usage & billing

Choose **Usage & billing** on either DeepSeek card to see that model’s records. Official balance checks are exclusive to DeepSeek and both models share one account. Press **Ctrl+U** for local usage, token trends, cache hits, per-model estimates, timestamped records and a pin-on-top widget. DeepSeek balances are queried only with approval. The account balance and local cost estimates are independent. Select a JSONL file to import additional metadata. Read the [billing guide](docs/USAGE_BILLING.md) before importing.

![Synthetic balances and local usage in dark mode](docs/usage-dark.png)

## Install and try it

Download the [Windows x64 ZIP](https://github.com/liuwuqiong0413-oss/codex-model-switcher/releases/download/v1.3.0-rc.1/CodexModelSwitcher-1.3.0-rc.1-win-x64.zip) and [SHA256SUMS.txt](https://github.com/liuwuqiong0413-oss/codex-model-switcher/releases/download/v1.3.0-rc.1/SHA256SUMS.txt). If the runtime is missing, install the [Microsoft Visual C++ x64 Redistributable](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist) first. Microsoft runtime DLLs are excluded from this package.

Use Windows x64 and Store/MSIX Codex. The isolated test baseline is desktop 26.1209.5187.0, bundled CLI 0.177.4. The installer checks the bundled CLI, not an npm installation. The package includes Python/Tk and needs Windows PowerShell, .NET Framework and DPAPI. No elevated access or CC Switch required.

1. Obtain the Windows ZIP and trusted SHA256SUMS.txt. Compare the digest with Get-FileHash, extract all files into a permanent folder writable only by you and open **Install.cmd**. Follow Windows security prompts. Keep the folder in place.
2. Choose a language and review the local registration prompt. Open **Preferences** to switch language or follow the system theme. The panel also supports F5 and Ctrl+comma.
3. To use a third-party primary model, save a separate key in **API settings**. Optionally approve a timed model-list request. Click **Switch** and review the destination. Save your work, fully exit Codex and start a new chat after reopening. Check the actual model there.
4. For a second opinion without changing providers, keep OpenAI primary. Ask the plugin to compare an approved excerpt with DeepSeek. Inspect the whole text in the approval window. Choose Pro or Flash or decline. The primary model summarizes the differences.

## What works

| Provider | Scope |
|---|---|
| ChatGPT / OpenAI Official | Preserve native login and restore the original model fields |
| DeepSeek Pro and Flash | Built-in presets and assistant. Isolated Codex and local SSE mock tested, no live service certification |
| OpenAI API and OpenRouter | Experimental templates under Add provider. Enter your own model ID and API key. Separate billing |
| Custom HTTPS and Qwen | Operator-verified Responses, streaming and tool support required |
| Gemini, Claude, Kimi and GLM | No direct integration verified. No adapter bundled |
| Ollama and LM Studio | Separate local Codex paths. No unauthenticated HTTP preset |

See the [evidence matrix](docs/COMPATIBILITY.md). Model discovery alone cannot establish inference compatibility.

## Languages and privacy

English and Simplified Chinese cover all message IDs. Traditional Chinese, Japanese, Korean, German, French, Spanish, Russian and Brazilian Portuguese have partial preview translations with English fallback. All await native review. [Help translate](docs/TRANSLATING.md).

Windows DPAPI protects keys and backups for the current user. Local usage metadata is stored in an unencrypted SQLite file and can be cleared from the dashboard. No telemetry, background updater, automatic routing or project upload. Key-free preset exports can still contain private service names and URLs. Choosing a third-party primary lets Codex send subsequent task context to that service. Use only trusted configuration layers. Read [privacy](PRIVACY.md) and [security boundaries](docs/SECURITY_AUDIT.md).

## Known limitations, FAQ and removal

**Why is the running provider unknown?** The panel can verify global settings. It cannot inspect the active desktop thread. A model menu may show Custom. Cross-provider history transfer is not automatic. Return to the original provider to continue a thread.

**Can I undo a switch?** Use Backups to restore model fields while preserving later unrelated edits. A failed local validation triggers rollback unless an external edit is detected. A remote outage cannot trigger that local check.

**How do I upgrade or uninstall?** Close Codex and run Uninstall.cmd from the registered folder. Restore the pre-install model and choose whether to delete keys, backups and usage records. After successful removal delete the extracted directory. For upgrades, keep encrypted data if desired and install the new copy. Do not replace a running installation.

## Contribute

Send a minimal reproduction with synthetic data, test a provider or improve a translation. Report security issues privately.

[Contributing and building](CONTRIBUTING.md) · [Roadmap](ROADMAP.md) · [MIT](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md)
