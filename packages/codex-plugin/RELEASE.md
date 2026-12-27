# Magic Context for Codex 0.1.0

首个适配 Codex 桌面端和 CLI 的社区版本。基于 [Magic Context v0.49.162](https://github.com/cortexkit/magic-context/tree/v0.49.162)，沿用 MIT 许可证。

- 六个 MCP 工具可查看状态、保存、检索、展开和删除项目记忆，并按目录管理回答摘录。
- `UserPromptSubmit` 在提问时召回项目记录。可选的 `Stop` 记录最近 200 条去重回答摘录，默认关闭。
- 按真实工作目录隔离数据，保留 Codex 原生记忆与压缩。适配器使用本地关键词检索，不需要额外的模型密钥。

## 安装

适用于 macOS 和 Linux，需要 Node.js 24.12+、Python 3.11+ 和 Codex。请下载下方的 **magic-context-codex-0.1.0.tgz** 和 **SHA256SUMS**，在同一目录运行以下命令。

```sh
shasum -a 256 -c SHA256SUMS
npm install -g ./magic-context-codex-0.1.0.tgz
magic-context-codex install
magic-context-codex status
```

重启 Codex，在 Settings → Hooks 或 CLI 的 `/hooks` 中审核所需的 Hook。新建对话后请 Codex 调用 `ctx_status` 验证工作目录。

记录以明文 SQLite 保存，召回的内容会进入模型上下文。卸载时先运行 `magic-context-codex uninstall`，再执行 `npm uninstall -g magic-context-codex`。保留本地数据和配置备份。

[查看使用说明和功能边界](https://github.com/MingHubX/magic-context-codex/blob/codex-v0.1.0/packages/codex-plugin/README.md)
