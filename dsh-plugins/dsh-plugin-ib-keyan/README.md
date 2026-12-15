# 投行级可研引擎 · dsh-plugin-ib-keyan

[![License: MIT](https://img.shields.io/badge/License-MIT-C9A961.svg)](LICENSE)
[![Buyout](https://img.shields.io/badge/SkillPay-¥19.9%20buyout-C9A227.svg)](https://skillpay.alipay.com)

**一份文件，政府过审 + 投委会过会。**

Feasibility-study engine with two volumes in one report:
**Vol. A** drafts to China NDRC 2023 outline (government 11 chapters / enterprise 10 chapters) with six-table reconciliation.
**Vol. B** is an investment-committee memo (DCF + comps + precedents, three scenarios, sensitivity breakpoints, exit paths, Go/Hold/Kill).

## 痛点 · Why this exists

| 你遇到的 | 根因 |
|---|---|
| 报批要 11 章/10 章，投委会又要「值不值得投」 | **两套读者，两套逻辑，一份文件** |
| 六表和正文数字对不上，评审一眼看穿 | 缺勾稽自检 |
| 写成工程咨询八股 / 或写成融资故事 | 没有双卷结构 |
| 「IRR 要高」写不出决策门槛 | 判据没出处 |

## 交付 · What you get

1. **可研报告 Word 成稿** — 先判政府/企业型，再按 304 号文写
2. **投资测算 Excel** — 六表全公式 + DCF + 三情景，改参数自动重算
3. **IC 投资决策一页纸** — 论点 / 估值区间 / 临界点 / 退出 / 四选一建议
4. **编制说明 + 资料清单** — 缺什么一次问齐

## 为什么靠谱 · Trust

- 对齐 **发改投资规〔2023〕304号**，不是野路子模板
- 判据门槛有出处：社会折现率 **8%**（底线 6%）、利息备付 ≥2、偿债备付 ≥1.3；PE **IRR≥20%** / **MOIC≥2–2.5x**；VC 天使 8–10x
- 估值三法交叉：DCF × 可比公司 × 可比交易
- 六表勾稽 + 报告 QA + 排版自检脚本实测通过

## 安装 · Install

```bash
dsh plugin add "github:lingyu9495-source/agent-skills#path=dsh-plugins/dsh-plugin-ib-keyan"
```

No DSH? Copy `skills/ib-keyan-engine/` into any Agent Skills folder (Doubao `.skills/`, Claude Code `~/.claude/skills/`, WorkBuddy, …).

**触发词**：写可研 / 可行性研究 / 立项报告 / 投委会材料 / 融资可研

## 口径 · Boundaries

- AI-assisted output — **not** investment or legal advice
- Data comes from you; the engine **does not invent numbers**
- Verdict gates are industry-standard thresholds, cited in `templates/decision-gates.md`

Buyout listing: SkillPay store (search 投行级可研引擎). © 词元开物 · MIT
