# 安装

## DSH 一键安装

```bash
dsh plugin add "github:lingyu9495-source/agent-skills#path=dsh-plugins/dsh-plugin-memory-relay"
```

## 手动安装（无 DSH 时也能用）

1. 下载本包到任意目录
2. `node scripts/mem.js recall` 开始使用

## 验收（装好必做）

```bash
node scripts/mem.js verify
```

跨会话召回那步要**新开会话**验证，才算真装好。

## 环境要求

- Node.js ≥ 20（零依赖，无需 npm install）
- Windows / macOS / Linux
