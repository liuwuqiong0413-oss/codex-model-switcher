# Changelog

## 1.3.0-rc.1 · 2026-12-15

- Prepared the Windows preview with CPython 3.14.11 and PyInstaller 6.22.3. Microsoft runtime DLLs are excluded.
- Moved Usage & billing to the two DeepSeek cards. Each opens model-specific records with the shared DeepSeek wallet.
- Added [usage tracking and a dashboard](docs/USAGE_BILLING.md), window-scoped automatic balance checks, low balance notices, and an optional always-on-top widget.
- Added immutable local estimates using published CNY and USD tariffs, explicit JSONL import and local data removal.
- Updated collaboration drafting, one-time approval and application dialogs. Added DWM material requests and adjustable blurred artwork.

## 1.2.0-rc.1 · 2026-12-14

Earlier local release candidate. Adds two complete locale catalogs, eight previews, system theme, onboarding, API templates, timed discovery, metadata exchange, content checks and Windows release automation.


## 1.1.0 · 2026-12-14

- 面板按显示器 DPI 绘制，更新明暗主题、应用图标、模型卡片和操作按钮。
- 设置窗口支持推理强度分段选择，备份列表分列显示。
- 保持模型、MCP 协议、认证与存储兼容。

## 1.0.0 · 2026-12-14

- 首次发布 Windows x64 中文面板与本地市场插件。
- 新增 OpenAI 官方恢复、DeepSeek Pro / Flash 双模型目录及自定义 Responses 地址。
- 新增 DPAPI 凭据助手、配置并发检查、加密快照和按模型字段回滚。
- 新增 MCP 协作确认窗口、独立分析、代码建议、审查、交叉复核及 Skill 汇总流程。
- 加入真实桌面内置 CLI 和本机模拟 Responses 服务的集成测试。
