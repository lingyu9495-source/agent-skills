# 多智能体接入指南

目标：**用户手上的所有智能体——DSH、Claude Code、脚本机器人、手机助手——共用一份永久长期记忆。**

```
              ┌────────────── 记忆中枢 ──────────────┐
              │  热层  HANDOFF.md / MEMORY.md        │
              │  温层  facts/*.md（一条记忆一文件）   │
              │  冷层  archive/*.md（30 天自动归档）  │
              └────┬──────────┬──────────┬────────────┘
                   │          │          │
                 DSH      Claude     其他/手机
              --agent=dsh --agent=claude --agent=bot
```

## 一、最小接入（5 行约定）

任何智能体只要会跑 shell 或发 HTTP，就能接入。

### 方式 A：调 CLI（推荐，零解析成本）

```bash
export MEM_HUB_URL=http://127.0.0.1:1940   # 或你的云端中枢
export MEM_HUB_AGENT=claude-code           # 稳定名字，别老改

node scripts/hub.js recall                          # 开工
node scripts/hub.js remember "事件句" --subject X    # 定案
node scripts/hub.js search "整句"                   # 召回
node scripts/hub.js handoff "现状" --todo "待办"     # 收尾
```

### 方式 B：打 HTTP（自己写接入件）

| 方法 | 路径 | Body / 返回 |
|---|---|---|
| GET | `/health` | `{ok, users, ts}` |
| POST | `/api/v1/content/write` | `{content, subject?, tags?}` → `{status, result.written_bytes}` |
| POST | `/api/v1/search/search` | `{query, limit?, agent?}` → `{status, results[]}` |
| GET | `/api/v1/content/recall` | `{status, handoff, index}` |

请求头建议带 `X-Memory-Agent: claude-code`，中枢会按来源归档。

## 二、按智能体的接入配方

### 1) DSH（本插件自带）

`SKILL.md` 已写好触发词与三步用法；装上即可。

### 2) Claude Code

在项目 `CLAUDE.md` 或技能里加一段：

```markdown
## 长期记忆（记忆中枢）
- 开工先跑：node <path>/scripts/hub.js recall
- 定案/口径/金额/日期，当场：node <path>/scripts/hub.js remember "..." --agent claude-code
- 收尾：node <path>/scripts/hub.js handoff "..." --todo "..."
- 查旧事：node <path>/scripts/hub.js search "..."
- 查不到就说记忆里没有，不许编。
```

### 3) 其他 Agent / 脚本

- 能跑命令 → 照抄 CLI 那 4 条
- 只能发请求 → 照抄 HTTP 表
- 建议包一层启动 hook / 收尾 hook，不要靠自觉

### 4) 手机 / 浏览器侧

起中枢后套一层你自己的反代 + 鉴权（**别裸暴露公网**），手机浏览器打 `/api/v1/content/recall` 也能看快照。

## 三、配置项

| 变量 | 作用 | 默认 |
|---|---|---|
| `MEM_HUB_DIR` | 本地数据根目录 | `~/.dsh-memory-hub` |
| `MEM_HUB_AGENT` | 本智能体名字 | `default` |
| `MEM_HUB_URL` | 中枢地址（空=纯本地） | 空 |
| `MEM_HUB_KEY` | 中枢访问密钥 | 空 |
| `MEM_HUB_USER` | 中枢用户名（一人一库） | 同 agent |

也可写进 `~/.dsh-memory-hub/config.json`：

```json
{ "url": "https://your-hub", "key": "只放本机配置文件", "user": "yourname" }
```

**密钥铁律**：只放环境变量或本机配置文件，**绝不写进记忆、绝不进代码仓。**

## 四、数据目录结构

```
~/.dsh-memory-hub/
  config.json          # 可选：url/key/user
  users/
    dsh-main/
      HANDOFF.md       # 热层快照
      MEMORY.md        # 热层索引
      facts/           # 温层：一条记忆一 md
      archive/         # 冷层：30 天自动归档
      agents/          # 预留：智能体画像
    claude-code/
      ...
```

一人/一智能体一目录，**硬隔离**：别人的库搜不到、写不进。

## 五、为什么这样设计

| 决策 | 原因 |
|---|---|
| 中枢与智能体解耦 | 换模型、换工具，记忆不动 |
| CLI + HTTP 双通道 | CLI 5 行接入；HTTP 给不能跑命令的端 |
| 事件句（时间+谁+结论） | 可检索、可当证据、口径一致 |
| 热/温/冷三层 | 启动 O(1)，长期不膨胀 |
| 跨智能体验收 | 防「只有写它的那个会话记得」 |
| 默认绑 127.0.0.1 | 多智能体是本机场景；公网必须自己加固 |

## 六、验收清单

- [ ] `hub.js verify` 四步过
- [ ] **换一个智能体** `search` 验收词能命中（命门）
- [ ] `agents` 能列出至少 2 个来源
- [ ] 密钥/密码写入被拒
- [ ] 快照 `HANDOFF` 更新后，新开会话 `recall` 能读到
