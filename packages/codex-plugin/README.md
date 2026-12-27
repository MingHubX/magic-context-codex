# Magic Context 的 Codex 桌面端适配器

这个分支提供本地 MCP 服务和两个命令 Hook，适用于使用同一份用户配置的 Codex 桌面端与 CLI。保留原生压缩和原生记忆。无需 API Key、Bun、Cargo 或后台守护进程。

## 快速安装

适用于 macOS 和 Linux，需要 Node.js 24.12+、Python 3.11+ 和 Codex。可通过 `MAGIC_CONTEXT_PYTHON` 指定 Python 路径。建议先检查[适配器源码](https://github.com/MingHubX/magic-context-codex/tree/codex/packages/codex-plugin)。

从 [GitHub Release](https://github.com/MingHubX/magic-context-codex/releases/tag/codex-v0.1.0) 下载 `magic-context-codex-0.1.0.tgz` 和 `SHA256SUMS`，在下载目录执行以下命令。

```sh
shasum -a 256 -c SHA256SUMS
npm install -g ./magic-context-codex-0.1.0.tgz
magic-context-codex install
```

安装 npm 包本身不会修改 Codex 配置。只有显式执行 `install` 才会注册工具和 Hook。卸载适配器可运行 `magic-context-codex uninstall`，全局安装的用户还可用 `npm uninstall -g magic-context-codex` 移除命令行程序。

## 已安装后如何使用

1. 在桌面端的项目中打开新对话。若工具列表尚未更新，退出并重新打开桌面应用。
2. 发送「调用 magic_context 的 ctx_status，告诉我当前工作目录和已保存的记忆数」。首次使用时数量应为 0。检查目录是否对应当前项目。
3. 打开输入框附近的 **Review hooks** 或 **Settings → Hooks**。确认来源为用户 config.toml，命令指向 `magic-context/releases/…/packages/codex-plugin/main.mjs hook`。审核后信任 `UserPromptSubmit` 可开启自动召回。仅在需要保存回答摘录时才需要信任 `Stop`。如果桌面版没有入口，在终端启动同一用户的 Codex CLI 并输入 `/hooks`。参见 [Codex Hooks](https://learn.chatgpt.com/docs/hooks)。
4. 在一个测试目录发送「请用 ctx_memory 记住项目规则：演示数据的代号为蓝杉 73。告诉我返回的 ID」。在同目录的新对话里问「演示数据的代号是什么？请说明信息来自哪里」。用 `ctx_search` 查验，最后让 Codex 用 `ctx_forget` 删除对应 ID。原生记忆也可能参与回答，检查工具返回值才能确认数据来源。

### 六个工具

| 工具 | 用法 |
| --- | --- |
| `ctx_status` | 查看实际目录、记忆数、回答摘录数和本项目记录开关。开关不代表 Hook 已获信任。 |
| `ctx_memory` | 保存明确要求记住的项目事实。传入 `id` 完整替换该条内容、分类和重要性。默认 PROJECT_RULES、75 分。|
| `ctx_search` | 中文双字组合、英文单词与子串匹配。空查询可列出记录，使用 limit、offset 翻页。 |
| `ctx_expand` | 按 ID 读取保存的全文或回答摘录。 |
| `ctx_forget` | 按 ID 删除当前目录中的一条记录。 |
| `ctx_history` | `enable` 开始记录之后的回答摘录，`disable` 停止写入并保留已存摘录，`purge` 停止写入并清空摘录。手动记忆保留。 |

### 数据与范围

- 按会话工作目录的真实绝对路径区分数据库。软链接会归到同一个目录。子目录、其他克隆、Git worktree 和改名后的目录分别处理。多个子项目若都从同一父目录打开，会共享该父目录的记忆。请在 Codex 中分别打开需要隔离的项目。主目录和文件系统根目录禁用。
- 数据默认位于 `~/.codex/magic-context/data/`，自定义 CODEX_HOME 时随之调整。SQLite 文件在本机以明文保存。分目录属于逻辑隔离，同一系统用户可以访问这些文件。
- 默认只在显式调用保存工具时记录。自动召回会读取当前提示进行本地匹配，不保存提示词。每次从最新 600 条中选最多 5 条，项目规则和约束可能在无关键词命中时出现。返回片段会进入 Codex 模型上下文。自动召回只应作为参考。
- 开启回答摘录后，Stop 仅处理最后的助手回答，保留最近 200 条去重摘录，每条最多 4000 个 UTF-16 代码单元。超过 10 万个代码单元的回答跳过。没有读取会话文件、旧聊天或工具输出。回答中仍可能包含引用的隐私信息，常见密钥过滤无法识别所有敏感内容。敏感项目请保持关闭。删除本地记录不清除已进入 Codex 对话或原生记忆的内容。
- 在 [store.mjs](https://github.com/MingHubX/magic-context-codex/blob/codex/packages/codex-plugin/store.mjs) 中直接复用上游的 V2 分类、哈希去重、优先级比较和两遍预算衰减算法。衰减作用于可选回答摘录，P1–P4 用不同长度的原文截取，P5 只允许手动搜索。独立数据库不与 OpenCode/Pi 同步。未启用向量模型、Historian、Dreamer 或原生消息重写。

## 从源码安装、升级和卸载

在仓库根目录运行。适用于 macOS/Linux，建议 Node.js 24.12+ 和 Python 3.11+。桌面端使用安装时解析到的 Node 绝对路径。

```sh
python3 packages/codex-plugin/setup.py install
python3 packages/codex-plugin/setup.py status
```

安装器会在 CODEX_HOME 下创建 `magic-context/releases/` 固定快照，将配置备份到 `magic-context/backups/`，再原子更新 config.toml 中带标记的区段。修改源码或更换 Node 路径后重新安装，再审核变更的命令。安装器不会写入 Hook 信任状态。不要在 MCP 配置中固定 cwd，否则不同项目可能共用同一工作目录。

卸载前可在各项目中按需清理记录。运行以下命令后重启客户端。卸载保留数据库、配置备份及快照。若标记内混入其他配置，安装器可能拒绝更改，需先检查标记区段。避免直接恢复旧配置覆盖后续修改。

```sh
python3 packages/codex-plugin/setup.py uninstall
```

## 本地验证

```sh
node --no-warnings --test packages/codex-plugin/store.test.mjs
python3 packages/codex-plugin/smoke.py
```

第二条需要 PATH 中有 codex。脚本创建临时 CODEX_HOME 和三个临时线程，调用真实 app-server 的六个工具并核对项目隔离、安装幂等和卸载。测试直接向 Hook 程序传入模拟事件，不信任 Hook，不发起模型对话。真实桌面会话的自动触发需在本人审核后确认。
