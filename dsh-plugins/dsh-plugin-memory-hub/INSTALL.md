# 安装

## DSH 一键安装

```bash
dsh plugin add "github:lingyu9495-source/agent-skills#path=dsh-plugins/dsh-plugin-memory-hub"
```

## 手动安装（无 DSH 也能用）

1. 下载本包到任意目录
2. `node scripts/hub.js recall` 开始使用

## 起本机中枢（多智能体共享）

```bash
node scripts/hub.js serve --port 1940
```

其他智能体：

```bash
export MEM_HUB_URL=http://127.0.0.1:1940
export MEM_HUB_AGENT=dsh-main    # 每个智能体一个稳定名字
node scripts/hub.js recall
```

## 云端 / 自托管中枢

```bash
export MEM_HUB_URL=https://你的中枢
export MEM_HUB_KEY=你的密钥
export MEM_HUB_USER=你的用户名
node scripts/hub.js sync
```

## 验收（装好必做）

```bash
node scripts/hub.js verify
```

第 3 步 **跨会话 / 跨智能体召回** 要换一个智能体验证，才算真装好。

## 环境要求

- Node.js ≥ 20（零依赖，无需 npm install）
- Windows / macOS / Linux
