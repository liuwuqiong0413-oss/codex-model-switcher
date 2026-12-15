# Security audit · 1.3.0-rc.1

The balance route is restricted to the built-in HTTPS origin and GET. Key rotation invalidates wallet snapshots. No usage import happens on startup. The import dialog restricts file selection to one local JSONL file, with a 16 MiB cap. The ledger uses bound SQL parameters, hashes identifiers and does not retain prompts or API keys. Model IDs and provider IDs can still be sensitive. The ledger is plaintext metadata under local application data. File selection is a trust decision. Repeated JSONL events are deduplicated only within documented identity boundaries. No official reconciliation is implied. Reject requests carrying private data, including requests for clipboard transfer.

## Public preview packaging

The supplied workspace had no Git metadata. The target repository advertised no branch or tag during preparation. The source allowlist is checked against the index before first push. The public build uses CPython 3.14.11, OpenSSL 3.5.10 and PyInstaller 6.22.3. The build excludes Visual C++ runtime DLLs and carries the component notices. Review the final digests and the exact staged file list before publication. Sample balances and token counts in screenshots come from synthetic fixtures.

## Prior review · 1.2.0-rc.1

Scope includes local installation, the Python application, .NET bridge, token and MCP entry points, backups, archives and CI. This is a source review and defensive test report, not independent penetration testing.

| Finding | Change and residual risk |
|---|---|
| The old build copied documentation directories wholesale and exposed an absolute development path | Removed the path. Source and docs use an allowlist. The guard checks indexed files and reachable objects when Git exists, release names, archives, content and hashes. Static rules miss obfuscation, images and some compiled data. Manually inspect screenshots and build on a clean runner |
| Provider credentials | Current-user DPAPI, separate key files bound to provider and endpoint, no token in CLI arguments. The helper checks a pipe, parent location under the system Programs folder, publisher suffix, stored definition and fingerprint. The host receives plaintext in memory. Same-user malware, substituted program files and hostile project or CLI endpoint overrides remain outside this boundary |
| Remote responses and consent | No redirects in the panel, strict HTTPS, bounded response size, fixed error messages, bounded MCP input, filtered model IDs, explicit approvals. Preview and deny unfamiliar context. Secrets embedded in arbitrary code cannot be reliably detected. Host networking is independent |
| Persistence | Encrypted history can include other TOML secrets. Ordinary rollback restores only model fields. The CLI needs temporary plaintext configuration during validation. Configuration comparisons cannot provide an OS-wide transaction with independent writers |
| Import and export | Only four metadata fields allowed. Imports are size and count limited and get fresh IDs. No auth commands, passwords, executable paths or token fields accepted. User-chosen endpoint paths and names can reveal private information |
| Dependencies | The [previous Pillow build](https://pypi.org/pypi/Pillow/12.1.1/json) had published advisories. The RC uses [13.0.0](https://pypi.org/pypi/Pillow/13.0.0/json), with no listed advisories at inspection. The same query found no listed advisories for pinned tomlkit and PyInstaller. No blanket safety claim for transitive dependencies or embedded native components |
| Release trust | GitHub Actions use pinned commits. Read-only CI builds split from opt-in draft creation. No automatic updater, telemetry, unattended installation or cloud key store. SHA-256 protects against corruption only when compared against a trusted digest. No Authenticode signature |

At the earlier review, there was no local Git metadata or prior history. Legacy archives and ignored local diagnostics are out of scope for publication. The release guard intentionally fails on recognized secrets rather than echoing values. Review and rotate any key previously posted to chat. Follow [the disclosure policy](../SECURITY.md).
