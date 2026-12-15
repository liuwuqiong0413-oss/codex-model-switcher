# 用量与费用 · Usage & Billing

在 DeepSeek Pro 或 Flash 卡片中点击「用量与费用」，打开时会筛选对应模型的本机协作记录。只有 DeepSeek 支持官方余额查询，两个模型共用账户余额。也可按 **Ctrl + U** 打开面板。以下截图使用模拟数据，无法代表任何真实账户的余额或支出。

![本地记录及双币种余额模拟示例](usage.png)

[English preview](usage-dark.png) · [协作面板](collaboration.png) · [悬浮小窗](widget.png)

## 使用说明

- **概览** 按本机自然日查看最近 1、7、30 或 90 天的用量。可按来源、供应商和模型筛选。主面板的今日数字仅包括本机协作。小窗共用当前筛选条件，置顶显示。关闭后停止该窗口的定时刷新，无常驻服务。
- **余额** 点击「刷新余额」，批准使用已保存的 DeepSeek 密钥向官方站点发送 GET。此操作不调用模型。服务器若返回两种币种会逐个列出。切换估算币种不会换算或修改实际余额。充值链接只打开浏览器，插件不会付款。
- **显示与提醒** 设置 CNY 和 USD 各自的低额阈值，默认 10 和 2。低余额或不可用状态在面板和小窗显示。自动查询默认关闭，可授权本次窗口每 5、15、30、60 分钟查询。缓存 5 分钟，手动刷新绕过缓存。网络失败保留上次快照与错误提示，密钥变化后旧快照失效。关闭窗口不会撤回已发出的请求。
- **请求明细** 最新 1,000 条逐条显示，可横向滚动核对时段、价格版本和数据来源。合计覆盖筛选区间全部记录。各项只加总可用字段，缺失显示破折号。请求失败或超时不表示服务商一定未扣费。官方账单需要到服务商核查。
- **协作** 在主面板点「协作说明」或「双模型协作」，选择模式和辅助模型。可填预测的未命中输入、输出 Token 进行试算。只有用户主动复制草稿后才写系统剪贴板，剪贴板历史可能保留副本。请在确认 OpenAI 为主模型的对话粘贴并发送。面板不能启动或监控 Codex 当前线程，并行分析由主模型组织，无法保证同时执行。实际 MCP 窗口展示完整待发文本，可切换 Pro/Flash、拒绝或仅同意一次。55 秒后默认取消。发送内容可能收费。
- **清除** 在显示设置清除整个本地账本与余额缓存，或卸载时单独勾选清除用量。清除不影响第三方保存的数据。请勿把统计文件放进公开仓库。

## 数据范围与可信度

