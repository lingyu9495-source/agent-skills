#!/usr/bin/env node
// mem.js — AI 记忆接续本地 CLI（dsh-plugin-memory-relay）
// 解决：DSH 新会话记不住上次干到哪。本地明文 md，一条记忆一文件，零依赖零出网。
// 用法：
//   node mem.js recall                     新会话启动：读交接快照+索引（30 秒接续）
//   node mem.js remember "内容" [选项]      定案必写（时间+谁+做了什么+结论）
//   node mem.js search "关键词"            中文双字词元检索
//   node mem.js handoff "现状一句话"        更新交接快照
//   node mem.js verify                     跨会话召回验收
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';

const ROOT = process.env.DSH_MEMORY_DIR || path.join(os.homedir(), '.dsh-memory');
const FACTS = path.join(ROOT, 'facts');
const INDEX = path.join(ROOT, 'MEMORY.md');
const HANDOFF = path.join(ROOT, 'HANDOFF.md');

function ensure() {
  fs.mkdirSync(FACTS, { recursive: true });
  if (!fs.existsSync(INDEX)) fs.writeFileSync(INDEX, '# 记忆索引\n\n', 'utf8');
  if (!fs.existsSync(HANDOFF)) fs.writeFileSync(HANDOFF, '# 交接快照\n\n## 现状\n（还没有记录）\n\n## 待办\n\n## 更新日期\n' + new Date().toISOString().slice(0, 10) + '\n', 'utf8');
}

// 密钥拦截：写入前扫描（铁律：账号密码 apikey 私钥禁入产品与记忆）
function secretGuard(text) {
  const bad = [
    /(api[_-]?key|secret|token|passwd|password|private[_-]?key)\s*[:=]\s*\S+/i,
    /-----BEGIN [A-Z ]*PRIVATE KEY-----/,
    /\bAKIA[0-9A-Z]{16}\b/,
    /\bsk-[A-Za-z0-9]{20,}\b/,
  ];
  for (const re of bad) if (re.test(text)) {
    throw new Error('拦截：内容疑似含密钥/密码/私钥，禁止写入记忆。请脱敏后重试。');
  }
  return true;
}

function tokenize(text) {
  // 中文双字词元 + 英文单词（对齐 sage-mem 思路：词面召回要认中文）
  const s = text.toLowerCase();
  const out = [];
  const cjk = s.match(/[一-鿿]+/g) || [];
  for (const run of cjk) {
    if (run.length === 1) out.push(run);
    for (let i = 0; i + 1 < run.length; i++) out.push(run.slice(i, i + 2));
  }
  for (const w of (s.match(/[a-z0-9_-]+/g) || [])) out.push(w);
  return out;
}

function now() {
  return new Date().toISOString().replace('T', ' ').slice(0, 19);
}

function today() {
  const d = new Date();
  return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
}

