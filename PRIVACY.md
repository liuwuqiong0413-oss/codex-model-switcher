# Privacy

## Usage and billing

Approved wallet refresh sends only a GET with the saved DeepSeek key to the official balance endpoint. Auto-refresh is off by default and applies to one open dashboard session. A wallet snapshot and display preferences use current-user DPAPI. Currency choices never convert wallet balances.

The local SQLite ledger stores timestamps, model and provider identifiers, source, status, usage, pricing versions, currency estimates and hashed identifiers when available. Ledger metadata is unencrypted in the local user profile. It can reveal activity patterns. No raw conversation, code, API key or full project path is required in the ledger. Only a file explicitly selected for import is parsed. Its contents may temporarily include sensitive text in process memory. Never share raw session files. Local drafts enter the system clipboard only after confirmation. Clipboard history or sync may retain copies.

Only the DeepSeek cards support official wallet lookup. Imported records for other providers cannot query their balances. Clear usage in Display & alerts or select removal at uninstall. Deletion does not promise forensic erasure. The host and providers have separate retention policies.

The panel has no analytics, crash upload or background update polling. Codex and third-party APIs have their own policies. Codex can perform its own synchronization.

The panel reads local Codex settings and stores user preferences, encrypted API keys, provider metadata, an installation record and encrypted configuration snapshots in the current user's local application data. Full snapshots can include unrelated secrets already present in TOML. The CLI's startup check temporarily stages a configuration copy in a disposable directory. The panel never needs ChatGPT login files. DPAPI protects data at rest within the current Windows user's trust boundary.

A confirmed model-list check sends the provider key and a GET request to the selected service. Making a provider the default allows Codex to send future model requests, code and tool context to that provider. For optional DeepSeek assistance, the separate approval window displays the text before each POST. No automatic file collection or project upload is implemented. Decline if private information is present.

Export writes only custom provider names, model IDs, effort and HTTPS base URLs. These can identify private services. Inspect the file before sharing. Never put credentials into a URL, name or model ID. Deleting a preset clears the current endpoint key. Old endpoint keys and encrypted backups can be removed separately at uninstall. Windows shortcuts, program folders and non-secret preferences can remain. No cloud deletion is implied.
