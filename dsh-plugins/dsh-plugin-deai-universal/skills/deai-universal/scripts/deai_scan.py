# -*- coding: utf-8 -*-
"""
deai_scan.py —— 中文文本「AI 痕迹」特征扫描器（纯 Python 标准库，零依赖，可离线运行）

用法::

    python scripts/deai_scan.py <文本文件路径> [--genre general|article|social|novel|report|academic] [--json] [--top N]

示例::

    python scripts/deai_scan.py draft.txt
    python scripts/deai_scan.py draft.txt --genre novel --top 5
    python scripts/deai_scan.py draft.txt --genre social --json

说明：不支持 stdin，必须传文件路径；默认语体 general，默认 --top 10。
正常退出码 0；文件不存在或不可读退出码 2（同时向 stderr 打印原因）。

【诚实声明 · 请先读这段】
本脚本做的是**确定性文本特征统计 + 启发式评分**，它**不是 AI 检测器**。
它只统计「形式上可观察的东西」：词表命中次数、句长分布、比喻/对偶/连接词密度、
段落长度离散度、人味信号数量。输出的 ai_score 是这些特征的加权和，用于生成一份
「该改哪里」的清单。

    - 它**不能**判断一段文字是否由 AI 生成，也**不能**预测任何平台会不会拦截。
    - 高分只说明「表达形式过于整齐、套话过于密集」，不代表内容有问题；低分也不代表安全。
    - 所有判定都是启发式正则，不做语义理解，不读上下文，不联网。

【已知局限】
1. 启发式正则不是语义判断：比喻/专有名词/口语等口径都会双向出错（例如归一化后仍可能
   把固定词当成比喻词），所以指标只适合横向比较、只适合生成清单，不适合当结论。
2. 短文本不稳定：少于约 150 字时密度类指标波动很大，脚本会打提示；句数 < 3 或段落数 < 3 时
   节奏/段落一致性不可测，脚本会显式剔除该项并在报告里标注「不可测」，而不是给 0 分凑数。
3. 词表决定上限：词表按中文 AI 文本的高频形式特征编纂，对新出现的话术会漏报；
   脚本无法替代人读一遍原文。

【ai_score 权重公式 · 调参记录】
各子指标先归一化到 0-1（数值越高越像 AI），加权求和后减去「人味信号」折扣，clamp 到 0-100：

    s_word      = min(hit_density / 18, 1)      命中密度满分线 18 次/千字（>18 视为套话偏高）
    s_rhythm    = 1 - min(cv / 0.60, 1)         句长变异系数 cv>=0.60 记 0 分；cv<0.45 判「机器拍子」
    s_metaphor  = min(metaphor_per_1k / 10, 1)  7/千字 已是刺头（人类正常 3-6）
    s_parallel  = min(parallel_per_1k / 3, 1)
    s_connector = min(connector_per_1k / 8, 1)
    s_dash      = min(dash_per_1k / 4, 1)
    s_para      = 1 - min(段长cv / 0.80, 1)     段落数 < 3 时不可测，剔除该项并按比例放大其余权重
    h_human     = min(human_signal_density / 25, 1)   25 处/千字视为人味充足

    score = 100 * clamp( 0.28*s_word + 0.19*s_rhythm + 0.15*s_metaphor + 0.15*s_parallel
                       + 0.11*s_connector + 0.06*s_dash + 0.06*s_para
                       - 0.22*h_human , 0, 1)

权重合计 1.00；人味折扣最大 0.22（只做折扣，不抹平形式特征）。调参记录见
_selftest/scan_results.txt：第 1 轮用折扣 0.28，方向正确（AI 味样例远高于真人样例）但把
形式特征不强的公文样例压到 0 分、丧失分辨力，故降到 0.22；同时把对偶正则的中断字符集
放开逗号（中文「不是A，而是B」标准写法中间带逗号，排除逗号会整片漏掉最常见的对偶形态）。
最终实测：AI 味样例 70 分，真人味样例 0 分，差值远超 25 分的方向性要求。
"""

import argparse
import json
import re
import statistics
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# 输出兜底：Windows 控制台可能是 GBK，中文/符号直写会抛 UnicodeEncodeError。
# 输出里不使用任何 emoji，这里再做一层 reconfigure 兜底。
# ---------------------------------------------------------------------------
try:  # pragma: no cover - 取决于运行环境
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
try:  # stderr 保持控制台原编码，仅把不可编码字符替换掉，避免刷屏乱码
    sys.stderr.reconfigure(errors="replace")
except Exception:
    pass

VERSION = "1.0.0"

# ---------------------------------------------------------------------------
# 常量：分句/分词口径、风险阈值、权重
# ---------------------------------------------------------------------------

# 分句终止符（引号内不切）
SENT_END_CHARS = "。！？\n"
# 参与「引号内不切分」判定的引号字符（成对出现即切换状态）
QUOTE_CHARS = "“”「」『』\"'"

# 风险阈值：（high 线, medium 线）。六种文体口径必须与文档一致。
GENRE_THRESHOLDS = {
    "general": (60, 30),
    "article": (55, 28),
    "social": (50, 25),
    "novel": (60, 30),
    "report": (65, 35),
    "academic": (70, 40),
}

