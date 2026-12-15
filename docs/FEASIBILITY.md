# 可行性调查 · 2026-12-14

## 本机证据

Windows x64，系统版本 10.0.26300。Get-AppxPackage 及进程路径确认桌面程序是 OpenAI.Codex MSIX 26.1209.5187.0。app/resources/codex.exe --version 返回 0.177.4。使用内置 CLI，避免与 npm 版本混用。临时目录覆盖 CODEX_HOME，使用模拟配置和认证文件。运行包内置 Python 3.14.3、Tk 8.6 及所需依赖。

## 按优先级核查

1. [App Server](https://learn.chatgpt.com/docs/app-server) 和本机 app-server generate-json-schema 输出一致。ThreadStartParams、ThreadResumeParams、ThreadForkParams 有 modelProvider，TurnStartParams 只有 model 等参数，没有 provider。ModelProviderDefaultSetParams 明确作用于新线程和无作用域模型列表。跨供应商恢复会出现 modelProviderMismatch。可切回原供应商，或在自建客户端显式 fork。未找到插件可接管当前桌面线程或可靠读取实时供应商的公开入口。绝不自动复制历史到第三方。
2. [桌面设置](https://learn.chatgpt.com/docs/enterprise/connect-to-a-gateway) 在功能可用时可从 Model Providers 切换并新建聊天。[MCP UI](https://developers.openai.com/plugins/build/chatgpt-ui) 提供对话组件，不等同于修改宿主模型选择器。[配置参考](https://learn.chatgpt.com/docs/config-file/config-reference) 指明 model_catalog_json 启动时加载。没有证据表明插件可以强制当前桌面实例重新载入供应商和目录。MCP 重载不能证明模型已切换。
3. 采用本地辅助窗口，写入经校验的用户级默认配置，提示完整退出重开。实际供应商始终标为未知。[配置分层](https://learn.chatgpt.com/docs/config-file/config-basic) 中项目、启动参数、profile、管理策略可能影响结果。用户目录优先 CODEX_HOME，回退 %USERPROFILE%\.codex。
4. [插件打包](https://developers.openai.com/plugins/build/plugins) 支持根 plugin.json、mcp.json、skills/，旧 .codex-plugin 是兼容入口。[Hooks](https://learn.chatgpt.com/docs/hooks) 可处理生命周期事件，需审查，本项目不注册。使用 .agents/plugins/marketplace.json 本地市场。内置帮助实测有 plugin marketplace add/remove 和 plugin add/remove。Skill 负责协作步骤，stdio MCP 仅打开面板或请求一次人工确认的辅助分析。没有自动路由。

## 认证和协议

[OpenAI 自定义供应商](https://learn.chatgpt.com/docs/config-file/config-advanced#custom-model-providers) 支持 wire_api = "responses" 及 auth.command 输出令牌。不能与 env_key、experimental_bearer_token、requires_openai_auth 混用。[认证](https://learn.chatgpt.com/docs/auth) 与网关说明将 ChatGPT 认证限定于第一方推理。第三方单独计费。选用当前用户 DPAPI 和绝对路径助手，保留原认证存储。不能承诺第三方模式下所有账号功能均可用，也不绕过组织限制。

[DeepSeek Codex 接入](https://api-docs.deepseek.com/quick_start/agent_integrations/codex/) 给出 https://api.deepseek.com/、deepseek-v4-pro、deepseek-flash、独立模型目录和重启说明。采用必要的模型元数据，不执行其安装脚本，不照搬明文 token、强制登录方式、额外搜索或降低审查的设置。[Responses](https://api-docs.deepseek.com/guides/responses_api/) 支持 POST /responses、SSE、function 工具和部分扩展工具，previous_response_id 不支持，历史需客户端维护。另有 Chat Completions 和 Messages，但 Codex 主模型仅使用 Responses。[模型列表](https://api-docs.deepseek.com/zh-cn/api/list-models/) 支持 GET /models，适合用户确认后做鉴权和 ID 检查，无法证明推理成功。协议字段与 ID 需随供应商更新复核。

## 实施顺序

先用隔离目录验证本地市场、目录文件和内置 CLI，再实现 DPAPI、事务合并和提供商管理。随后接入中文窗口、逐次审核的 MCP、安装卸载和打包。最后用临时 CODEX_HOME、模拟 HTTP 和真实内置 CLI 离线验收。真实账号推理、桌面重启及写入用户配置留待用户授权。

## 实测补充 · 输入框下方的模型入口

[OpenAI 桌面模型指南](https://learn.chatgpt.com/docs/models?surface=app) 指明该控件可以选择可用模型和推理强度，有滑块时可进入高级选项。[App Server 模型列表](https://learn.chatgpt.com/docs/app-server) 按供应商返回模型。所测内置版本的 model/list 确实返回两个 DeepSeek ID，同一线程两次 turn/start 的模型选择也确实分别到达回环模拟服务。在新进程尝试以 openai 恢复此 DeepSeek 线程得到 -32600，错误文本明确拒绝更换供应商，未依赖固定 data.type。

[DeepSeek 官方接入说明](https://api-docs.deepseek.com/quick_start/agent_integrations/codex/) 同时列出显示 Custom 和显示实际模型名两种情况。引擎测试不足以证明当前桌面菜单的展示效果。没有修改真实配置或在真实 UI 里验证。插件不尝试把 OpenAI 与第三方 ID 混进同一份目录，这不能实现认证或路由的切换。

插件运行时还验证了 [Agent Plugins MCP 清单](https://agent-plugins.org/schemas/1.0.0/mcp.schema.json)。本机加载器拒绝以绝对路径作为插件 stdio 命令。最终使用插件内的相对路径可执行文件，已由 Codex 枚举并实际调用工具。
