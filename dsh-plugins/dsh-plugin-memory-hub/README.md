# dsh-plugin-memory-hub · AI 记忆中枢插件

> **DSH 插件（Plugin），不是 skill**——装上就成为智能体的能力组件（可执行中枢 CLI + 技能挂载），不是一纸提示词。

**所有智能体共用一份永久长期记忆。** 写一次，全员记起——换会话、换工具、换模型都不丢。

## 🚀 30 秒跑通

```bash
dsh plugin add "github:lingyu9495-source/agent-skills#path=dsh-plugins/dsh-plugin-memory-hub"
```

装上后对任意智能体说「记住：报价口径是先给区间」，然后**换个智能体**问「报价口径是什么」——它答得出来。

## 一句话解决什么

| 痛 | 治法 |
|---|---|
| 每个智能体都失忆 | 一份中枢，全员读写同一库 |
| 口径在不同工具里打架 | 定案必写事件句，全端一致 |
| 记忆只在一台机器 | 自托管 / 云端中枢，跨设备 |
| 「假装记得」 | 验收四步硬证据：**跨智能体**可召回 |

## 用法

| 时机 | 命令 | 干什么 |
|---|---|---|
| 新会话 / 新智能体 | `node scripts/hub.js recall` | 读交接快照，30 秒接续 |
| 定案时 | `node scripts/hub.js remember "事件句" --agent 名字` | 写一条，全员共享 |
| 查旧事 | `node scripts/hub.js search "整句"` | 中文整句召回 |
| 收尾 | `node scripts/hub.js handoff "现状" --todo "待办"` | 更新快照 |
| 多智能体 | `node scripts/hub.js serve --port 1940` | 起本机中枢 |
| 验收 | `node scripts/hub.js verify` | 四步验收 |

## 多智能体接入（核心）

```
        ┌──────────── 记忆中枢 ────────────┐
        │  热层 HANDOFF / MEMORY.md         │
        │  温层 facts/*.md                  │
        │  冷层 archive/*.md                │
        └───┬─────────┬─────────┬───────────┘
            │         │         │
          DSH      Claude    脚本/其他
```

- **本机共享**：`hub.js serve` 起 127.0.0.1:1940，各智能体设 `MEM_HUB_URL` 指过去
- **跨设备**：配 `MEM_HUB_URL` + `MEM_HUB_KEY`（自托管或云端）
- **HTTP 协议**：`/api/v1/content/write` · `/api/v1/search/search` · `/api/v1/content/recall`（细节见 `docs/MULTI-AGENT.md`）

## 三层结构

| 层 | 文件 | 干什么 | 什么时候读 |
|---|---|---|---|
| **热层** | `HANDOFF.md` `MEMORY.md` | 快照+索引 | 每次启动 |
| **温层** | `facts/*.md` | 一条记忆一文件 | 按需召回 |
| **冷层** | `archive/*.md` | 30 天自动归档 | 翻旧账 |

**口诀**：索引=目录，快照=此刻，事实=档案。**「不忘」靠档案，「不背」靠交接。**

## 为什么信得过

- **真记住了**：验收四步硬证据——**跨智能体**能读到原文
- **明文可审查**：一条记忆一个 `.md`，能 git、能手改
- **安全底线**：写入拦密钥/密码/私钥；serve 默认只绑本机；一人一库
- **零依赖**：Node ≥ 20，不装包、不调模型

## 安装

```bash
dsh plugin add "github:lingyu9495-source/agent-skills#path=dsh-plugins/dsh-plugin-memory-hub"
# 或手动：下载本包 → node scripts/hub.js recall
```

验收（装好必做）：`node scripts/hub.js verify`——**跨智能体那步要换一个智能体验**。

## 环境

- Node.js ≥ 20，零依赖
- 记忆目录：`~/.dsh-memory-hub/`（`MEM_HUB_DIR` 可改）
- 可选中枢：`MEM_HUB_URL` / `MEM_HUB_KEY` / `MEM_HUB_USER` / `MEM_HUB_AGENT`

## 产品线

- **单机会话接续**（一条线别断）→ 搜「AI 记忆接续插件」
- **多智能体永久记忆**（本品）→ 搜「AI 记忆中枢」
- **团队多机共享** → 搜「AI Agent 共享记忆库」

MIT License · 词元开物·出品