# 评分权重（越高越像 AI 的七项），合计 1.00
W_WORD = 0.28
W_RHYTHM = 0.19
W_METAPHOR = 0.15
W_PARALLEL = 0.15
W_CONNECTOR = 0.11
W_DASH = 0.06
W_PARA = 0.06
W_HUMAN = 0.22  # 人味信号折扣权重（从总分里扣；只做折扣，不抹平形式特征）

# 归一化满分线
DEN_WORD = 18.0        # 命中密度 次/千字
CV_REF = 0.60          # 句长变异系数参考上限（人写常见 >0.6）
DEN_METAPHOR = 10.0    # 比喻密度 次/千字
DEN_PARALLEL = 3.0     # 对偶密度 次/千字
DEN_CONNECTOR = 8.0    # 连接词密度 次/千字
DEN_DASH = 4.0         # 破折号密度 次/千字
PARA_CV_REF = 0.80     # 段落长度变异系数参考上限
DEN_HUMAN = 25.0       # 人味信号密度 处/千字

# 判据线（来自实践教训，务必保留）
CV_UNIFORM_LINE = 0.45       # 句长 cv < 0.45 => 节奏太平（机器拍子）
METAPHOR_HEADY_LINE = 7.0    # 比喻密度 >= 7/千字 => 刺头章（人类正常 3-6）
WORD_DENSITY_LINE = 18.0     # 套话密度 > 18/千字 => 偏高
HUMAN_DENSITY_LINE = 10.0    # 人味信号密度 < 10/千字 => 偏薄

# 比喻词表
METAPHOR_WORDS = ["像", "好像", "仿佛", "犹如", "宛如", "好似", "如同", "一样", "似的", "恍若", "恰似"]

# 比喻统计前的固定剔除词（最小集，须与文档口径一致；json 里可追加更多误报词）
STOPWORDS_METAPHOR_MIN = [
    "画像", "如果", "如何", "比如", "例如", "假如", "如若", "何如", "就算", "好像", "好比",
    "诸如", "譬如",
]

# 机械化连接词（用于 connector_per_1k）
CONNECTORS = [
    "首先", "其次", "再次", "然后", "最后", "然而", "此外", "因此", "总之", "综上所述",
    "总而言之", "换句话说", "换言之", "与此同时", "不仅如此", "更重要的是", "由此可见",
    "不难看出", "不难发现", "众所周知", "事实上", "基于此", "在此基础上", "相比之下",
    "一方面", "另一方面", "总的来说", "归纳起来", "第一，", "第二，", "第三，",
    "就目前来看", "从长远来看", "进而",
]

# 对偶/排比句正则（含三项并列逗号结构）
# 注意：中文里「不是A，而是B」「与其说A，不如说B」的标准写法**中间带逗号**，
# 所以中断字符集只排除句末标点与换行，不能排除逗号——排除逗号会把最常见的
# 对偶形态整片漏掉（实测踩过）。用惰性匹配 + 长度上限防止跨小句误连。
PARALLEL_PATTERNS = [
    r"不是[^。！？；\n]{1,15}?而是",
    r"与其[^。！？；\n]{1,15}?不如",
    r"越[^。！？；\n]{1,10}?越",
    r"既[^。！？；\n]{1,15}?又",
    r"不仅[^。！？；\n]{1,15}?(?:更是|而且还|也是)",
    r"(?:[^，。！？；、\n]{2,10}、){2,}[^，。！？；\n]{2,10}",
]

# 破折号：先匹配成对的「——」，再匹配单个「—」
DASH_RE = re.compile(r"——|—")

# --- 人味信号：全部是启发式正则，不是语义判断 ---------------------------------
RE_ARABIC_NUM = re.compile(r"\d+(?:\.\d+)?%?")
RE_CN_NUM = re.compile(r"[零一二三四五六七八九十百千万亿两]{2,}")
RE_PROPER_NOUN = re.compile(
    r"《[^》]{1,30}》"
    r"|[「【][^」】]{1,30}[」】]"
    r"|[一-龥]{2,8}(?:公司|集团|大学|学院|研究院|研究所|协会|银行|基金|工作室|事务所|医院|中学|小学|工厂|科技|平台)"
)
RE_DIALOGUE_QUOTE = re.compile(r"[“\"][^”\"]{2,60}[”\"]")
RE_COLLOQUIAL = re.compile(r"[吗呢吧啊咋啥咱嘛嘿哎嗯唉]")
RE_FIRST_PERSON = re.compile(r"[我咱俺]")
RE_TIME_PLACE = re.compile(
    r"(?:今天|昨天|前天|明天|上周|本周|下周|上个月|这个月|去年|今年|明年|上午|下午|晚上|凌晨|中午"
    r"|\d{4}年|\d{1,2}月\d{1,2}日|\d{1,2}点)"
    r"|[一-龥]{2,6}(?:市|省|县|镇|村|街道|大道)"
)

