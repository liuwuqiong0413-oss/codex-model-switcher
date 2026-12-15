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

面向 Windows 版 Codex 的开源模型切换器。保留 ChatGPT 登录，按需调用 DeepSeek 复核代码，或在本地查看 Token 用量和预估费用。

<p align="center">
  <a href="https://github.com/liuwuqiong0413-oss/codex-model-switcher/releases/download/v1.3.0-rc.1/CodexModelSwitcher-1.3.0-rc.1-win-x64.zip"><img src="https://img.shields.io/badge/%E4%B8%8B%E8%BD%BD%20Windows%20x64%20%E5%AE%89%E8%A3%85%E5%8C%85-v1.3.0--rc.1-345EE7?style=for-the-badge" alt="下载 Windows x64 安装包"></a>
  <br>
  <a href="https://github.com/liuwuqiong0413-oss/codex-model-switcher/releases/tag/v1.3.0-rc.1">预发布说明</a> · <a href="https://github.com/liuwuqiong0413-oss/codex-model-switcher/releases/download/v1.3.0-rc.1/SHA256SUMS.txt">SHA-256</a> · <a href="https://github.com/liuwuqiong0413-oss/codex-model-switcher/releases/download/v1.3.0-rc.1/CodexModelSwitcher-1.3.0-rc.1-source.zip">源代码</a>
</p>

[操作手册](docs/USER_GUIDE.md) · [兼容性矩阵](docs/COMPATIBILITY.md) · [发布指南](docs/RELEASE.md)

**非官方独立项目，与 OpenAI 或 DeepSeek 没有授权或合作关系。**

![简体中文面板，模拟数据](docs/light.png)

[深色预览](docs/dark.png) · [API 设置](docs/settings.png)

## 核心功能

- **切换默认模型**。选择 OpenAI 官方模型、DeepSeek Pro、Flash 或自定义服务，保存前自动备份。回滚时保留后来添加的无关配置。
- **按次授权协作**。保留 OpenAI 主模型，先检查准备发送的片段，再允许 DeepSeek 分析、审查或给出代码建议。
- **在本地管理凭据**。Windows DPAPI 加密密钥与备份。界面支持深浅主题、系统跟随、键盘操作和语言切换。

## 用量与双模型协作

点击 DeepSeek Pro 或 Flash 卡片里的「用量与费用」查看对应模型的本地记录。仅支持查询 DeepSeek 官方余额，两个模型共用账户。按 **Ctrl + U** 也可打开概览、明细和价格目录，可按来源、模型和时间筛选，支持置顶悬浮小窗。余额刷新需确认，仅查询官方余额。估算费用来自本地记录，未覆盖整个账户。协作面板可选择任务、试算并复制草稿，在 Codex 发起后另行逐次授权。详见[用量与费用指南](docs/USAGE_BILLING.md)。

![模拟用量与余额，非真实账户](docs/usage.png)

## 安装与开始

下载 [Windows x64 ZIP](https://github.com/liuwuqiong0413-oss/codex-model-switcher/releases/download/v1.3.0-rc.1/CodexModelSwitcher-1.3.0-rc.1-win-x64.zip) 和 [SHA256SUMS.txt](https://github.com/liuwuqiong0413-oss/codex-model-switcher/releases/download/v1.3.0-rc.1/SHA256SUMS.txt)。若系统缺少运行库，请先安装微软官方 [Visual C++ x64 运行库](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist)。本项目不附带微软运行库。

1. 目标环境为 Windows x64、商店 MSIX 版 Codex。隔离测试基线为 26.1209.5187.0，内置 CLI 0.177.4。程序依赖系统 .NET Framework、Windows PowerShell 和 DPAPI，运行包自带 Python/Tk。无需 CC Switch 和管理员权限。
2. 使用经核验的 1.3.0-rc.1 Windows ZIP。与可信 SHA256SUMS.txt 对比，完整解压到长期保留的私有目录，双击 Install.cmd。程序未签名，请遵守组织和系统安全策略。
3. 选择语言、核对路径并确认注册。偏好设置支持即时切换语言和跟随系统主题。更新旧版前先切回官方并卸载旧目录，可以保留密钥和历史。
4. 在本地 API 设置保存独立密钥。连接测试仅按次查询模型列表并显示耗时。余额查询有独立的授权开关。选择切换后，保存工作、退出并重开 Codex，新建聊天核对模型。只想让 DeepSeek 辅助时保留 OpenAI 主模型，调用插件并逐次确认发送文本。

## 兼容性

| 路径 | 状态 |
|---|---|
| 官方 ChatGPT | 保留原登录和模型字段，可恢复 |
| DeepSeek Pro / Flash | 预设、助手和本地模拟流式链路。真实付费推理未认证 |
| OpenAI API / OpenRouter | 添加供应商时选择实验性模板，自填模型 ID。独立计费 |
| 自定义 HTTPS / Qwen | 需要兼容 Responses、流式和工具调用，按端点验证 |
| Gemini、Claude、Kimi、GLM | 未确认直接支持，未附带适配器 |
| Ollama、LM Studio | 有单独的 Codex 使用路径，本面板不开放无认证 HTTP |

英语和简中资源齐全。繁中、日、韩、德、法、西、俄、巴西葡萄牙语为部分翻译预览，缺项显示英文。所有翻译待母语审校。欢迎按[翻译指南](docs/TRANSLATING.md)贡献。

## 安全、已知限制与卸载

- 密钥和配置历史由当前用户 DPAPI 保护。本地用量元数据以未加密的 SQLite 文件保存，可在用量面板清除。不读取 ChatGPT 登录凭据，不自动上传项目，无遥测、静默更新或自动路由。第三方主模型会收到后续任务上下文。只信任核验过的工作区与服务地址。导出仅含自定义预设元数据，地址仍可能敏感。[安全说明](SECURITY.md) · [隐私](PRIVACY.md)
- **为什么显示未知？** 面板读取默认配置，无法确认桌面活动线程。不要把模型列表成功当作推理验证。
- **能跨供应商续聊吗？** 请切回原供应商继续旧线程。切换器不会迁移历史。备份回滚仅合并模型字段。
- **如何卸载？** 退出 Codex，使用 Uninstall.cmd，分别选择恢复模型、清除密钥、备份和本地用量。成功解除注册后再删除目录。

## 参与贡献

欢迎提交脱敏的复现步骤、兼容性测试或翻译。安全问题请按安全政策私下报告。

[参与贡献](CONTRIBUTING.md) · [路线图](ROADMAP.md) · [MIT 许可证](LICENSE) · [第三方声明](THIRD_PARTY_NOTICES.md)
