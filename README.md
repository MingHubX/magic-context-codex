# Magic Context for Codex

**让 Codex 在新对话里也能找回项目约定。** 你可以把数据库选型、测试命令、命名规范等信息保存在本机。下次从同一目录打开 Codex，提问时就能自动带上相关记录。

适用于 **Codex 桌面端和 CLI**，支持 macOS 与 Linux。保留 Codex 原生记忆和上下文压缩，无需为适配器额外配置模型或 API 密钥。

[下载安装包](https://github.com/MingHubX/magic-context-codex/releases/tag/codex-v0.1.0) · [快速安装](#快速安装) · [使用教程](#使用教程) · [常见问题](#常见问题) · [适配器源码](packages/codex-plugin/)

## 主要功能

| 功能 | 适合用来做什么 | 如何启用 |
| --- | --- | --- |
| 跨会话记忆 | 保存“测试环境使用 SQLite”这样的长期约定，在新对话中查找、修改或删除 | 安装后直接使用 |
| 自动召回 | 提问时，按中英文关键词选取最多 5 条记录供 Codex 参考 | 审核并信任 `UserPromptSubmit` |
| 回答摘录 | 回看最近的排查结论、解决步骤和命令 | 信任 `Stop`，并在当前项目开启记录，默认关闭 |
| 分目录存储 | 让不同项目各自保留一套记忆 | 按会话工作目录自动区分 |

例如，你在两个项目中分别用 `pnpm test` 和 `pytest` 跑测试。如果从各自的项目目录打开 Codex，就可以分别保存测试命令。**如果两个项目都从同一个父目录打开，它们会共用该目录的记忆。**

## 快速安装

### 1. 检查环境

先安装 Codex，再在终端中检查以下命令。需要 **Node.js 24.12 或更高版本**、**Python 3.11 或更高版本**，以及随 Node.js 提供的 npm。

```sh
node --version
python3 --version
npm --version
```

### 2. 安装并注册到 Codex

安装包只在 GitHub Releases 发布。请复制完整的下载地址，npm 在这里用来安装 GitHub 上的压缩包。

```sh
npm install -g https://github.com/MingHubX/magic-context-codex/releases/download/codex-v0.1.0/magic-context-codex-0.1.0.tgz
magic-context-codex install
magic-context-codex status
```

第一条命令安装命令行程序。第二条命令备份已有的 Codex 配置，注册名为 `magic_context` 的本地 MCP 服务和两个 Hook。第三条命令检查配置，看到 `"managed": true` 和 `"enabled": true` 表示已注册并启用服务。

<details>
<summary>备选方式：先校验安装包，或从源码安装</summary>

**校验安装包。** 从 [v0.1.0 发布页](https://github.com/MingHubX/magic-context-codex/releases/tag/codex-v0.1.0) 下载 `magic-context-codex-0.1.0.tgz` 和 `SHA256SUMS`，放在同一目录。在该目录执行以下命令，确认校验结果为 `OK` 后再安装。

```sh
shasum -a 256 -c SHA256SUMS
npm install -g ./magic-context-codex-0.1.0.tgz
magic-context-codex install
```

**从源码安装。** 需要 Git。此方式直接运行 Python 安装器，无需全局安装 npm 包。

```sh
git clone --branch codex https://github.com/MingHubX/magic-context-codex.git
cd magic-context-codex
python3 packages/codex-plugin/setup.py install
python3 packages/codex-plugin/setup.py status
```

</details>

### 3. 开启自动召回

重启 Codex，在桌面端选择 **Settings → Hooks** 或输入框附近的 **Review hooks**。如果没有这个入口，可以在使用同一份配置的 Codex CLI 中输入 `/hooks`。

检查命令是否指向本机的 `magic-context/releases/…/packages/codex-plugin/main.mjs hook`，再按需信任以下两项。

- **UserPromptSubmit** 在你提交问题时查找相关记忆。只想自动召回手动保存的约定，启用这一项即可。
- **Stop** 在一轮回答结束后检查当前项目的记录开关。即使信任了它，也需要单独开启回答摘录。

安装器不会代你授予信任。命令变更后，Codex 可能要求重新审核。详见 [Codex Hooks 官方文档](https://learn.chatgpt.com/docs/hooks)。

## 使用教程

下面的引用文字可以直接发给 Codex。建议先选一个测试项目，完成一次“保存 → 新对话召回 → 查验 → 删除”。

### 第一步：确认当前项目

> 请调用 magic_context 的 ctx_status，显示当前工作目录、记忆数量和回答摘录开关。

首次使用时，返回值可能如下。

```json
{
  "project": "/home/demo/shop",
  "history": false,
  "memories": 0,
  "excerpts": 0
}
```

先核对 `project` 是否是你打开的目录。`memories` 和 `excerpts` 分别是手动记忆和回答摘录的数量。**`history: false` 仅表示回答摘录关闭，手动记忆和自动召回仍可使用。**

### 第二步：保存一条项目约定

> 请用 ctx_memory 保存这条项目约定“订单模块的集成测试使用 SQLite，测试数据集代号是蓝杉 73”。请告诉我返回的记录 ID。

记下返回的 ID，后面可以用它查看全文、修改或删除这条记录。

### 第三步：在新对话里验证自动召回

在**同一个工作目录**新建对话，不要粘贴上一轮的答案。直接问：

> 订单模块的集成测试使用什么数据库？测试数据集的代号是什么？请只根据本轮附带的项目记录回答，不调用工具，不读取文件。没有记录就说不知道。

预期能看到 **SQLite** 和 **蓝杉 73**。Codex 的原生记忆也可能影响回答。如果想核实适配器里到底存了什么，可以继续问：

> 请调用 ctx_search 搜索“订单模块”，再用 ctx_expand 展开匹配的记录，显示 ID 和原文。

如果手动搜索能找到记录，新对话却没有自动带上，先检查 `UserPromptSubmit` 是否已获得信任。

### 第四步：修改或删除记忆

下面假设返回的 ID 是 `7`，使用时请换成你自己的记录 ID。修改会完整替换原记录，记得写上需要保留的内容。

> 请用 ctx_memory 更新 ID 为 7 的记录，完整内容改为“订单模块的集成测试使用 PostgreSQL，测试数据集代号是蓝杉 73”。

测试结束后，可以删除这条记录。

> 请用 ctx_forget 删除 ID 为 7 的测试记录，然后用 ctx_search 搜索“蓝杉 73”，确认是否还存在其他相关记录。

### 可选：自动保存回答摘录

例如，排查一个反复出现的构建错误时，可以暂时开启记录，等问题解决后再关闭。请先信任 `Stop`，然后在目标项目中发送以下任一指令。

| 目的 | 发给 Codex 的消息 |
| --- | --- |
| 开始记录 | 请调用 `ctx_history`，将 `action` 设为 `enable`。 |
| 查看是否生效 | 请调用 `ctx_status`，检查 `history` 是否为 `true`，以及 `excerpts` 是否增加。 |
| 停止记录，保留已有摘录 | 请调用 `ctx_history`，将 `action` 设为 `disable`。 |
| 清空摘录并停止记录 | 请调用 `ctx_history`，将 `action` 设为 `purge`。保留手动保存的项目记忆。 |

开启后，适配器仅截取每轮最后一条助手回答，保留最近 200 条去重摘录。它不会补录旧对话。关闭记录后，已有摘录仍可被搜索和召回。

## 常见问题

**终端的 `status` 和对话中的 `ctx_status` 有什么区别？**

前者检查配置文件，后者通过 Codex 实际调用 MCP 服务。若终端显示已安装，但对话中找不到工具，请完全退出并重新打开 Codex，新建对话，确认安装器和客户端使用相同的 `CODEX_HOME`。

**为什么同一个仓库有时查不到之前的记忆？**

适配器按工作目录的真实绝对路径区分数据库。子目录、其他克隆、Git worktree 和改名后的目录会分别存储。先用 `ctx_status` 比较两次的 `project`。请打开具体项目目录，避免使用用户主目录或文件系统根目录。

**为什么有些旧记录没有自动出现？**

自动召回从最近 600 条记录中筛选，最多提供 5 条。项目规则和约束即使没有关键词匹配，也可能出现。可以用 `ctx_search` 按关键词查找更早的记录，或传入空查询列出记录，再用 `ctx_expand` 查看保存的内容。

**记录存在哪里？**

默认保存在 `~/.codex/magic-context/data/`。设置了 `CODEX_HOME` 时，数据位于该目录下的 `magic-context/data/`。同一系统用户可以读取这些明文 SQLite 文件。**召回的内容会进入模型上下文，请勿保存密码、令牌或其他敏感信息。** 删除本地记录不会清除已有对话或 Codex 原生记忆中的副本。

## 升级与卸载

升级时，从 [GitHub Releases](https://github.com/MingHubX/magic-context-codex/releases) 获取新版安装包，重新执行安装和注册命令，再重启 Codex 并检查 Hook 状态。

通过 npm 安装的用户，请先移除 Codex 中的注册信息，再卸载命令行程序。

```sh
magic-context-codex uninstall
npm uninstall -g magic-context-codex
```

从源码安装的用户，在仓库根目录运行 `python3 packages/codex-plugin/setup.py uninstall` 即可。卸载后请重启 Codex。**卸载会保留记忆数据库、运行文件快照和配置备份。**

## 项目来源

本项目基于 [CortexKit / Magic Context v0.49.162](https://github.com/cortexkit/magic-context/tree/v0.49.162) 开发，沿用 [MIT 许可证](LICENSE)。Codex 适配器复用了上游的记忆分类、去重、排序和衰减算法，使用独立数据库。当前版本采用本地关键词检索，未接入上游的向量检索、Historian 或 Dreamer。

[适配器说明与测试方法](packages/codex-plugin/README.md) · [MCP 工具与 Hook 实现](packages/codex-plugin/main.mjs) · [存储与召回实现](packages/codex-plugin/store.mjs)