# 词表缺失时的内置最小词表（必须保证脚本照常运行）
FALLBACK_TERMS = [
    {"term": "值得注意的是", "level": 5, "category": "连接词"},
    {"term": "综上所述", "level": 5, "category": "连接词"},
    {"term": "总而言之", "level": 5, "category": "连接词"},
    {"term": "不难看出", "level": 5, "category": "连接词"},
    {"term": "首先", "level": 3, "category": "连接词"},
    {"term": "其次", "level": 3, "category": "连接词"},
    {"term": "此外", "level": 3, "category": "连接词"},
    {"term": "因此", "level": 3, "category": "连接词"},
    {"term": "然而", "level": 3, "category": "连接词"},
    {"term": "在当今社会", "level": 5, "category": "套话"},
    {"term": "具有重要意义", "level": 5, "category": "套话"},
    {"term": "起着至关重要的作用", "level": 5, "category": "套话"},
    {"term": "不容忽视", "level": 4, "category": "套话"},
    {"term": "不言而喻", "level": 4, "category": "套话"},
    {"term": "在一定程度上", "level": 5, "category": "万能状语"},
    {"term": "毋庸置疑", "level": 5, "category": "万能状语"},
    {"term": "毫无疑问", "level": 5, "category": "万能状语"},
    {"term": "有研究表明", "level": 5, "category": "模糊归因"},
    {"term": "令人惊叹", "level": 4, "category": "情绪宣告"},
    {"term": "前所未有", "level": 4, "category": "过度修饰"},
]


# ---------------------------------------------------------------------------
# 基础工具
# ---------------------------------------------------------------------------

def log(msg):
    """日志一律走 stderr，保证 --json 时 stdout 只有 JSON。"""
    sys.stderr.write(msg + "\n")


def to_halfwidth_lower(s):
    """全角 ASCII -> 半角，并转小写，用于词表命中的归一化比对。"""
    out = []
    for ch in s:
        code = ord(ch)
        if 0xFF01 <= code <= 0xFF5E:
            out.append(chr(code - 0xFEE0))
        elif code == 0x3000:
            out.append(" ")
        else:
            out.append(ch)
    return "".join(out).lower()


def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def level_stars(n):
    return "★" * int(n)


def stars_to_int(s):
    return s.count("★") if isinstance(s, str) else int(s)


def strip_whitespace_len(text):
    return len(re.sub(r"\s", "", text))


# ---------------------------------------------------------------------------
# 词表加载
# ---------------------------------------------------------------------------

