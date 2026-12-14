# dsh-plugin-memory-relay · AI 记忆接续插件

> **DSH 插件（Plugin），不是 skill**——装上就成为智能体的能力组件（可执行记忆 CLI + 技能挂载），不是一纸提示词。

**新会话自动记起上次干到哪。** 解决 DSH 跨会话失忆：本地明文记忆库 + 交接快照 + 中文整句召回。

## 🚀 30 秒跑通

```bash
dsh plugin add "github:lingyu9495-source/agent-skills#path=dsh-plugins/dsh-plugin-memory-relay"
```

装上后对 DSH 说「接着上次干」——它会读交接快照，30 秒接续上次任务。

## 三步用法

| 时机 | 命令 | 干什么 |
|---|---|---|
| 会话启动 | `node scripts/mem.js recall` | 读快照+索引，接续上次 |
| 定案时 | `node scripts/mem.js remember "事件句" --subject 主题` | 写一条记忆 |
| 会话收尾 | `node scripts/mem.js handoff "现状" "待办"` | 更新交接快照 |

查旧事：`node scripts/mem.js search "上次那个事"`（中文整句可召回）。

## 为什么这么设计

- **一条记忆一个 .md**：明文、可 git、可手改——人和 AI 都能读懂
- **三层分工**：索引=目录，快照=此刻，事实=档案；「不忘」靠档案，「不背」靠交接
- **零出网零计费**：不调模型、不起服务、不发请求
- **写入拦密钥**：apikey/密码/私钥形态自动拒绝写入

## 验收

```bash
node scripts/mem.js verify
```

四步：写入 → 同会话召回 → **跨会话召回** → 隔离。硬证据是新会话能 grep 到快照原文。

## 进阶

单机免费。要**云端同步 / 多设备接续 / 团队多机共享**→ 搜「AI 记忆云端同步」（记忆底座产品线，买断制）。

## 环境

- Node.js ≥ 20，零依赖
- 记忆目录：`~/.dsh-memory/`（可用 `DSH_MEMORY_DIR` 或 `--dir` 改）

MIT License · 词元开物·出品
