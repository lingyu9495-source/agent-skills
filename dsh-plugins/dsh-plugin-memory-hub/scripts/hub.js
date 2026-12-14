#!/usr/bin/env node
// hub.js — AI 记忆中枢（dsh-plugin-memory-hub）
// 让用户所有智能体共用一份永久长期记忆。三层：热层快照 / 温层事实 / 冷层归档。
// 模式：
//   中枢模式  配 MEM_HUB_URL + MEM_HUB_KEY（或 ~/.dsh-memory-hub/config.json）→ 云端/自托管底座
//   本地模式  未配中枢 → ~/.dsh-memory-hub/ 本地库（可 serve 给本机其他智能体）
//   serve     node hub.js serve --port 1940  起本机中枢，多智能体都连它
// 命令：
//   remember "内容" [--subject 主题] [--tags a,b] [--agent 名字]
//   search "查询" [--limit N] [--agent 名字]
//   recall [--agent 名字]              读交接快照 + 最近索引（新会话第一件事）
//   handoff "现状" [--todo 待办] [--agent 名字]
//   sync                               本地↔中枢双向对齐（同名覆盖=修正）
//   agents                             列出所有接入的智能体与各自最新记录
//   serve [--port N] [--host H]         起中枢服务（默认 127.0.0.1:1940）
//   verify                             验收四步
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import http from 'node:http';

const HOME = process.env.MEM_HUB_DIR || path.join(os.homedir(), '.dsh-memory-hub');
const CFG_FILE = path.join(HOME, 'config.json');
const AGENT = process.env.MEM_HUB_AGENT || 'default';

function loadCfg() {
  const env = {
    url: process.env.MEM_HUB_URL || '',
    key: process.env.MEM_HUB_KEY || '',
    user: process.env.MEM_HUB_USER || '',
  };
  let file = {};
  try { file = JSON.parse(fs.readFileSync(CFG_FILE, 'utf8')); } catch {}
  return {
    url: (env.url || file.url || '').replace(/\/$/, ''),
    key: env.key || file.key || '',
    user: env.user || file.user || AGENT,
  };
}

function ensureLocal(agent = AGENT) {
  const root = path.join(HOME, 'users', agent);
  for (const d of ['facts', 'archive', 'agents']) fs.mkdirSync(path.join(root, d), { recursive: true });
  const idx = path.join(root, 'MEMORY.md');
  const ho = path.join(root, 'HANDOFF.md');
  if (!fs.existsSync(idx)) fs.writeFileSync(idx, '# 记忆索引（热层）\n\n', 'utf8');
  if (!fs.existsSync(ho)) {
    fs.writeFileSync(ho, `# 交接快照\n\n## 现状\n（还没有记录）\n\n## 待办\n\n## 更新日期\n${today()}\n`, 'utf8');
  }
  return root;
}

function secretGuard(text) {
  const bad = [
    /(api[_-]?key|secret|token|passwd|password|private[_-]?key)\s*[:=]\s*\S+/i,
    /-----BEGIN [A-Z ]*PRIVATE KEY-----/,
    /\bAKIA[0-9A-Z]{16}\b/,
    /\bsk-[A-Za-z0-9]{20,}\b/,
  ];
  for (const re of bad) {
    if (re.test(text)) throw new Error('拦截：内容疑似含密钥/密码/私钥，禁止写入记忆。请脱敏后重试。');
  }
  return true;
}

function tokenize(text) {
  const s = String(text).toLowerCase();
  const out = [];
  for (const run of (s.match(/[一-鿿]+/g) || [])) {
    if (run.length === 1) out.push(run);
    for (let i = 0; i + 1 < run.length; i++) out.push(run.slice(i, i + 2));
  }
  for (const w of (s.match(/[a-z0-9_-]+/g) || [])) out.push(w);
  return out;
}

