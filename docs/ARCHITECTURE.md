# 技术架构与安全边界

## 组件

| 文件 | 职责 |
| --- | --- |
| market/.agents/plugins/marketplace.json | 本地市场目录 |
| market/plugins/codex-model-switcher | Agent Plugins 1.0 清单、stdio MCP 模板及协作 Skill |
| src/deploy.py、client.py | MSIX 发现、兼容性检查、注册、解除注册、快捷方式 |
| src/config.py | TOML 解析、模型字段合并、快照、原子替换、校验与恢复 |
| src/providers.py、vault.py | 预设、URL 和协议边界、模型目录、密钥与加密存储 |
| src/ui.py、visuals.py | 独立 Tk 窗口，浅色与深色模式、遮罩输入、逐项确认、备份选择 |
| src/i18n.py、locales/、src/preferences.py | 操作系统语言识别、资源回退、插值、日期与复数、首次设置、主题跟随、预设交换 |
| tools/check_locales.py、guard.py、package.py | 语言资源检查、Git 与归档扫描、受限文件清单、双 ZIP 与 SHA-256 校验 |
| src/Bridge.cs、host.py | 插件内可执行入口、标准流转发、凭据助手和 MCP 分入口 |
| src/assistant_mcp.py | JSON-RPC 初始化、工具清单、同意窗口、DeepSeek 辅助分析 |
| Switcher.spec、build.py | 同一运行库的窗口版和控制台版、桥接程序编译及 ZIP |
| src/fluent.py、dashboard.py、collaboration.py | DWM 窗框、本地模糊背景、仪表盘、悬浮小窗、任务草稿与逐次授权 |
| src/billing.py、pricing.py | 独立余额查询、SQLite 元数据账本、版本化 Decimal 费率、可选 JSONL 导入 |

## 数据流

安装器生成用户专属的市场副本。Codex CLI 创建和删除自身市场、插件记录及缓存，安装器对比无关配置的语义并限制操作的插件 ID。Agent Plugins 要求 stdio 命令为裸命令或插件内路径，故使用 ./CMSBridge.exe。它只传递 MCP 标准流到安装目录下的 CMSHost.exe mcp，不解释 shell 字符串，也不负责输出凭据。

面板写入的目标字段是 model、model_provider、model_reasoning_effort、model_catalog_json。仅活动期存在由本工具创建的 model_providers.cms_deepseek 或 cms_x… 表。第三方主模型由 Codex 自己调用。DeepSeek 目录同时列出两个模型，使用本地编写的简化元数据，未开启额外搜索、自动批准或强制登录。自定义模型依赖供应商或 Codex 默认元数据。官方预设沿用 Codex 本身的内置目录或原先的目录。

配置切换读取窗口所见版本，在本工具进程间加锁，使用 tomllib 与 tomlkit 做解析和语义差异核对。记录当前状态，写入同目录随机临时文件并刷新，再次比较原字节后使用 os.replace。回读并在一次性 CODEX_HOME 中执行内置 CLI 启动校验。校验失败且未发现外部新版本时自动还原。正常历史回滚只合并模型字段。其他进程不遵守该文件锁时，比较和替换之间仍有极短的竞争窗口。安装与卸载使用官方 CLI 的多步操作，无法保证断电下跨文件事务。TOML 工具可能调整空行和引号。校验不证明目标 API 可用。

## 安全与隐私

- 数据位于 %LOCALAPPDATA%\CodexModelSwitcher\配置目录路径散列前16位。keys、providers.dpapi、records.dpapi、installed.dpapi、history 按当前用户 DPAPI 加密。模型目录、市场、程序路径和主题没有密钥。密钥按供应商组和目标根地址隔离。请限制目录写入权限。
- auth.command 只由桌面 MSIX 目录下的 codex.exe 父进程通过管道调用，检查已登记的供应商表及地址标识。令牌经 stdout 私有管道交给 Codex，绝不通过命令参数、环境变量或诊断日志传递。无 ChatGPT 令牌读取或转发代码。DPAPI 无法防御同一账户下的恶意进程。凭据助手无法看到宿主最终合并的网络目的地，请仅信任已审查的项目、CLI 参数、策略、代理和 profile，避免其他配置层覆盖 API 地址。
- 面板及 MCP 请求限制 HTTPS，不跟随重定向、不自动继承代理、不展示服务器错误正文。自定义目标由用户指定，需要自行信任。主模型传输由 Codex 控制，切换后的上下文不经过本插件的逐次审核。
- MCP 仅开放 open_switcher 与 consult_deepseek。后者校验全局配置、文本长度和常见敏感模式，不自行遍历项目。每次请求均展示全文并允许拒绝。不自动重试、不开自动路由。模式检测不能识别所有隐私数据，也无法证明实际主线程身份。用户应核实屏幕上的主模型和发送内容。
- 使用本地依赖 tomlkit、Pillow、Python/Tk、PyInstaller 和系统 .NET Framework。公开预览版需要系统提供 Microsoft Visual C++ x64 运行库。没有常驻 HTTP 监听、后台计划任务、客户端注入、管理员服务或策略更改。仅测试脚本启动临时回环 HTTP 模拟器。
