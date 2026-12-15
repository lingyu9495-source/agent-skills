#!/usr/bin/env node
/**
 * 顶级 BP 路演 Pitch Deck 生成器（12 页 16:9）
 * 用法: NODE_PATH=... node gen_pitch_deck.js <config.json> <out.pptx>
 * 依赖: pptxgenjs（npm i pptxgenjs 或 NODE_PATH 指向全局）
 * 配置示例见 config.example.json；缺省字段用占位【待补】
 */
const path = require('path');

function loadPptxgen() {
  try { return require('pptxgenjs'); } catch (_) {
    try {
      return require(require('path').join(process.cwd(), 'node_modules', 'pptxgenjs'));
    } catch (e) {
      console.error('缺 pptxgenjs，请先 npm i pptxgenjs，或用 NODE_PATH 指向已装好的 node_modules');
      process.exit(1);
    }
  }
}

const PptxGenJS = loadPptxgen();

// 设计令牌：投行深蓝 + 中性灰
const C = {
  navy: '0F2B46',
  navy2: '1A3A5C',
  accent: 'C9A227',
  text: '1F2937',
  muted: '6B7280',
  line: 'D1D5DB',
  bg: 'F7F8FA',
  white: 'FFFFFF',
  green: '0F7B4B',
  red: 'B42318',
};

const FONT = 'Microsoft YaHei';

function safe(v, fallback = '【待补】') {
  if (v === null || v === undefined || v === '') return fallback;
  return String(v);
}

function footer(slide, pageNum, total, brand) {
  slide.addText(`${brand}  |  ${pageNum} / ${total}`, {
    x: 0.5, y: 7.05, w: 9, h: 0.3, fontSize: 9, color: C.muted, fontFace: FONT,
  });
}

function contentSlide(pptx, { title, subtitle, bullets, table, chart, brand, pageNum, total }) {
  const slide = pptx.addSlide();
  slide.background = { color: C.bg };
  slide.addShape(pptx.ShapeType.rect, { x: 0, y: 0, w: 10, h: 0.12, fill: { color: C.navy } });
  slide.addText(safe(title), {
    x: 0.5, y: 0.35, w: 9, h: 0.55, fontSize: 26, bold: true, color: C.navy, fontFace: FONT,
  });
  if (subtitle) {
    slide.addText(safe(subtitle), {
      x: 0.5, y: 0.95, w: 9, h: 0.35, fontSize: 14, color: C.muted, fontFace: FONT,
    });
  }
  let y = 1.5;
  if (bullets && bullets.length) {
    slide.addText(bullets.map(b => ({
      text: typeof b === 'string' ? b : b.text,
      options: {
        bullet: { code: '2022' },
        color: C.text,
        fontSize: 15,
        breakLine: true,
        ...(typeof b === 'object' ? b.options : {}),
      },
    })), {
      x: 0.55, y, w: 9, h: 3.2, fontFace: FONT, valign: 'top', lineSpacing: 22,
    });
    y += 2.8;
  }
  if (table && table.rows && table.rows.length) {
    const header = table.headers || Object.keys(table.rows[0] || {});
    const rows = [header.map(h => ({
      text: String(h),
      options: { bold: true, color: C.white, fill: C.navy2, fontSize: 12 },
    }))];
    table.rows.forEach(r => {
      const cells = Array.isArray(r) ? r : header.map(h => r[h]);
      rows.push(cells.map((c, i) => ({
        text: safe(c, ''),
        options: {
          fill: i === 0 ? 'EEF2F7' : C.white,
          color: C.text,
          fontSize: 12,
          bold: i === 0,
        },
      })));
    });
    slide.addTable(rows, {
      x: 0.55, y: Math.min(y, 4.2), w: 8.9,
      border: { pt: 0.5, color: C.line },
      colW: table.colW || Array(header.length).fill(8.9 / header.length),
      fontFace: FONT, valign: 'middle', rowH: 0.38,
    });
  }
  footer(slide, pageNum, total, brand);
  return slide;
}

