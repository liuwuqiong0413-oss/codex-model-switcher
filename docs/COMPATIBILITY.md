# Provider compatibility · 2026-12-14

The desktop client, its embedded server, a provider and the switcher are separate layers. A 200 response from GET /models proves neither inference nor tool use. Primary candidates must support Responses, SSE and the necessary tools. The only auxiliary implementation supplied here is the consent-gated DeepSeek MCP tool.

| Provider | Evidence and protocol | Switcher status |
|---|---|---|
| OpenAI Official | [Codex authentication](https://learn.chatgpt.com/docs/auth), built-in provider and native ChatGPT login | Preserve and restore settings. No account-token handling or online login test |
| OpenAI API | [POST /v1/responses](https://developers.openai.com/api/reference/resources/responses/methods/create), separately billed API key | Experimental HTTPS template. Enter an available model ID. No subscription conversion |
| DeepSeek | [Official Codex guide](https://api-docs.deepseek.com/quick_start/agent_integrations/codex/), [Responses and streaming](https://api-docs.deepseek.com/guides/responses_api/) | Pro and Flash presets. Both selected through isolated Codex with mock SSE. Auxiliary approval path tested with mocks. No live inference qualification |
| Custom | [Codex provider contract](https://learn.chatgpt.com/docs/config-file/config-advanced) | User-defined HTTPS Bearer Responses endpoint. Protocol and tool compatibility remain the operator's responsibility |
| OpenRouter | [Provider setup](https://openrouter.ai/blog/tutorials/codex-cli-openrouter/) and [Responses](https://openrouter.ai/docs/api/api-reference/responses/create-responses) | Experimental endpoint template. Model-specific routing and data policy need review |
| Google Gemini | [OpenAI compatibility](https://ai.google.dev/gemini-api/docs/openai) documents Chat Completions | No direct preset. Require a separately verified Responses gateway or adapter |
| Anthropic Claude | [Compatibility layer](https://platform.claude.com/docs/en/cli-sdks-libraries/libraries/openai-sdk) covers Chat Completions | No direct preset. Needs verified routing or adapter |
| Qwen | [Model Studio Responses](https://www.alibabacloud.com/help/en/model-studio/compatibility-with-openai-responses-api) for selected models, workspace and region-specific addresses | Custom candidate only. No automatic endpoint guessing |
| Kimi | [Provider formats](https://www.kimi.com/code/docs/en/kimi-code-cli/configuration/providers) describe Moonshot-compatible chat access | Direct Responses support not established for this integration. Adapter research only |
| GLM | [Z.AI tool guide](https://docs.z.ai/guides/capabilities/mcp-call) uses Chat Completions | Direct Responses support not established. No plugin adapter |
| Ollama | [Native Codex CLI workflow](https://docs.ollama.com/integrations/codex) | Separate CLI path. Unauthenticated local HTTP is outside the switcher's HTTPS boundary |
| LM Studio | [Codex integration](https://lmstudio.ai/docs/integrations/codex) documents /v1/responses | Separate local workflow. No local HTTP preset or tested desktop route |

No upstream provider endorsement or live service certification. An unlisted model can still be valid on a server without model-list support. Do not weaken transport security to test a candidate. See [the acceptance checklist](MANUAL_TESTS.md).