function slugify(subject) {
  return (subject || 'note').replace(/[\\/:*?"<>|\s]+/g, '-').slice(0, 40);
}

function remember(content, opts = {}) {
  ensure();
  secretGuard(content);
  const subject = opts.subject || '';
  const tags = opts.tags || [];
  const d = today();
  const fname = `${d}-${slugify(subject || content.slice(0, 12))}.md`;
  const file = path.join(FACTS, fname);
  const body = [
    '---',
    `date: ${now()}`,
    subject ? `subject: ${subject}` : null,
    tags.length ? `tags: [${tags.join(', ')}]` : null,
    '---',
    '',
    content.trim(),
    '',
  ].filter((l) => l !== null).join('\n');
  fs.writeFileSync(file, body, 'utf8');

  // 索引一行
  const line = `- [${subject || content.slice(0, 20)}](facts/${fname}) — ${content.trim().slice(0, 60)}\n`;
  let idx = fs.readFileSync(INDEX, 'utf8');
  if (!idx.includes(fname)) fs.writeFileSync(INDEX, idx + line, 'utf8');

  console.log(`✓ 已记住 -> ${file}`);
  console.log(`  提示：写事件句更稳（时间+谁+做了什么+结论）；换口径用 --subject 新值，旧条自动被新条替代。`);
  return file;
}

function search(query) {
  ensure();
  const q = new Set(tokenize(query));
  const files = fs.readdirSync(FACTS).filter((f) => f.endsWith('.md'));
  const scored = [];
  for (const f of files) {
    const text = fs.readFileSync(path.join(FACTS, f), 'utf8');
    const toks = new Set(tokenize(text));
    let score = 0;
    for (const t of q) if (toks.has(t)) score += t.length >= 2 ? 2 : 1;
    if (score > 0) scored.push({ f, score, text });
  }
  scored.sort((a, b) => b.score - a.score);
  if (!scored.length) {
    console.log(`（无命中）「${query}」——记忆里没有，不许编。`);
    return [];
  }
  console.log(`命中 ${scored.length} 条：`);
  for (const s of scored.slice(0, 8)) {
    const head = s.text.split('\n').filter((l) => l && !l.startsWith('---') && !l.startsWith('date:') && !l.startsWith('subject:') && !l.startsWith('tags:'))[0] || '';
    console.log(`  [${s.score}] ${s.f} :: ${head.slice(0, 70)}`);
  }
  return scored;
}

function recall() {
  ensure();
  console.log('=== 交接快照（HANDOFF）===');
  console.log(fs.readFileSync(HANDOFF, 'utf8'));
  console.log('=== 记忆索引（MEMORY）===');
  const idx = fs.readFileSync(INDEX, 'utf8');
  const lines = idx.split('\n').filter((l) => l.startsWith('- '));
  console.log(lines.slice(-20).join('\n') || '（暂无）');
  console.log('\n> 用法：先照快照接着干；细节用 search "关键词" 定点查 facts/。');
}

function handoff(status) {
  ensure();
  const todo = process.argv.slice(4).join(' ') || '';
  const body = `# 交接快照\n\n## 现状\n${status}\n\n## 待办\n${todo || '（无）'}\n\n## 更新日期\n${today()}\n`;
  fs.writeFileSync(HANDOFF, body, 'utf8');
  console.log(`✓ 交接快照已更新 -> ${HANDOFF}`);
}

function verify() {
  ensure();
  const marker = `verify-${Date.now()}`;
  remember(`2026-${today()} 记忆接续验收自检 ${marker}`, { subject: '验收自检' });
  const hits = search(marker);
  console.log('\n=== 验收四步 ===');
  console.log('1. 写入: ✓');
  console.log(`2. 同会话召回: ${hits.length ? '✓' : '✗'}`);
  console.log('3. 跨会话召回: 新开一个会话跑 `node mem.js recall` 或 search 验收自检——命中才算通过（90% 假成功死在这步）');
  console.log('4. 隔离: 换 DSH_MEMORY_DIR 另一目录搜同一词，应无命中');
  console.log('\n硬证据：会话文件里能 grep 到注入的快照原文，而不是模型说「我记得」。');
}

// ---- CLI ----
const [cmd, ...rest] = process.argv.slice(2);
const flags = {};
const pos = [];
for (let i = 0; i < rest.length; i++) {
  if (rest[i] === '--subject') flags.subject = rest[++i];
  else if (rest[i] === '--tags') flags.tags = rest[++i].split(',');
  else if (rest[i] === '--dir') process.env.DSH_MEMORY_DIR = rest[++i];
  else pos.push(rest[i]);
}

try {
  if (cmd === 'remember') remember(pos.join(' '), flags);
  else if (cmd === 'search') search(pos.join(' '));
  else if (cmd === 'recall') recall();
  else if (cmd === 'handoff') handoff(pos.join(' '));
  else if (cmd === 'verify') verify();
  else {
    console.log('用法: node mem.js recall|remember|search|handoff|verify');
    console.log('  recall                     新会话启动读交接快照');
    console.log('  remember "内容" --subject 主题 --tags a,b');
    console.log('  search "关键词"            中文整句可召回');
    console.log('  handoff "现状" [待办]      会话收尾更新快照');
    console.log('  verify                     验收四步');
  }
} catch (e) {
  console.error('✗', e.message);
  process.exit(1);
}
