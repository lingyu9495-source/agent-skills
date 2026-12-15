# 安装

## DSH 一键安装

```bash
dsh plugin add "github:lingyu9495-source/agent-skills#path=dsh-plugins/dsh-plugin-bp-elite"
```

## 手动安装（无 DSH 时也能用）

1. 下载本包到任意目录
2. 把 `skills/` 下的技能文件夹复制到你的 Agent Skills 目录：
   - Claude Code：`~/.claude/skills/`
   - 豆包：`~/.doubao/agent_mode/workspace/.skills/`
   - WorkBuddy：`~/.workbuddy/skills/`
   - 其他支持 Agent Skills 的工具同理
3. 对话触发即可

## 环境要求

- Agent Skills 宿主（DSH / Claude Code / 豆包 / WorkBuddy 等任一）
- Python 3.9+（仅可研包的 Word/Excel/QA 脚本需要；纯对话出大纲可不装）
- Node.js ≥ 20（仅 BP 包出 PPT 需要；不装也可让 AI 按模板排版）
