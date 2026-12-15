# 首次公开发布操作指南

目标为 [GitHub 公开仓库](https://github.com/liuwuqiong0413-oss/codex-model-switcher)。用量面板候选版本为 1.3.0-rc.1。通过验收后才考虑 1.3.0。后续修复、兼容新增和破坏性变化按 [SemVer](https://semver.org/) 递增。

1. 在干净的 Windows x64 用户环境解压 **source.zip**。不要从个人工作目录全量上传。阅读 LICENSE、THIRD_PARTY_NOTICES.md、SECURITY.md 和发布前检查单。核对第三方运行库分发资格与签名安排。
2. 已有仓库时先获取并检查现有分支、标签和历史。请使用 GitHub 提供的隐私邮箱，勿在公共提交中暴露私人邮箱。启用 GitHub 私密漏洞报告、分支保护和可用的密钥扫描。不要把 .lab、dist、历史 ZIP、个人配置或用户截图加入仓库。
3. 按 CONTRIBUTING.md 执行检查。运行 python tools/package.py 预检白名单，核对 git diff --cached 和 git status，再运行 python tools/guard.py。提交后用完整历史重新扫描。若仓库有旧提交，必须检查全部可达历史并处理任何泄露，必要时先撤销密钥。
4. 同步 VERSION、插件清单、MCP 版本、更新日志和 RELEASE_NOTES.md。运行 python build.py 和 python tools/guard.py --verify。打开两个归档再做人工检查。真机与在线步骤见 MANUAL_TESTS.md，真实 API 和重启要有单独授权。
5. **远程推送和发布须经所有者授权**。在授权的仓库中先让 Windows CI 成功，确认候选提交，再创建带注释或签名的 v1.3.0-rc.1 标签。经授权只推送目标分支与指定标签。
6. 标签推送只构建文件。只有在已授权的版本标签上手动启动 Windows release checks、勾选 draft 才会创建 GitHub 草稿。可在获准后从该标签调用 GitHub CLI 的 workflow run，指定 --ref v1.3.0-rc.1 和 -f draft=true。工作流校验摘要后仅创建未公开草稿。含连字符版本标记为预发布。不要把草稿当成发布授权。
7. 检查草稿、源码、二进制和 SHA256SUMS.txt 均来自同次构建。签名或重新打包后要重新生成摘要并重新验收，不要混用本地和 Actions 构建。GitHub 自动附带的源码归档和本项目白名单压缩包不同。获得最终确认后再按 [GitHub Releases 文档](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository) 发布，单独确认仓库可见性。若发现错误，暂停发布，保留旧版本，使用新标签更正。

本项目无后台更新。已知校验值时可运行 Get-FileHash -Algorithm SHA256 -LiteralPath 文件名。摘要文件和压缩包来自同一不可信来源时无法证明发布者身份。
