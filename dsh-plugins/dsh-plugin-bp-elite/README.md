# 顶级 BP 全套 · dsh-plugin-bp-elite

[![License: MIT](https://img.shields.io/badge/License-MIT-C9A961.svg)](LICENSE)
[![Buyout](https://img.shields.io/badge/SkillPay-¥19.9%20buyout-C9A227.svg)](https://skillpay.alipay.com)

**一套弹药，不只是一份 BP。**

A full fundraising kit: business plan (fundraising / loan / internal), 12-slide pitch deck generator, financial model, data-room checklist, and 60+ investor Q&A.

## 痛点 · Why this exists

| 你遇到的 | 根因 |
|---|---|
| 讲了十分钟还没说清**怎么赚钱** | 叙事没有结论式结构 |
| 市场「万亿」却算不清自己的 SOM | 缺自下而上口径 |
| PPT / 正文 / 财务表数字三处打架 | 没有单一数字真源 |
| 尽调一开数据室就露怯 | 缺清单与缺口标注 |

## 六件套 · What you get

| # | 交付物 | 作用 |
|---|---|---|
| 1 | BP 全文（融资 / 贷款 / 内部三口径） | 深度论证 |
| 2 | **12 页路演 Pitch Deck** | 30 秒讲清、8 分钟路演（`scripts/gen_pitch_deck.js` 一键出片） |
| 3 | 执行摘要 1–2 页 | 邮件 / 微信转发出入口 |
| 4 | 财务模型（假设 + 三表 + 单位经济 + 情景） | 数字唯一真源 |
| 5 | 数据室清单（含缺口标注） | 尽调专业度信号 |
| 6 | 投资人 Q&A 弹药库 **60+ 问** | 答辩不慌 |

## 为什么靠谱 · Trust

- **Sequoia/YC 12 拍叙事弧** + **投行数字纪律**：每页一个结论标题，数字可溯源
- **单位经济优先**：单体账算不平，故事再大也是漏洞
- **三方一致性核对**：正文 = PPT = 财务模型
- 三情景 + 敏感性：**收入跌到多少会击穿**，你比投资人先知道

## 安装 · Install

```bash
dsh plugin add "github:lingyu9495-source/agent-skills#path=dsh-plugins/dsh-plugin-bp-elite"
```

出 PPT（可选，Node.js ≥ 20）：

```bash
node skills/bp-elite-kit/scripts/gen_pitch_deck.js 项目配置.json out.pptx
```

No DSH? Copy `skills/bp-elite-kit/` into any Agent Skills folder.

**触发词**：商业计划书 / BP / 融资计划书 / 路演 PPT / pitchdeck

## 口径 · Boundaries

- AI-assisted output — **not** fundraising, investment or legal advice
- Data comes from you; the kit **does not invent numbers**
- You buy the **method + pipeline**, not fabricated market data

Buyout listing: SkillPay store (search 顶级BP全套). © 词元开物 · MIT