function buildDeck(cfg) {
  const pptx = new PptxGenJS();
  pptx.defineLayout({ name: 'WIDE', width: 10, height: 7.5 });
  pptx.layout = 'WIDE';
  const brand = safe(cfg.brand, cfg.projectName || 'BP');
  const total = 12;
  const p = cfg.pages || {};

  // 1 封面
  {
    const s = pptx.addSlide();
    s.background = { color: C.navy };
    s.addShape(pptx.ShapeType.rect, { x: 0.5, y: 2.2, w: 1.2, h: 0.08, fill: { color: C.accent } });
    s.addText(safe(p.cover?.tagline, '一句话定位：【为谁提供什么，解决什么】'), {
      x: 0.5, y: 2.5, w: 9, h: 1, fontSize: 28, bold: true, color: C.white, fontFace: FONT,
    });
    s.addText(safe(cfg.projectName, '【项目名】'), {
      x: 0.5, y: 3.7, w: 9, h: 0.6, fontSize: 20, color: 'D6DEE8', fontFace: FONT,
    });
    s.addText(`${safe(cfg.round, '融资口径：【】')}    ${safe(cfg.date, '2026-XX-XX')}    ${safe(cfg.contact, '联系人：【】')}`, {
      x: 0.5, y: 6.6, w: 9, h: 0.4, fontSize: 12, color: '9FB0C0', fontFace: FONT,
    });
    s.addText('商业计划书 · 路演版', {
      x: 7.2, y: 0.4, w: 2.3, h: 0.35, fontSize: 11, color: C.accent, fontFace: FONT, align: 'right',
    });
  }

  const slides = [
    {
      key: 'problem', pageNum: 2,
      title: p.problem?.title || '【客群】在【场景】下必须忍受【代价】',
      subtitle: p.problem?.subtitle || '痛点必须具体到场景与金额/时长',
      bullets: p.problem?.bullets || [
        '痛点 1：【场景+代价】',
        '痛点 2：【场景+代价】',
        '痛点 3：【场景+代价】',
      ],
    },
    {
      key: 'solution', pageNum: 3,
      title: p.solution?.title || '把【代价】从【A】降到【B】',
      subtitle: p.solution?.subtitle || '方案对比，给前后数字',
      bullets: p.solution?.bullets || [
        '方案：【一句话机制】',
        '对比：传统【A】→ 我们【B】',
        '交付形态：【SaaS/实体/服务】',
      ],
    },
    {
      key: 'market', pageNum: 4,
      title: p.market?.title || '【细分】市场 SOM【】亿，年增【】%',
      subtitle: p.market?.subtitle || 'TAM/SAM/SOM 自下而上，标来源',
      table: p.market?.table || {
        headers: ['层级', '规模', '测算口径', '来源'],
        rows: [
          ['TAM', '【】亿', '客单价×潜在客户数', '【】'],
          ['SAM', '【】亿', '地域/渠道/资质约束后', '【】'],
          ['SOM', '【】亿', '竞争格局下可获取', '【】'],
        ],
      },
    },
    {
      key: 'product', pageNum: 5,
      title: p.product?.title || '核心能力：【壁垒雏形】',
      subtitle: p.product?.subtitle || '产品截图/架构，功能不超过 4 点',
      bullets: p.product?.bullets || [
        '能力 1：【】',
        '能力 2：【】',
        '壁垒路径：【专利/数据/网络/成本】',
      ],
    },
    {
      key: 'model', pageNum: 6,
      title: p.model?.title || '【收入模式】，单体毛利【】%',
      subtitle: p.model?.subtitle || '定价与单位经济',
      table: p.model?.table || {
        headers: ['收入流', '定价', '单位毛利', '说明'],
        rows: [
          ['【订阅/交易/项目】', '【】', '【】%', '【】'],
          ['【】', '【】', '【】%', '【】'],
        ],
      },
    },
    {
      key: 'traction', pageNum: 7,
      title: p.traction?.title || '【指标】已达【】，月增【】%',
      subtitle: p.traction?.subtitle || '真实数据；无则写验证计划',
      bullets: p.traction?.bullets || [
        '用户/客户：【】（截至【日期】）',
        '收入/订单：【】',
        '验证计划：【何时有数】',
      ],
    },
    {
      key: 'competition', pageNum: 8,
      title: p.competition?.title || '在【维度】上优于【竞品】',
      subtitle: p.competition?.subtitle || '2×2 矩阵；不贬低、不写无竞品',
      bullets: p.competition?.bullets || [
        '横轴：【价格/速度】　纵轴：【效果/定制】',
        '我方落点：【】；竞品 A：【】；竞品 B：【】',
        '差异化：【结构性优势一句话】',
      ],
    },
    {
      key: 'growth', pageNum: 9,
      title: p.growth?.title || '主渠道【】，CAC【】，回本【】月',
      subtitle: p.growth?.subtitle || '渠道效率与增长路径',
      table: p.growth?.table || {
        headers: ['渠道', 'CAC', '转化', '回本'],
        rows: [
          ['【】', '【】', '【】', '【】月'],
          ['【】', '【】', '【】', '【】月'],
        ],
      },
    },
    {
      key: 'team', pageNum: 10,
      title: p.team?.title || '团队做过【相关战绩】',
      subtitle: p.team?.subtitle || '只写真实履历',
      bullets: p.team?.bullets || [
        '【姓名】CEO：【相关经历+战绩】',
        '【姓名】CTO：【相关经历+战绩】',
        '【姓名】销售/运营：【】',
      ],
    },
    {
      key: 'financials', pageNum: 11,
      title: p.financials?.title || '预测【】年收入【】，毛利【】%',
      subtitle: p.financials?.subtitle || '三年预测；与 BP/模型一致',
      table: p.financials?.table || {
        headers: ['指标', 'Y1', 'Y2', 'Y3'],
        rows: [
          ['营收（万）', '【】', '【】', '【】'],
          ['毛利率', '【】%', '【】%', '【】%'],
          ['净利润（万）', '【】', '【】', '【】'],
        ],
      },
    },
    {
      key: 'ask', pageNum: 12,
      title: p.ask?.title || '融【】万，达成【里程碑】',
      subtitle: p.ask?.subtitle || '金额 / 用途 100% / 里程碑',
      table: p.ask?.table || {
        headers: ['用途', '金额（万）', '占比', '里程碑'],
        rows: [
          ['产品研发', '【】', '【】%', '【】'],
          ['市场拓展', '【】', '【】%', '【】'],
          ['营运资金', '【】', '【】%', '【】'],
          ['合计', '【】', '100%', '—'],
        ],
      },
    },
  ];

  slides.forEach(s => {
    contentSlide(pptx, {
      title: s.title, subtitle: s.subtitle, bullets: s.bullets, table: s.table,
      brand, pageNum: s.pageNum, total,
    });
  });

  return pptx;
}

// ---- CLI ----
if (require.main === module) {
  const [cfgPath, outPath] = process.argv.slice(2);
  if (!cfgPath) {
    console.log('用法: node gen_pitch_deck.js <config.json> [out.pptx]');
    console.log('无配置时生成示例占位 deck: node gen_pitch_deck.js example out.pptx');
  }
  let cfg = {
    projectName: '【项目名】',
    round: '融资口径：【】',
    date: new Date().toISOString().slice(0, 10),
    brand: 'BP',
  };
  if (cfgPath && cfgPath !== 'example') {
    cfg = { ...cfg, ...JSON.parse(require('fs').readFileSync(cfgPath, 'utf8')) };
  }
  const out = outPath || path.join(process.cwd(), 'pitch-deck.pptx');
  const pptx = buildDeck(cfg);
  pptx.writeFile({ fileName: out }).then(() => {
    console.log('已生成:', out);
  }).catch(e => {
    console.error('生成失败:', e.message || e);
    process.exit(1);
  });
}

module.exports = { buildDeck };
