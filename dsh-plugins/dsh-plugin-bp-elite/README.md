# 顶级 BP 全套（dsh-plugin-bp-elite）

不只写一份 BP，交付「说服投资人的完整弹药库」——正文、PPT、模型、数据室、Q&A。

## 能力

- BP 全文（融资 / 贷款 / 内部三口径）
- 12 页路演 Pitch Deck（`scripts/gen_pitch_deck.js` 一键出片，16:9 投行深蓝版式）
- 财务模型指南（假设表+三表+单位经济+情景）
- 数据室清单（尽调专业度信号）
- 投资人 Q&A 弹药库 60+ 问

## 安装

```bash
dsh plugin add "github:lingyu9495-source/agent-skills#path=dsh-plugins/dsh-plugin-bp-elite"
```

手动：把 `skills/bp-elite-kit/` 复制到任意 Agent Skills 目录。

出 PPT（可选，需 Node.js ≥20）：

```bash
node skills/bp-elite-kit/scripts/gen_pitch_deck.js 项目配置.json out.pptx
```

## 触发

「商业计划书」「BP」「融资计划书」「路演 PPT」等。

## 免责

不构成融资建议、投资建议或法律意见；数据由用户提供，AI 不编造。
