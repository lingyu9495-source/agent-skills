# 词元开物 · DSH 插件市场索引

> **dsh plugin add 即装** · 本仓是 DSH 发现页可添加的市场索引源  
> 安装地址（复制进 DSH）：  
> ```
> https://raw.githubusercontent.com/lingyu9495-source/agent-skills/main/dsh-plugins/market-index.json
> ```

## 🧠 记忆插件双发（2026-12-15）

| 插件 | 解决 | 形态 | 买断 |
|---|---|---|---|
| [**AI 记忆接续插件**](./dsh-plugins/dsh-plugin-memory-relay) | DSH 新会话失忆，30 秒接续上次任务 | **DSH Plugin** | [SkillPay ¥9.9](https://skillpay.alipay.com) |
| [**AI 记忆中枢插件**](./dsh-plugins/dsh-plugin-memory-hub) | 所有智能体共用一份永久长期记忆 | **DSH Plugin** | [SkillPay ¥9.9](https://skillpay.alipay.com) |

### 安装

```bash
dsh plugin add "github:lingyu9495-source/agent-skills#path=dsh-plugins/dsh-plugin-memory-relay"
dsh plugin add "github:lingyu9495-source/agent-skills#path=dsh-plugins/dsh-plugin-memory-hub"
```

### 30 秒验收

```bash
node scripts/hub.js verify
# 1 写入 ✓  2 同会话 ✓  3 跨会话/跨智能体（命门）  4 隔离 ✓
```

## 📚 其他插件

- [dsh-plugin-bazi-paipan](./dsh-plugins/dsh-plugin-bazi-paipan) · 八字排盘（免费引流）
- [dsh-plugin-deai-universal](./dsh-plugins/dsh-plugin-deai-universal) · 去 AI 味

## 🔗 链路

- 市场索引：`dsh-plugins/market-index.json`
- 发布规范：SPDX MIT · 零敏感信息（无密钥/无 IP/无账号）
- 品牌：**词元开物**

MIT License