def load_wordlist(script_path):
    """加载 references/ai-wordlist.json。

    路径按脚本位置推导（<skill>/scripts/deai_scan.py -> <skill>/references/ai-wordlist.json）。
    文件缺失、JSON 损坏、结构不对时一律**优雅降级**到内置最小词表并继续运行，
    只在 stderr 打印一条提示，不做任何联网或环境变量读取。
    """
    wl_path = Path(script_path).resolve().parent.parent / "references" / "ai-wordlist.json"
    terms = []
    stopwords = list(STOPWORDS_METAPHOR_MIN)
    source = "builtin-fallback"
    if wl_path.is_file():
        try:
            with open(wl_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            raw = data.get("terms") or []
            for item in raw:
                if not isinstance(item, dict):
                    continue
                term = str(item.get("term", "")).strip()
                if not term:
                    continue
                lvl = item.get("level", 3)
                n = stars_to_int(lvl) if not isinstance(lvl, int) else lvl
                n = max(1, min(5, int(n)))
                rec = {
                    "term": term,
                    "level": n,
                    "category": str(item.get("category", "未分类")),
                    "regex": bool(item.get("regex")),
                }
                if rec["regex"]:
                    pat = str(item.get("pattern") or term)
                    try:
                        rec["compiled"] = re.compile(pat)
                    except re.error:
                        continue  # 坏正则跳过，不影响其余词表
                terms.append(rec)
            sw = data.get("stopwords_metaphor")
            if isinstance(sw, list) and sw:
                merged = list(sw)
                for w in STOPWORDS_METAPHOR_MIN:
                    if w not in merged:
                        merged.append(w)
                stopwords = [str(x) for x in merged if str(x).strip()]
            if terms:
                source = str(wl_path)
        except (OSError, ValueError, UnicodeDecodeError) as exc:
            terms = []
            log("[提示] 词表文件读取失败（%s），已降级到内置最小词表。" % exc.__class__.__name__)
    else:
        log("[提示] 未找到 references/ai-wordlist.json，已降级到内置最小词表（结果仍可用，覆盖面较小）。")

    if not terms:
        for item in FALLBACK_TERMS:
            terms.append({
                "term": item["term"],
                "level": item["level"],
                "category": item["category"],
                "regex": False,
            })
    return terms, stopwords, source


# ---------------------------------------------------------------------------
# 切分
# ---------------------------------------------------------------------------

def split_sentences(text):
    """按 。！？\\n 切句；引号内的终止符不切。引号成对切换（启发式）。"""
    sents, buf, in_quote = [], [], False
    for ch in text:
        if ch in QUOTE_CHARS:
            in_quote = not in_quote
            buf.append(ch)
            continue
        buf.append(ch)
        if ch in SENT_END_CHARS and not in_quote:
            seg = "".join(buf).strip()
            if seg:
                sents.append(seg)
            buf = []
    tail = "".join(buf).strip()
    if tail:
        sents.append(tail)
    return sents


def sentence_length(sent):
    """句长 = 去掉首尾空白与结尾终止标点后的字符数。"""
    s = sent.strip()
    while s and s[-1] in SENT_END_CHARS:
        s = s[:-1]
    s = s.strip()
    return len(re.sub(r"\s", "", s))


def split_paragraphs(text):
    """段落：按空行/换行切分，丢掉空段。"""
    return [p.strip() for p in re.split(r"\n+", text) if p.strip()]


# ---------------------------------------------------------------------------
# 指标计算
# ---------------------------------------------------------------------------

def count_terms(norm_text, terms):
    """统计词表命中。字面词用非重叠计数；regex 条目用 findall。"""
    hits = []
    for t in terms:
        if t["regex"]:
            cnt = len(t["compiled"].findall(norm_text))
        else:
            key = to_halfwidth_lower(t["term"])
            cnt = norm_text.count(key) if key else 0
        if cnt > 0:
            hits.append({
                "term": t["term"],
                "count": cnt,
                "level": level_stars(t["level"]),
                "_lvl": t["level"],
                "category": t["category"],
                "regex": t["regex"],
                "compiled": t.get("compiled"),
            })
    # 按严重度排序（★ 越多越前），同级按命中次数降序
    hits.sort(key=lambda h: (-h["_lvl"], -h["count"], h["term"]))
    return hits


def count_parallel(text):
    total = 0
    for pat in PARALLEL_PATTERNS:
        total += len(re.findall(pat, text))
    return total


def count_connectors(text):
    total = 0
    for w in CONNECTORS:
        total += text.count(w)
    return total


def peel_stopwords(text, stopwords):
    """比喻统计前先剔除固定词：不剔会把「画像/如果/如何」当成比喻，清单基本作废。"""
    if not stopwords:
        return text
    pattern = "|".join(re.escape(w) for w in sorted(stopwords, key=len, reverse=True))
    return re.sub(pattern, "", text)


def count_metaphors(text, stopwords):
    peeled = peel_stopwords(text, stopwords)
    total = 0
    for w in METAPHOR_WORDS:
        total += peeled.count(w)
    return total


def count_human_signals(text):
    """人味信号：全部启发式正则统计，不做语义判断。

    numbers        阿拉伯数字 / 中文数字（中文数字取连续 2 字以上，降低「一个」这类误报）
    proper_nouns   书名号、《》、「」【】内实体、机构后缀词
    dialogue_quotes 成对引号内的片段数
    colloquial     口语标记字（吗呢吧啊咋啥咱嘛嘿哎嗯唉）
    first_person   我/咱/俺
    concrete_time_place 具体时间词 + 地名后缀词
    """
    return {
        "numbers": len(RE_ARABIC_NUM.findall(text)) + len(RE_CN_NUM.findall(text)),
        "proper_nouns": len(RE_PROPER_NOUN.findall(text)),
        "dialogue_quotes": len(RE_DIALOGUE_QUOTE.findall(text)),
        "colloquial": len(RE_COLLOQUIAL.findall(text)),
        "first_person": len(RE_FIRST_PERSON.findall(text)),
        "concrete_time_place": len(RE_TIME_PLACE.findall(text)),
    }


def analyze(text, terms, stopwords, genre, top_n):
    """跑完所有指标，返回 (report_dict, sentences, para_uniformity_measurable)。"""
    chars = strip_whitespace_len(text)
    per_k = (1000.0 / chars) if chars > 0 else 0.0

    norm_text = to_halfwidth_lower(text)
    hits = count_terms(norm_text, terms)
    hit_total = sum(h["count"] for h in hits)
    word_density = hit_total * per_k

    sents = split_sentences(text)
    lens = [sentence_length(s) for s in sents]
    lens = [x for x in lens if x > 0]
    # 句数 < 3 时句长变异系数没有统计意义（1 句算不出离散度，2 句的 cv 无参考价值）。
    # 必须显式判定「不可测」：否则 cv=0 会被当成「节奏完全均匀」，空文件/单句文本
    # 反而白拿满格节奏分（实测踩过的坑：空文件拿到 19 分）。
    rhythm_measurable = len(lens) >= 3
    if lens:
        mean_len = statistics.mean(lens)
        stdev_len = statistics.pstdev(lens) if len(lens) > 1 else 0.0
        cv = (stdev_len / mean_len) if mean_len > 0 else 0.0
    else:
        mean_len = 0.0
        stdev_len = 0.0
        cv = 0.0
    rhythm_uniformity = clamp(1.0 - (cv / CV_REF)) if rhythm_measurable else 0.0

    metaphors = count_metaphors(text, stopwords)
    metaphor_per_1k = metaphors * per_k
    parallels = count_parallel(text)
    parallel_per_1k = parallels * per_k
    dashes = len(DASH_RE.findall(text))
    dash_per_1k = dashes * per_k
    connectors = count_connectors(text)
    connector_per_1k = connectors * per_k

    paras = split_paragraphs(text)
    para_lens = [strip_whitespace_len(p) for p in paras]
    para_measurable = len([x for x in para_lens if x > 0]) >= 3
    if para_measurable:
        p_mean = statistics.mean(para_lens)
        p_cv = (statistics.pstdev(para_lens) / p_mean) if p_mean > 0 else 0.0
        para_uniformity = clamp(1.0 - (p_cv / PARA_CV_REF))
    else:
        p_cv = 0.0
        para_uniformity = 0.0

    human = count_human_signals(text)
    human_total = sum(human.values())
    human_density = human_total * per_k

    # --- 加权评分 ---
    s_word = clamp(word_density / DEN_WORD)
    s_rhythm = rhythm_uniformity
    s_metaphor = clamp(metaphor_per_1k / DEN_METAPHOR)
    s_parallel = clamp(parallel_per_1k / DEN_PARALLEL)
    s_connector = clamp(connector_per_1k / DEN_CONNECTOR)
    s_dash = clamp(dash_per_1k / DEN_DASH)
    s_para = para_uniformity
    h_human = clamp(human_density / DEN_HUMAN)

    weights = {
        "word": W_WORD, "rhythm": W_RHYTHM, "metaphor": W_METAPHOR,
        "parallel": W_PARALLEL, "connector": W_CONNECTOR, "dash": W_DASH, "para": W_PARA,
    }
    raw = (W_WORD * s_word + W_METAPHOR * s_metaphor
           + W_PARALLEL * s_parallel + W_CONNECTOR * s_connector + W_DASH * s_dash)
    if rhythm_measurable:
        raw += W_RHYTHM * s_rhythm
    else:
        # 句数不足 3：节奏不可测，剔除该项（不按比例放大其余权重，避免短文被系统性抬分）
        weights["rhythm"] = 0.0
    if para_measurable:
        raw += W_PARA * s_para
    else:
        # 段落只数不足以测一致性：剔除该项（同上，不放大其余权重）
        weights["para"] = 0.0
    raw = clamp(raw) - W_HUMAN * h_human
    ai_score = int(round(clamp(raw) * 100))

    high_line, med_line = GENRE_THRESHOLDS[genre]
    if ai_score >= high_line:
        risk = "high"
    elif ai_score >= med_line:
        risk = "medium"
    else:
        risk = "low"

    sample = [{"metric": k, "value": round(v, 3)} for k, v in {
        "s_word": s_word, "s_rhythm": s_rhythm, "s_metaphor": s_metaphor,
        "s_parallel": s_parallel, "s_connector": s_connector,
        "s_dash": s_dash, "s_para": s_para if para_measurable else 0.0,
        "h_human": h_human,
    }.items()]

    cjk_chars = len(re.findall(r"[\u4e00-\u9fff]", text))
    cjk_ratio = cjk_chars / chars if chars > 0 else 0.0

    report = {
        "genre": genre,
        "chars": chars,
        "ai_score": ai_score,
        "risk": risk,
        "risk_thresholds": {"high": high_line, "medium": med_line},
        "metrics": {
            "ai_word_hits": [
                {"term": h["term"], "count": h["count"], "level": h["level"]}
                for h in hits[:top_n]
            ],
            "ai_word_density": round(word_density, 1),
            "sentence_len_mean": round(mean_len, 1),
            "sentence_len_stdev": round(stdev_len, 1),
            "sentence_len_cv": round(cv, 2),
            "rhythm_uniformity": round(rhythm_uniformity, 2),
            "metaphor_per_1k": round(metaphor_per_1k, 1),
            "parallel_per_1k": round(parallel_per_1k, 1),
            "dash_per_1k": round(dash_per_1k, 1),
            "connector_per_1k": round(connector_per_1k, 1),
            "para_uniformity": round(para_uniformity, 2),
            "human_signals": human,
        },
        "top_fixes": [],
        "_internals": {
            "hit_total": hit_total,
            "hit_all": hits,
            "sentences": sents,
            "sentence_len_mean": mean_len,
            "human_density": round(human_density, 1),
            "para_count": len(paras),
            "para_cv": round(p_cv, 2),
            "para_measurable": para_measurable,
            "rhythm_measurable": rhythm_measurable,
            "sentence_count": len(lens),
            "cjk_ratio": round(cjk_ratio, 3),
            "component_scores": sample,
            "stopwords": stopwords,
            "chars": chars,
        },
    }
    return report


# ---------------------------------------------------------------------------
# top_fixes：挑最该改的句子 + 给出「为什么像」和「怎么改」
# ---------------------------------------------------------------------------

TAG_REASONS = {
    "套话命中": (
        "「%s」这类词是语言模型的高频默认填充，整篇复用同一批连接词/套话时最显眼。",
        "直接删掉，把两句并排放：'成本涨了。订单没涨。' —— 因果让读者自己接，不要用「因此」替他说。",
    ),
    "对偶句式密集": (
        "「不是…而是…」「与其…不如…」成对出现是机器拍子；人只在真需要对比时用一次。",
        "拆成单句判断，只留一边：'这个方案要重做。' 对比交给上下文，不要交给句式。",
    ),
    "破折号密集": (
        "破折号在 AI 文本里常被当成'加解释'的万能补丁，连着出现会显得话没说完就补一句。",
        "把破折号换成句号，拆成两句；或者干脆删掉后半句解释。",
    ),
    "比喻套路": (
        "「像/仿佛/宛如」堆在一起且都是模板化联想，没有具体观察，读者得不到画面。",
        "换成一个你亲眼看到的细节，例如'那光落在袖口的油渍上'——名词+动作，不用比喻词。",
    ),
    "机械化连接词": (
        "首先/其次/最后是说明书的语法，不是人说话的语法，读起来像播报。",
        "换成时间或场景推进：'周一他先动了价格，周三才来谈量。'",
    ),
    "句长过于均匀": (
        "这句的长度正好贴着全文平均值，全文句子都这样就成了节拍器。",
        "把其中一句砍到 6 字以内，另一句拉长到 60 字以上，节奏立刻散开。",
    ),
    "模糊归因": (
        "「有研究表明/专家指出」没有出处，是模型惯用的免责句式。",
        "写出具体来源（谁、哪年、什么报告）；写不出来就说明这个论据你也没有，删掉。",
    ),
    "过度修饰": (
        "「极其重要/前所未有」是形容词加码，不产生任何新信息。",
        "删掉形容词，换成一个可量化的后果或一个数字。",
    ),
    "段落长度均匀": (
        "每段字数接近，是模板排版的痕迹，读者翻两屏就腻。",
        "故意让一段只有一句话，另一段写八行。",
    ),
    "人味信号稀薄": (
        "这句（乃至全文）没有具体数字、人名、时间地点，读者无从验证也无从记住。",
        "补三个可核实的事实：一个数字、一个名称、一个日期。",
    ),
}


def build_top_fixes(report, top_n):
    """从命中清单里挑最严重的 N 处，给出原文片段 + 为什么 + 怎么改。

    评分依据：该句的词表命中严重度、对偶/破折号/连接词/比喻、以及句长是否贴着均值。
    片段取自**原文**（≤40 字），不是归一化后的文本。
    """
    intern = report["_internals"]
    sents = intern["sentences"]
    mean_len = intern["sentence_len_mean"]
    stopwords = intern["stopwords"]
    hit_map = {h["term"]: h for h in intern["hit_all"]}

    scored = []
    for s in sents:
        clean = s.strip()
        if len(re.sub(r"\s", "", clean)) < 8:
            continue  # 太短的句子（如小标题）不作为改写候选
        norm = to_halfwidth_lower(clean)
        tags = []
        score = 0.0
        hit_names = ""

        local_hits = []
        for h in hit_map.values():
            if h.get("regex") and h.get("compiled") is not None:
                cnt = len(h["compiled"].findall(norm))
            else:
                key = to_halfwidth_lower(h["term"])
                cnt = norm.count(key) if key else 0
            if cnt:
                local_hits.append(h)
        if local_hits:
            lvl = max(h["_lvl"] for h in local_hits)
            score += 1.2 * lvl * len(local_hits)
            top_local = sorted(local_hits, key=lambda h: -h["_lvl"])[0]
            if top_local["category"] == "模糊归因":
                tags.append("模糊归因")
            elif top_local["category"] == "过度修饰":
                tags.append("过度修饰")
            else:
                tags.append("套话命中")
            hit_names = "、".join(sorted({h["term"] for h in local_hits}, key=lambda x: -len(x))[:3])

        n_par = sum(len(re.findall(p, clean)) for p in PARALLEL_PATTERNS)
        if n_par:
            score += 3.0 * n_par
            if "对偶句式密集" not in tags:
                tags.append("对偶句式密集")

        n_dash = len(DASH_RE.findall(clean))
        if n_dash:
            score += 1.2 * min(n_dash, 3)
            tags.append("破折号密集")

        if count_metaphors(clean, stopwords):
            score += 2.0
            tags.append("比喻套路")

        if count_connectors(clean):
            score += 1.5
            tags.append("机械化连接词")

        slen = sentence_length(clean)
        if mean_len > 0 and abs(slen - mean_len) <= 0.25 * mean_len and len(sents) >= 4:
            score += 0.6
            tags.append("句长过于均匀")

        if score <= 0:
            continue
        scored.append((score, clean, tags, hit_names))

    scored.sort(key=lambda x: -x[0])

    fixes = []
    for score, sent, tags, hit_names in scored[:top_n]:
        quote = re.sub(r"\s+", "", sent)
        if len(quote) > 40:
            quote = quote[:40] + "…"
        metrics = []
        for t in tags[:3]:
            metrics.append(t)
        if not metrics:
            metrics.append("句长贴近全文均值")
        why_parts = []
        for t in metrics:
            tpl = TAG_REASONS.get(t)
            if tpl:
                if "%s" in tpl[0]:
                    why_parts.append(tpl[0] % (hit_names or "该词"))
                else:
                    why_parts.append(tpl[0])
        why = " ".join(why_parts[:2]) or "该句在多个形式指标上同时命中，属于最该动手改的位置。"
        suggest_parts = []
        for t in metrics:
            tpl = TAG_REASONS.get(t)
            if tpl:
                suggest_parts.append(tpl[1])
        if not suggest_parts:
            suggest_parts.append("把这句拆成两句，一句给事实，一句给判断，中间不要连接词。")
        fixes.append({
            "quote": quote,
            "metrics": metrics,
            "why": why,
            "suggest": " ".join(suggest_parts[:2]),
        })
    return fixes


# ---------------------------------------------------------------------------
# 报告渲染（中文可读；不使用 emoji）
# ---------------------------------------------------------------------------

RISK_LABEL = {"high": "高风险（形式特征密集）", "medium": "中风险（部分指标触线）", "low": "低风险（未触线）"}


def render_report(report):
    m = report["metrics"]
    intern = report["_internals"]
    hs = m["human_signals"]
    lines = []
    lines.append("=" * 64)
    lines.append("中文 AI 痕迹特征扫描报告  (deai_scan v%s)" % VERSION)
    lines.append("=" * 64)
    lines.append("")
    lines.append("【概览】")
    lines.append("  语体          : %s" % report["genre"])
    lines.append("  有效字符数    : %d（不含空白）" % report["chars"])
    lines.append("  中文占比      : %.0f%%%s" % (
        intern["cjk_ratio"] * 100,
        "（非中文为主，本脚本指标面向中文，结果参考价值有限）" if intern["cjk_ratio"] < 0.2 else "",
    ))
    lines.append("  句子数        : %d%s" % (
        intern["sentence_count"],
        "" if intern["rhythm_measurable"] else "（少于 3 句，节奏指标不可测，已从评分中剔除该项）",
    ))
    lines.append("  段落数        : %d%s" % (
        intern["para_count"],
        "" if intern["para_measurable"] else "（少于 3 段，段落一致性不可测，已从评分中剔除该项）",
    ))
    lines.append("  词表来源      : %s" % intern["source"] if intern.get("source") else "")
    lines.append("  词表命中总数  : %d 次（%.1f 次/千字）" % (intern["hit_total"], m["ai_word_density"]))
    lines.append("")
    lines.append("【风险等级】")
    lines.append("  特征分 ai_score : %d / 100" % report["ai_score"])
    lines.append("  判定            : %s" % RISK_LABEL[report["risk"]])
    lines.append("  本语体阈值      : high >= %d，medium >= %d（低于 medium 为 low）"
                 % (report["risk_thresholds"]["high"], report["risk_thresholds"]["medium"]))
    lines.append("")
    lines.append("【关键指标】")
    lines.append("  句长均值/标准差 : %.1f / %.1f 字" % (m["sentence_len_mean"], m["sentence_len_stdev"]))
    if intern["rhythm_measurable"]:
        lines.append("  句长变异系数 cv : %.2f  -> %s" % (
            m["sentence_len_cv"],
            "节奏太平（机器拍子）：cv < 0.45，真人写作通常 > 0.60，长短句反差不足。"
            if m["sentence_len_cv"] < CV_UNIFORM_LINE else
            "节奏正常：cv >= 0.45，句子长短有起伏。"
        ))
        lines.append("  节奏均匀度      : %.2f（1.0 = 全文句长完全一致，越高越像机器拍子）" % m["rhythm_uniformity"])
    else:
        lines.append("  句长变异系数 cv : 不可测（句数 < 3，样本不足）")
        lines.append("  节奏均匀度      : 不可测（已从评分中剔除）")
    lines.append("  比喻密度        : %.1f 次/千字  -> %s" % (
        m["metaphor_per_1k"],
        "比喻刺头：>= 7/千字，人类正常 3-6，套路化比喻（像/仿佛/宛如）用得过多。"
        if m["metaphor_per_1k"] >= METAPHOR_HEADY_LINE else
        "比喻用量在人类常见区间（3-6/千字 为正常）。"
    ))
    lines.append("  对偶/排比密度   : %.1f 次/千字" % m["parallel_per_1k"])
    lines.append("  破折号密度      : %.1f 次/千字" % m["dash_per_1k"])
    lines.append("  机械连接词密度  : %.1f 次/千字" % m["connector_per_1k"])
    lines.append("  段落长度一致度  : %.2f%s" % (
        m["para_uniformity"],
        "" if intern["para_measurable"] else "（不可测）",
    ))
    lines.append("  套话密度        : %.1f 次/千字  -> %s" % (
        m["ai_word_density"],
        "套话偏高：> 18/千字，同一批词在反复出现。" if m["ai_word_density"] > WORD_DENSITY_LINE
        else "套话量未超线（参考线 18/千字）。",
    ))
    lines.append("")
    lines.append("【分项归一化得分】（0-1，越高越像 AI；括号内为权重）")
    for item in intern["component_scores"]:
        lines.append("  %-10s %.2f  (%.2f)" % (item["metric"], item["value"],
                                               {"s_word": W_WORD, "s_rhythm": W_RHYTHM, "s_metaphor": W_METAPHOR,
                                                "s_parallel": W_PARALLEL, "s_connector": W_CONNECTOR,
                                                "s_dash": W_DASH, "s_para": W_PARA, "h_human": -W_HUMAN}.get(item["metric"], 0.0)))
    lines.append("")
    lines.append("【命中清单】Top %d" % len(m["ai_word_hits"]))
    if m["ai_word_hits"]:
        for i, h in enumerate(m["ai_word_hits"], 1):
            lines.append("  %2d. %-14s x%-3d %s" % (i, h["term"], h["count"], h["level"]))
    else:
        lines.append("  （无命中：词表里的套话一个都没出现，这是很好的信号）")
    lines.append("")
    lines.append("【最该改的 %d 句】" % len(report["top_fixes"]))
    if report["top_fixes"]:
        for i, f in enumerate(report["top_fixes"], 1):
            lines.append("  %d) 原文：%s" % (i, f["quote"]))
            lines.append("     像 AI 之处：%s" % f["why"])
            lines.append("     怎么改     ：%s" % f["suggest"])
            lines.append("")
    else:
        lines.append("  （没有需要单独点名的句子，形式层面比较干净）")
        lines.append("")
    lines.append("【人味信号缺失】")
    lines.append("  信号总密度：%.1f 处/千字（低于 %.1f 视为偏薄，25 处/千字为充足）"
                 % (intern["human_density"], HUMAN_DENSITY_LINE))
    label_map = [
        ("numbers", "具体数字"),
        ("proper_nouns", "专有名词（书名/机构名）"),
        ("dialogue_quotes", "引号对话"),
        ("colloquial", "口语标记"),
        ("first_person", "第一人称"),
        ("concrete_time_place", "具体时间/地点"),
    ]
    missing = []
    for key, name in label_map:
        v = hs[key]
        lines.append("    %-16s %d 处%s" % (name, v, "  <- 为零，建议补" if v == 0 else ""))
        if v == 0:
            missing.append(name)
    if missing:
        lines.append("  缺失清单：%s" % "、".join(missing))
        lines.append("  补什么最有效：一个可核实的数字、一个真实名称、一个具体日期或地点、一句当事人的原话。")
    else:
        lines.append("  六类信号都有出现，人味基础不错，问题主要在上面列出的形式特征。")
    lines.append("")
    lines.append("-" * 64)
    lines.append("【口径声明】本报告是**确定性文本特征统计 + 启发式评分的清单**，不是 AI 检测器。")
    lines.append("  它不能判断文本是否由 AI 生成，也不能预测任何平台会不会拦截、会不会限流。")
    lines.append("  ai_score 只是词表命中、句长分布、比喻/对偶/连接词密度、段落离散度与")
    lines.append("  人味信号数量的加权和；高分只说明形式过于整齐，低分不代表内容安全。")
    lines.append("  所有判定都是正则启发式，不做语义理解，结论只用于生成「改哪里」的清单。")
    lines.append("-" * 64)
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="deai_scan.py",
        description="中文文本「AI 痕迹」特征扫描器（纯标准库，特征统计 + 启发式评分，不是 AI 检测器）。",
        add_help=True,
    )
    parser.add_argument("path", help="待扫描的文本文件路径（UTF-8；不支持 stdin）")
    parser.add_argument("--genre", default="general",
                        choices=["general", "article", "social", "novel", "report", "academic"],
                        help="语体，决定风险阈值，默认 general")
    parser.add_argument("--json", action="store_true", help="输出机器可读 JSON（只输出 JSON，日志走 stderr）")
    parser.add_argument("--top", type=int, default=10, help="命中清单与改写建议各取前 N 条，默认 10")
    args = parser.parse_args(argv)

    if args.top < 1:
        log("[错误] --top 必须 >= 1")
        return 2

    path = Path(args.path)
    if not path.is_file():
        log("[错误] 文件不存在或不是普通文件：%s" % args.path)
        return 2
    try:
        with open(args.path, "r", encoding="utf-8", errors="replace") as f:
            text = f.read()
    except OSError as exc:
        log("[错误] 文件不可读：%s（%s）" % (args.path, exc.__class__.__name__))
        return 2

    if text.startswith("\ufeff"):
        text = text[1:]
    if "\ufffd" in text:
        log("[提示] 文本中出现替换字符，原文件可能不是 UTF-8 编码，部分字符已按占位处理。")
    if not text.strip():
        log("[提示] 文件内容为空或仅含空白，各项指标按 0 处理。")

    script_path = __file__ if "__file__" in globals() else sys.argv[0]
    terms, stopwords, source = load_wordlist(script_path)

    report = analyze(text, terms, stopwords, args.genre, args.top)
    report["_internals"]["source"] = source
    report["top_fixes"] = build_top_fixes(report, args.top)

    intern = report["_internals"]
    if intern["cjk_ratio"] < 0.2:
        log("[提示] 文本以非中文为主（中文占比 %.0f%%），本脚本指标面向中文，结果参考价值有限。"
            % (intern["cjk_ratio"] * 100))
    if not intern["rhythm_measurable"]:
        log("[提示] 句子数少于 3，节奏指标不可测，已从评分中剔除该项。")
    if intern["chars"] < 150 and intern["chars"] > 0:
        log("[提示] 文本较短（%d 字），密度类指标波动大，建议只作参考。" % intern["chars"])

    out = {k: v for k, v in report.items() if not k.startswith("_")}

    if args.json:
        sys.stdout.write(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    else:
        sys.stdout.write(render_report(report) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