function now() { return new Date().toISOString().replace('T', ' ').slice(0, 19); }
function today() {
  const d = new Date();
  return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
}
function slugify(s) { return (s || 'note').replace(/[\\/:*?"<>|\s]+/g, '-').slice(0, 40); }

// ---- 中枢 HTTP（OpenViking 兼容）----
async function hubWrite(uri, content) {
  const cfg = loadCfg();
  if (!cfg.url) throw new Error('未配置中枢');
  const body = JSON.stringify({ uri, content, wait: true });
  const r = await fetch(`${cfg.url}/api/v1/content/write`, {
    method: 'POST',
    headers: {
      'X-API-Key': cfg.key,
      'X-OpenViking-User': cfg.user,
      'Content-Type': 'application/json; charset=utf-8',
    },
    body: Buffer.from(body, 'utf8'),
    signal: AbortSignal.timeout(60000),
  });
  const j = await r.json();
  if (!r.ok || j.status !== 'ok') throw new Error(`中枢写入失败 HTTP ${r.status} ${JSON.stringify(j).slice(0, 160)}`);
  return j.result && j.result.written_bytes;
}

async function hubSearch(query, limit = 5) {
  const cfg = loadCfg();
  if (!cfg.url) throw new Error('未配置中枢');
  const body = JSON.stringify({ query, limit });
  const r = await fetch(`${cfg.url}/api/v1/search/search`, {
    method: 'POST',
    headers: {
      'X-API-Key': cfg.key,
      'X-OpenViking-User': cfg.user,
      'Content-Type': 'application/json; charset=utf-8',
    },
    body: Buffer.from(body, 'utf8'),
    signal: AbortSignal.timeout(60000),
  });
  const j = await r.json();
  if (!r.ok) throw new Error(`中枢检索失败 HTTP ${r.status}`);
  return j;
}

// ---- 本地三层 ----
function rememberLocal(content, opts = {}) {
  const root = ensureLocal(opts.agent || AGENT);
  secretGuard(content);
  const subject = opts.subject || '';
  const tags = opts.tags || [];
  const d = today();
  const fname = `${d}-${slugify(subject || content.slice(0, 12))}-${Date.now().toString(36).slice(-4)}.md`;
  const file = path.join(root, 'facts', fname);
  const body = [
    '---',
    `date: ${now()}`,
    `agent: ${opts.agent || AGENT}`,
    subject ? `subject: ${subject}` : null,
    tags.length ? `tags: [${tags.join(', ')}]` : null,
    '---',
    '',
    content.trim(),
    '',
  ].filter((l) => l !== null).join('\n');
  fs.writeFileSync(file, body, 'utf8');
  const line = `- [${subject || content.slice(0, 20)}](facts/${fname}) — ${content.trim().slice(0, 60)}\n`;
  const idxPath = path.join(root, 'MEMORY.md');
  let idx = fs.readFileSync(idxPath, 'utf8');
  if (!idx.includes(fname)) fs.writeFileSync(idxPath, idx + line, 'utf8');
  // 冷层：30 天前的事实进 archive
  archiveCold(root);
  return { file, root };
}

function archiveCold(root) {
  const facts = path.join(root, 'facts');
  const cutoff = Date.now() - 30 * 24 * 3600 * 1000;
  for (const f of fs.readdirSync(facts).filter((x) => x.endsWith('.md'))) {
    const p = path.join(facts, f);
    if (fs.statSync(p).mtimeMs < cutoff) {
      fs.renameSync(p, path.join(root, 'archive', f));
    }
  }
}

function searchLocal(query, opts = {}) {
  const roots = [];
  if (opts.agent) {
    roots.push({ agent: opts.agent, dir: ensureLocal(opts.agent) });
  } else {
    const users = path.join(HOME, 'users');
    if (fs.existsSync(users)) {
      for (const a of fs.readdirSync(users)) roots.push({ agent: a, dir: ensureLocal(a) });
    } else {
      roots.push({ agent: AGENT, dir: ensureLocal(AGENT) });
    }
  }
  const q = new Set(tokenize(query));
  const scored = [];
  for (const { agent, dir } of roots) {
    for (const sub of ['facts', 'archive']) {
      const d = path.join(dir, sub);
      if (!fs.existsSync(d)) continue;
      for (const f of fs.readdirSync(d).filter((x) => x.endsWith('.md'))) {
        const text = fs.readFileSync(path.join(d, f), 'utf8');
        const toks = new Set(tokenize(text));
        let score = 0;
        for (const t of q) if (toks.has(t)) score += t.length >= 2 ? 2 : 1;
        if (score > 0) scored.push({ agent, sub, f, score, text });
      }
    }
  }
  scored.sort((a, b) => b.score - a.score);
  return scored;
}

// ---- 本地中枢服务（多智能体接入）----
function startServer(port = 1940, host = '127.0.0.1') {
  const server = http.createServer(async (req, res) => {
    const cors = {
      'Access-Control-Allow-Origin': '*',
      'Access-Control-Allow-Headers': 'Content-Type, X-API-Key, X-Memory-Agent',
      'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
    };
    if (req.method === 'OPTIONS') { res.writeHead(204, cors); return res.end(); }
    if (req.url === '/health') {
      res.writeHead(200, { ...cors, 'Content-Type': 'application/json; charset=utf-8' });
      return res.end(JSON.stringify({ ok: true, users: listAgents().length, ts: now() }));
    }
    if (req.url === '/api/v1/content/write' && req.method === 'POST') {
      let raw = '';
      req.on('data', (c) => (raw += c));
      req.on('end', () => {
        try {
          const b = JSON.parse(raw);
          if (!b.content) throw new Error('missing content');
          secretGuard(b.content);
          const agent = req.headers['x-memory-agent'] || AGENT;
          const { file } = rememberLocal(b.content, {
            agent,
            subject: b.subject || '',
            tags: b.tags || [],
          });
          res.writeHead(200, { ...cors, 'Content-Type': 'application/json; charset=utf-8' });
          res.end(JSON.stringify({ status: 'ok', result: { uri: b.uri || file, written_bytes: Buffer.byteLength(b.content) } }));
        } catch (e) {
          res.writeHead(400, { ...cors, 'Content-Type': 'application/json; charset=utf-8' });
          res.end(JSON.stringify({ status: 'error', message: e.message }));
        }
      });
      return;
    }
    if (req.url === '/api/v1/search/search' && req.method === 'POST') {
      let raw = '';
      req.on('data', (c) => (raw += c));
      req.on('end', () => {
        try {
          const b = JSON.parse(raw);
          const hits = searchLocal(b.query || '', { limit: b.limit || 5, agent: b.agent });
          res.writeHead(200, { ...cors, 'Content-Type': 'application/json; charset=utf-8' });
          res.end(JSON.stringify({
            status: 'ok',
            results: hits.slice(0, b.limit || 5).map((h) => ({
              score: h.score,
              agent: h.agent,
              path: `${h.sub}/${h.f}`,
              excerpt: (h.text.split('\n').filter((l) => l && !l.startsWith('---') && !/^(date|agent|subject|tags):/.test(l))[0] || '').slice(0, 120),
            })),
          }));
        } catch (e) {
          res.writeHead(400, { ...cors, 'Content-Type': 'application/json; charset=utf-8' });
          res.end(JSON.stringify({ status: 'error', message: e.message }));
        }
      });
      return;
    }
    if (req.url === '/api/v1/content/recall' && req.method === 'GET') {
      const root = ensureLocal(AGENT);
      const ho = fs.readFileSync(path.join(root, 'HANDOFF.md'), 'utf8');
      const idx = fs.readFileSync(path.join(root, 'MEMORY.md'), 'utf8');
      res.writeHead(200, { ...cors, 'Content-Type': 'application/json; charset=utf-8' });
      return res.end(JSON.stringify({ status: 'ok', handoff: ho, index: idx }));
    }
    res.writeHead(404, cors);
    res.end('not found');
  });
  server.listen(port, host, () => {
    console.log(`✓ 记忆中枢已启动 http://${host}:${port}`);
    console.log(`  多智能体接入：MEM_HUB_URL=http://${host}:${port}`);
    console.log(`  健康检查：GET /health · 写入 POST /api/v1/content/write · 检索 POST /api/v1/search/search`);
    console.log(`  数据目录：${HOME}/users/（一人/一智能体一目录）`);
    console.log(`  停止：Ctrl+C`);
  });
  return server;
}

function listAgents() {
  const users = path.join(HOME, 'users');
  if (!fs.existsSync(users)) return [];
  return fs.readdirSync(users).map((a) => {
    const root = ensureLocal(a);
    const facts = path.join(root, 'facts');
    const n = fs.existsSync(facts) ? fs.readdirSync(facts).filter((x) => x.endsWith('.md')).length : 0;
    let last = '';
    try {
      const files = fs.readdirSync(facts).filter((x) => x.endsWith('.md'));
      if (files.length) last = fs.statSync(path.join(facts, files[files.length - 1])).mtime.toISOString().slice(0, 16);
    } catch {}
    return { agent: a, facts: n, last };
  });
}

// ---- 命令实现 ----
function cmdRemember(content, flags) {
  secretGuard(content);
  const agent = flags.agent || AGENT;
  const { file } = rememberLocal(content, { ...flags, agent });
  console.log(`✓ 已记住 → ${file}`);
  console.log(`  agent=${agent} · 提示：写事件句更稳（时间+谁+做了什么+结论）`);
  const cfg = loadCfg();
  if (cfg.url) {
    hubWrite(`viking://user/${cfg.user}/memories/notes/${today()}-${slugify(flags.subject || 'note')}-${Date.now().toString(36).slice(-4)}.md`, content)
      .then((b) => console.log(`  ✓ 已同步中枢 (${b}B)：所有智能体可召回`))
      .catch((e) => console.log(`  ⚠ 中枢同步失败（本地已存）：${e.message}`));
  } else {
    console.log(`  本地模式：其他智能体通过 serve 接入即可共享；配 MEM_HUB_URL 可上云`);
  }
}

function cmdSearch(query, flags) {
  const limit = Number(flags.limit || 8);
  let hits = searchLocal(query, flags);
  // 中枢有则补搜（合并去重靠路径）
  const cfg = loadCfg();
  if (cfg.url) {
    try {
      const j = hubSearch(query, limit);
      const remote = (j.results || []).map((r) => ({
        agent: r.agent || cfg.user,
        sub: 'hub',
        f: r.path || r.uri || 'remote',
        score: r.score || 1,
        text: r.excerpt || r.content || '',
      }));
      hits = [...hits, ...remote].sort((a, b) => b.score - a.score);
    } catch (e) {
      console.log(`（中枢检索跳过：${e.message}）`);
    }
  }
  if (!hits.length) {
    console.log(`（无命中）「${query}」——记忆里没有，不许编。`);
    return [];
  }
  console.log(`命中 ${hits.length} 条：`);
  for (const h of hits.slice(0, limit)) {
    const head = (h.text.split('\n').filter((l) => l && !l.startsWith('---') && !/^(date|agent|subject|tags):/.test(l))[0] || '').slice(0, 70);
    console.log(`  [${h.score}] (${h.agent}) ${h.f} :: ${head}`);
  }
  return hits;
}

function cmdRecall(flags) {
  const root = ensureLocal(flags.agent || AGENT);
  console.log('=== 交接快照（HANDOFF · 热层）===');
  console.log(fs.readFileSync(path.join(root, 'HANDOFF.md'), 'utf8'));
  console.log('=== 记忆索引（MEMORY · 最近 20）===');
  const idx = fs.readFileSync(path.join(root, 'MEMORY.md'), 'utf8');
  const lines = idx.split('\n').filter((l) => l.startsWith('- '));
  console.log(lines.slice(-20).join('\n') || '（暂无）');
  console.log(`\n> 照快照接着干；细节用 search "关键词"。接入智能体：${listAgents().map((a) => a.agent).join(', ') || AGENT}`);
}

function cmdHandoff(status, flags) {
  const root = ensureLocal(flags.agent || AGENT);
  const body = `# 交接快照\n\n## 现状\n${status}\n\n## 待办\n${flags.todo || '（无）'}\n\n## 更新日期\n${today()}\n`;
  fs.writeFileSync(path.join(root, 'HANDOFF.md'), body, 'utf8');
  console.log(`✓ 交接快照已更新 → ${path.join(root, 'HANDOFF.md')}`);
}

function cmdAgents() {
  const list = listAgents();
  if (!list.length) { console.log('（还没有智能体接入）'); return; }
  console.log(`接入 ${list.length} 个智能体：`);
  for (const a of list) console.log(`  · ${a.agent} — 事实 ${a.facts} 条，最近 ${a.last || '—'}`);
}

function cmdVerify() {
  const marker = `verify-${Date.now()}`;
  rememberLocal(`${today()} 记忆中枢验收自检 ${marker}`, { subject: '验收自检', agent: AGENT });
  const hits = searchLocal(marker, {});
  console.log('\n=== 验收四步 ===');
  console.log('1. 写入: ✓');
  console.log(`2. 同会话召回: ${hits.length ? '✓' : '✗'}`);
  console.log('3. 跨会话/跨智能体召回: 新开一个会话（或另一个智能体）search 验收词——命中才算通过');
  console.log('4. 隔离: 换 MEM_HUB_DIR 另一目录搜同一词，应无命中');
  console.log('\n硬证据：新会话/另一智能体的上下文里能读到原文，而不是模型说「我记得」。');
}

// ---- CLI ----
const [cmd, ...rest] = process.argv.slice(2);
const flags = {};
const pos = [];
for (let i = 0; i < rest.length; i++) {
  const a = rest[i];
  if (a === '--subject') flags.subject = rest[++i];
  else if (a === '--tags') flags.tags = rest[++i].split(',');
  else if (a === '--agent') flags.agent = rest[++i];
  else if (a === '--todo') flags.todo = rest[++i];
  else if (a === '--limit') flags.limit = rest[++i];
  else if (a === '--port') flags.port = rest[++i];
  else if (a === '--host') flags.host = rest[++i];
  else if (a === '--dir') process.env.MEM_HUB_DIR = rest[++i];
  else pos.push(a);
}

try {
  if (cmd === 'remember') cmdRemember(pos.join(' '), flags);
  else if (cmd === 'search') cmdSearch(pos.join(' '), flags);
  else if (cmd === 'recall') cmdRecall(flags);
  else if (cmd === 'handoff') cmdHandoff(pos.join(' '), flags);
  else if (cmd === 'agents') cmdAgents();
  else if (cmd === 'verify') cmdVerify();
  else if (cmd === 'serve') startServer(Number(flags.port || 1940), flags.host || '127.0.0.1');
  else if (cmd === 'sync') {
    // 本地已是最新；中枢有则把 MEMORY/HANDOFF 推上去（幂等覆盖）
    const root = ensureLocal(flags.agent || AGENT);
    const cfg = loadCfg();
    if (!cfg.url) { console.log('未配 MEM_HUB_URL，本地模式无需 sync。'); process.exit(0); }
    for (const f of ['MEMORY.md', 'HANDOFF.md']) {
      const c = fs.readFileSync(path.join(root, f), 'utf8');
      await hubWrite(`viking://user/${cfg.user}/memories/notes/${f}`, c);
      console.log(`✓ 已推中枢 ${f}`);
    }
  } else {
    console.log('hub.js — AI 记忆中枢（所有智能体共用永久长期记忆）');
    console.log('  remember "内容" --subject 主题 --tags a,b --agent 名字');
    console.log('  search "查询" --limit N --agent 名字');
    console.log('  recall [--agent 名字]                 新会话/新智能体先跑这个');
    console.log('  handoff "现状" --todo "待办"');
    console.log('  agents                                列出接入的智能体');
    console.log('  sync                                  本地↔中枢对齐');
    console.log('  serve --port 1940                     起本机中枢（多智能体接入）');
    console.log('  verify                                验收四步');
    console.log('\n环境变量：MEM_HUB_URL / MEM_HUB_KEY / MEM_HUB_USER / MEM_HUB_AGENT / MEM_HUB_DIR');
  }
} catch (e) {
  console.error('✗', e.message);
  process.exit(1);
}