1. 本机协作只记录由本工具直接发送的辅助请求，按请求时间记录。开始发送时写入待完成记录，返回后保存终态和 [Responses usage](https://api-docs.deepseek.com/guides/responses_api/)。进程中断时保留未确定状态。拒绝发送、查询余额、测试模型列表均不计入。正常请求无需读取聊天文件。
2. 可选导入仅访问用户在文件对话框选择的一份 UTF-8 JSONL，上限 16 MiB。本机解析时文件可能包含对话内容。兼容部分 Codex 会话事件，要求 session_meta 的 id、model_provider，turn_context 的 model，event_msg/token_count 的时间、last_token_usage 和 total_token_usage。用最后一次增量，累计值只用于去重。同一会话重复或未增长的计数不重复计入，缺失或重置的计数可能漏计。上报状态不能证明推理成功。仅 cms_deepseek 映射至内置 DeepSeek 计价。对自定义通道不猜测价格。
3. API 导入接受经用户整理的 Responses 最终事件 JSONL，顶层需添加 provider 标识，例如 deepseek。仅处理 response.completed、response.incomplete、response.failed。response 中需要 id、created_at（Unix 秒）和 model。流式 delta 不累计。原始 SSE 文本需先整理为上述 JSON 行。没有可靠的相同请求 ID 时，不跨不同来源推断费用，面板一次只统计一个来源。相同供应商的相同响应 ID 只保留第一条。重试收到不同响应 ID 时是独立请求。
4. 三类数据均不代表整个账户。官方[余额接口](https://api-docs.deepseek.com/api/get-user-balance/)仅返回当前状态和各钱包数据。无法从余额差值推断消费，未接入官方交易历史。插件不订阅用户桌面全量请求，默认不会浏览会话目录。

## 价格与时间

[人民币价格](https://api-docs.deepseek.com/zh-cn/quick_start/pricing/)和[美元价格](https://api-docs.deepseek.com/quick_start/pricing/)在 2026-12-15 核对。src/pricing.py 存放独立币种的每百万 Token 费率、来源和本地生效版本。当前版本从当天北京时间零点覆盖，不将现价回填更早的未核实记录。新增价格时追加版本，保留旧版。入账时保存估算结果，后续查阅不重新计算。

费用按 Decimal 计算。先用总输入减命中得到未命中，再分别将命中、未命中和输出乘以各自单价，求和后除以一百万。缓存命中率为有明细的命中数之和除以对应总输入。缺少任一计价字段、模型或时段无法匹配时不生成费用。未包括账户专属折扣、订阅或其他按次计费项目。

使用北京时间周一至周五 09–12 时、14–18 时的高峰窗口，前闭后开。[2026 年节假日安排](https://www.beijing.gov.cn/cs/gncs/zcwj/202603/t20260327_4568275.html)在本地价表生效后已无剩余假期。[2027 年安排](https://chinajob.mohrss.gov.cn/h5/c/2026-11-09/635850.shtml)用于排除放假日。周末均按空闲计。未收录年份无法判断节假日的高峰窗口不估价。官方实际计费时间可能不同，导入会话时间尤其可能晚于请求开始时间。

## 设计调查与实现边界

[DSH Usage Billing](https://github.com/kenz1117/dsh-ui-usage-billing) 使用 MIT 许可。[目录清单](https://kenz1117.github.io/dsh-ui-usage-billing/catalog-source.json)用于 DSH 插件发现，不能为 Codex 提供账单数据。参考项目通过宿主会话持久化能力折叠事件，并维护独立账本。侧栏指标连接详细图表、价格目录和余额，部分统计涉及汇率和混合峰谷比例。本项目独立实现，未引入其代码、图形或运行依赖。保留原币种，按单条记录时间选价。

[Codex App Server](https://learn.chatgpt.com/docs/app-server) 有 thread/tokenUsage/updated 通知，本机内置协议的 ThreadTokenUsage 同时有 last 和 total。没有发现本地 MCP 可以直接旁听另一个桌面实例全部线程的受支持入口。不会注入进程或自动启动代理。

界面延用 Python/Tk 和 Pillow。通过 [DWM 系统背景](https://learn.microsoft.com/en-us/windows/win32/api/dwmapi/ne-dwmapi-dwm_systembackdrop_type)向 Windows 11 请求主窗口与临时窗口材质。窗口内容区的 Tk 控件通常会遮盖系统背景。滑块调整本地绘制的背景和高斯模糊半径，不调整系统 Acrylic 半径，也不采集桌面图像。高对比度、远程会话、系统关闭透明效果或不支持该 API 时回退。读屏器和所有 GPU 环境仍待人工验证。

## English quick reference

Choose Usage & billing beside DeepSeek Pro or Flash to open that model’s local records. Only DeepSeek supports balance lookup. Both models share one wallet. Ctrl+U also opens the dashboard. Choose one source, date range, provider and model. Pricing is a local estimate using the selected tariff currency. Wallet balances keep their original currencies. No exchange rate or account-wide invoice is inferred. Manual refresh requires approval. Optional automatic refresh lasts for the current dashboard session only. A prior balance can be stale. Unknown values use a dash.

Local assistant calls record token metadata only. JSONL import is opt-in for one file, up to 16 MiB. The dashboard stores a SQLite ledger locally and protects wallet snapshots with current-user DPAPI. Review the [privacy policy](../PRIVACY.md) before importing. Clear records in Display & alerts or during removal. The widget closes with the panel.

The collaboration panel prepares a request to paste in Codex. It never initiates a chat on its own. Review the actual outgoing payload in the MCP approval window. The optional estimator takes expected uncached input and output counts. Declining sends nothing.
