# -*- coding: utf-8 -*-
"""
Insulation News 抓取管线（零第三方依赖，Python 3.9+ 标准库实现）

流程：RSS抓取 → 关键词预筛 → AI批量处理（翻译/分类/国别/评分维度）
      → 代码计算最终分与精选 → 标题去重 → 合并历史 → 输出 news.json
      → 生成日报 → 重新打包 bundle.js

环境变量（或 scraper/.env）：AIHUBMIX_API_KEY / AIHUBMIX_BASE_URL / AI_MODEL
"""
import html
import json
import os
import re
import sys
import hashlib
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config
import fetcher

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")

# ---------- 环境 ----------
def load_env():
    env_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if os.path.exists(env_file):
        for line in open(env_file, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k, v)

load_env()
API_KEY = os.environ.get("AIHUBMIX_API_KEY", "")
BASE_URL = os.environ.get("AIHUBMIX_BASE_URL", "https://api.aihubmix.com/v1")
MODEL = os.environ.get("AI_MODEL", "deepseek-v4-flash")
NOW = datetime.now(timezone.utc)
TAIPEI = timezone(timedelta(hours=8))

# 本次运行的采集健康状况，写入日报供读者判断覆盖是否完整
HEALTH = {"sources": 0, "failed": [], "aiBatches": 0, "aiFailed": 0}

# ---------- RSS 抓取 ----------
def http_get(url, timeout=30):
    """取网页/RSS。

    原来这里用 "…InsulationNewsBot/1.0" 作 UA，带 Bot 字样会被不少政府站与
    WAF 直接 403；现统一走 fetcher 的浏览器头通道（并支持 gzip 解码）。
    """
    return fetcher.fetch_direct(url, timeout=timeout, extra_headers={
        "Accept": "application/rss+xml, application/xml, text/xml, */*;q=0.8",
    })

def text_of(el, *tags):
    for tag in tags:
        node = el.find(tag)
        if node is not None and node.text:
            return node.text.strip()
    return ""

def strip_html(s):
    s = re.sub(r"<[^>]+>", " ", s or "")
    s = re.sub(r"&[a-zA-Z#0-9]+;", " ", s)
    return re.sub(r"\s+", " ", s).strip()

# 部分源不按 RFC822 写日期，逐一尝试；无时区信息时按 tz_hours 解释
DATE_FORMATS = ("%d/%m/%Y %H:%M:%S", "%d %b %Y", "%d %B %Y", "%B %d, %Y", "%d/%m/%Y")

def parse_date(s, tz_hours=0):
    """解析失败返回 None（不拿抓取时间冒充发布日期）"""
    s = (s or "").strip()
    dt = None
    try:
        dt = parsedate_to_datetime(s)
    except Exception:
        try:
            dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        except ValueError:
            for fmt in DATE_FORMATS:
                try:
                    dt = datetime.strptime(s, fmt)
                    break
                except ValueError:
                    pass
    if dt is not None and dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone(timedelta(hours=tz_hours)))
    return dt

def parse_html_list(html_bytes, src):
    """解析无 RSS 的新闻列表页：item_re 需含命名组 link/title/date，可选 desc。
    返回 (保留的条目, 页面解析出的总条数)；keep_re 只留标题或链接匹配的条目"""
    items, seen, parsed = [], set(), 0
    page = html_bytes.decode("utf-8", "ignore")
    clean = lambda x: strip_html(html.unescape(html.unescape(x or "")))
    for m in re.finditer(src["item_re"], page):
        g = m.groupdict()
        link = urllib.parse.urljoin(src["url"], html.unescape(g["link"]))
        title, dt = clean(g["title"]), parse_date(g["date"])
        if not title or dt is None or link in seen:
            continue
        seen.add(link)
        parsed += 1
        if src.get("keep_re") and not re.search(src["keep_re"], title + " " + link, re.I):
            continue
        items.append({
            "titleOriginal": title,
            "summaryOriginal": clean(g.get("desc"))[:600],
            "sourceUrl": link,
            "source": src["name"],
            "sourceTier": src["tier"],
            "sourceType": src["sourceType"],
            "date": dt.astimezone(timezone.utc).strftime("%Y-%m-%d"),
            "_dt": dt,
            "_fetchBody": src.get("fetch_body", False),
        })
    return items, parsed

def extract_body(html_bytes, limit=1500):
    """取正文段落开头，供标题信息不足的官方源（如 "CEO Update"）交给 AI 判断"""
    page = html_bytes.decode("utf-8", "ignore")
    m = re.search(r"<main[\s\S]*?</main>", page)
    page = re.sub(r"<(script|style|nav|form|header|footer)\b[\s\S]*?</\1>", " ", m.group(0) if m else page)
    paras = [strip_html(html.unescape(p)) for p in re.findall(r"<p\b[^>]*>([\s\S]*?)</p>", page)]
    return " ".join(p for p in paras if len(p) > 40 and "Skip to main content" not in p)[:limit]

def fill_bodies(items):
    """只对通过预筛的条目补抓正文；失败时保留原条目，仅凭标题处理"""
    for it in items:
        if not it.get("_fetchBody"):
            continue
        try:
            body = extract_body(http_get(it["sourceUrl"]))
        except Exception as e:
            print(f"[正文抓取失败] {it['source']}: {e}")
            continue
        if body:
            it["summaryOriginal"] = body
            it["_aiChars"] = len(body)

_XML_ENTITIES = {b"amp", b"lt", b"gt", b"quot", b"apos"}

def parse_xml(xml_bytes):
    """先严格解析；失败则修复两类常见瑕疵再试：XML 声明前有空白、混入 &nbsp; 等 HTML 实体"""
    try:
        return ET.fromstring(xml_bytes)
    except ET.ParseError:
        def to_char_ref(m):
            char = html.unescape(m.group(0).decode("ascii"))
            if m.group(1) in _XML_ENTITIES or char.startswith("&"):
                return m.group(0)
            return "".join(f"&#{ord(c)};" for c in char).encode("ascii")
        return ET.fromstring(re.sub(rb"&([A-Za-z][A-Za-z0-9]*);", to_char_ref, xml_bytes.lstrip()))

def parse_rss(xml_bytes, source_name, tier, source_type, tz_hours=0):
    items, undated = [], 0
    try:
        root = parse_xml(xml_bytes)
    except ET.ParseError:
        print(f"[抓取异常] {source_name}: 返回内容不是有效 RSS")
        return items
    for item in root.iter("item"):
        title = text_of(item, "title")
        link = text_of(item, "link")
        desc = strip_html(text_of(item, "description"))[:600]
        pub = text_of(item, "pubDate")
        if not title or not link:
            continue
        dt = parse_date(pub, tz_hours)
        if dt is None:
            undated += 1
            continue
        items.append({
            "titleOriginal": title,
            "summaryOriginal": desc,
            "sourceUrl": link,
            "source": source_name,
            "sourceTier": tier,
            "sourceType": source_type,
            "date": dt.astimezone(timezone.utc).strftime("%Y-%m-%d"),
            "_dt": dt,
        })
    if undated:
        print(f"[抓取异常] {source_name}: {undated} 条日期无法识别，已跳过")
    return items

def apply_query_options(item, opt):
    """关键词组的组级设置：限定到某个官方站时，用固定来源/等级，并把检索背景告诉 AI"""
    if not opt:
        return
    item["_trusted"] = opt.get("trusted", False)
    item["source"] = opt.get("source", item["source"])
    item["sourceTier"] = opt.get("tier", item["sourceTier"])
    item["sourceType"] = opt.get("sourceType", item["sourceType"])
    if item["titleOriginal"].lower() == "untitled":
        # PDF 无标题：原文标题加日期避免彼此误判重复；中文用固定文案，不让 AI 猜内容
        item["titleOriginal"] = f"{item['source']} document, title unavailable ({item['date']})"
        if opt.get("untitled"):
            item["_fixed"] = dict(opt["untitled"])
    if opt.get("context"):
        item["summaryOriginal"] = opt["context"]
        item["_aiChars"] = len(opt["context"])

def fetch_all():
    raw = []
    HEALTH["sources"] = len(config.RSS_SOURCES) + len(config.HTML_SOURCES) + len(config.GOOGLE_NEWS_QUERIES) + 1
    for src in config.RSS_SOURCES:
        try:
            data = http_get(src["url"])
            got = parse_rss(data, src["name"], src["tier"], src["sourceType"],
                            src.get("tz", 0))
            for g in got:
                g["_trusted"] = src["trusted"]
            print(f"[抓取] {src['name']}: {len(got)} 条")
            if not got:
                HEALTH["failed"].append(src["name"])
            raw += got
        except Exception as e:
            print(f"[抓取失败] {src['name']}: {e}")
            HEALTH["failed"].append(src["name"])
    for src in config.HTML_SOURCES:
        try:
            got, parsed = parse_html_list(http_get(src["url"]), src)
            for g in got:
                g["_trusted"] = src["trusted"]
            # 页面改版时正则会失配，解析 0 条即视为异常（被 keep_re 滤掉的不算异常）
            print(f"[{'抓取' if parsed else '抓取异常'}] {src['name']}（网页）: {len(got)} 条")
            if not parsed:
                HEALTH["failed"].append(src["name"])
            raw += got
        except Exception as e:
            print(f"[抓取失败] {src['name']}: {e}")
            HEALTH["failed"].append(src["name"])
    for lang, q, *rest in config.GOOGLE_NEWS_QUERIES:
        opt = rest[0] if rest else {}
        url = config.GOOGLE_NEWS_URL.format(
            q=urllib.parse.quote(f"{q} when:{opt.get('window', config.GOOGLE_NEWS_WINDOW)}"),
            loc=config.GOOGLE_NEWS_LOCALES[lang])
        try:
            data = http_get(url)
            got = parse_rss(data, "Google News", "T3", "市场观察")
            for g in got:
                g["_trusted"] = False
                # Google News 标题尾部带 " - 媒体名"，提取真实来源
                m = re.search(r"\s+-\s+([^-]+)$", g["titleOriginal"])
                if m:
                    g["source"] = m.group(1).strip()
                    g["titleOriginal"] = g["titleOriginal"][: m.start()].strip()
                apply_query_options(g, opt)
            print(f"[抓取] Google News [{q[:30]}...]: {len(got)} 条")
            raw += got
        except Exception as e:
            print(f"[抓取失败] Google News: {e}")
            HEALTH["failed"].append(f"Google News: {q[:40]}")
    # ATRC 案件雷达：官网对程序访问一律 403，走 fetcher 多通道（直连→jina→Wayback）
    try:
        import atrc
        got, stats = atrc.fetch_items()
        raw += got
        if stats.get("error") and not got:
            HEALTH["failed"].append("ATRC: " + str(stats["error"])[:60])
    except Exception as e:
        print(f"[ATRC 抓取失败] {e}")
        HEALTH["failed"].append("ATRC")
    return raw

# ---------- 预筛与去重 ----------
def is_blocked(item):
    """付费市场研究报告软文屏蔽：按来源名或标题模板命中即丢弃。"""
    src = (item.get("source") or "").lower()
    if any(b in src for b in config.BLOCKED_SOURCES):
        return True
    title = (item.get("titleOriginal") or "").lower()
    if any(p in title for p in config.BLOCKED_TITLE_PATTERNS):
        return True
    return False

# 5 字母以内的英文词按整词匹配，避免 bec→because、EPS→steps 这类误中
_KEYWORD_RE = re.compile("|".join(
    rf"\b{re.escape(k.lower())}\b" if k.isascii() and len(k) <= 5 else re.escape(k.lower())
    for k in config.RELEVANCE_KEYWORDS))

def keyword_relevant(item):
    return bool(_KEYWORD_RE.search((item["titleOriginal"] + " " + item["summaryOriginal"]).lower()))

def norm_title(t):
    # 保留所有语言的文字，否则泰语/阿拉伯语标题会被清空而互相误判重复
    return re.sub(r"[\W_]+", "", t.lower())

def jaccard(a, b):
    sa, sb = set(a.lower().split()), set(b.lower().split())
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)

def prefilter(raw, existing_urls, existing_titles):
    seen_urls, seen_norm = set(), set()
    out = []
    cutoff = NOW - timedelta(days=config.KEEP_DAYS)
    for it in sorted(raw, key=lambda x: x["_dt"], reverse=True):
        if it["_dt"] < cutoff:
            continue
        if it["sourceUrl"] in existing_urls or it["sourceUrl"] in seen_urls:
            continue
        nt = norm_title(it["titleOriginal"])
        if nt in seen_norm or nt in existing_titles:
            continue
        if is_blocked(it):           # 付费报告软文，直接丢弃（即便 trusted 源也屏蔽）
            continue
        if not it["_trusted"] and not keyword_relevant(it):
            continue
        # 与本批已收条目做标题相似度去重
        if any(jaccard(it["titleOriginal"], o["titleOriginal"]) >= 0.6 for o in out):
            continue
        seen_urls.add(it["sourceUrl"])
        seen_norm.add(nt)
        out.append(it)
        if len(out) >= config.MAX_ITEMS_PER_RUN:
            break
    return out

# ---------- AI 处理 ----------
AI_PROMPT = """你是建筑保温材料行业的资讯分析师，服务于一家中国保温材料出口企业（主营玻璃棉、岩棉等，面向全球B2B市场）。
对下面每条外文资讯输出 JSON 对象，所有条目组成 JSON 数组，不要输出任何其他文字。

每个对象的字段：
- idx: 条目序号（与输入一致）
- relevant: 是否与建筑/工业保温材料行业相关（true/false）。如果 false，其余字段可省略。
- title: 中文标题（信达雅，保留关键数字与标准号）
- summary: 一句话中文摘要（60字内，突出对中国保温材料出口商的意义）
- category: 从以下选一："标准政策","产品与材料","市场价格","工程应用","企业展会","技术观点"
- country: ISO两位国家码（如 SA/AE/VN/US/DE）；欧盟整体用 "EU"；无法判断用 "GLOBAL"
- materials: 涉及的材料中文标签数组（如 ["玻璃棉","岩棉"]），最多3个，没有则 []
- impact: 对华跃业务的影响 "high"/"medium"/"low"
- impactNote: 一句话影响说明（30字内），low 可省略
- topic: 一句话内容选题建议（30字内）
- relevance: 行业相关度 0-30 整数
- businessValue: 业务价值 0-15 整数（政策强制变化、大额采购信号给高分）
- marketImpact: 市场影响力 0-12 整数
- substance: 内容实质性，从 "high"/"medium"/"low" 选一（这是判断"有没有真实新闻价值"，与"是否相关"无关，务必严格）：
  · high = 真实新闻事件：政策/标准变更、具体项目/订单/合资/收购、含具体参数或日期的新品发布、含真实数字的市场数据
  · medium = 有实质的行业动态或分析，含部分新信息或**真实数据**（如含真实统计数字的市场分析）
  · low = 没有真实新闻价值的内容，必须判 low：营销软文/产品推广、AI生成或SEO常青科普（"什么是X"、安装指南、产品好处罗列）、PR通稿、无新意的转述拼凑、**不含真实数据的泛泛市场展望/预测**（如"某国市场预计增长"但无具体数字）；出现"created with AI"、"not investment advice"等字样的基本都是 low

输入条目：
{items}"""

def ai_chat(prompt, max_retries=2):
    body = json.dumps({
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2,
    }).encode()
    req = urllib.request.Request(
        BASE_URL + "/chat/completions", data=body,
        headers={"Authorization": "Bearer " + API_KEY, "Content-Type": "application/json"},
    )
    for attempt in range(max_retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                resp = json.load(r)
            return resp["choices"][0]["message"]["content"]
        except Exception as e:
            if attempt == max_retries:
                raise
            print(f"  [AI重试 {attempt+1}] {e}")

def parse_json_array(text):
    m = re.search(r"\[[\s\S]*\]", text)
    if not m:
        return []
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return []

def ai_process(items):
    results = {}
    for start in range(0, len(items), config.AI_BATCH_SIZE):
        batch = items[start : start + config.AI_BATCH_SIZE]
        lines = []
        for i, it in enumerate(batch):
            lines.append(f"{i}. [{it['source']}] {it['titleOriginal']}\n   {it['summaryOriginal'][:it.get('_aiChars', 300)]}")
        prompt = AI_PROMPT.replace("{items}", "\n".join(lines))
        print(f"[AI] 处理第 {start+1}-{start+len(batch)} 条...")
        HEALTH["aiBatches"] += 1
        try:
            content = ai_chat(prompt)
        except Exception as e:
            print(f"  [AI失败，跳过本批] {e}")
            HEALTH["aiFailed"] += 1
            continue
        parsed = parse_json_array(content)
        if not parsed:
            print("  [AI失败，跳过本批] 返回内容无法解析")
            HEALTH["aiFailed"] += 1
        for obj in parsed:
            idx = obj.get("idx")
            if isinstance(idx, int) and 0 <= idx < len(batch):
                results[start + idx] = obj
    return results

# ---------- 评分与组装 ----------
def timeliness_score(date_str):
    try:
        d = datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    except ValueError:
        return 6
    days = (NOW - d).days
    if days <= 0: return 20
    if days <= 2: return 18
    if days <= 4: return 14
    if days <= 7: return 10
    return 6

def load_regions():
    with open(os.path.join(DATA_DIR, "countries.json"), encoding="utf-8") as f:
        cdata = json.load(f)
    code2region = {}
    for region in cdata["regions"]:
        for c in region["countries"]:
            code2region[c["code"]] = region["name"]
    return code2region

def assemble(items, ai_results, code2region):
    out = []
    for i, it in enumerate(items):
        ai = ai_results.get(i)
        if not ai or not ai.get("relevant"):
            continue
        rel = max(0, min(30, int(ai.get("relevance", 15))))
        bus = max(0, min(15, int(ai.get("businessValue", 7))))
        mkt = max(0, min(12, int(ai.get("marketImpact", 5))))
        auth = config.TIER_AUTHORITY.get(it["sourceTier"], 10)
        tim = timeliness_score(it["date"])
        raw = rel + bus + mkt + auth + tim
        substance = ai.get("substance") if ai.get("substance") in config.SUBSTANCE_MULTIPLIER else "medium"
        score = round(raw * config.SUBSTANCE_MULTIPLIER[substance])
        featured = score >= config.FEATURED_THRESHOLD and substance not in config.SUBSTANCE_FEATURED_BLOCK
        country = (ai.get("country") or "GLOBAL").upper()
        uid = hashlib.md5(it["sourceUrl"].encode()).hexdigest()[:8]
        out.append({
            "id": f"{it['date'].replace('-','')}-{uid}",
            "title": ai.get("title") or it["titleOriginal"],
            "titleOriginal": it["titleOriginal"],
            "summary": ai.get("summary") or it["summaryOriginal"][:120],
            "category": ai.get("category") if ai.get("category") in config.CATEGORIES else "技术观点",
            "materials": (ai.get("materials") or [])[:3],
            "applications": [],
            "country": country,
            "region": code2region.get(country, "全球"),
            "source": it["source"],
            "sourceUrl": it["sourceUrl"],
            "sourceTier": it["sourceTier"],
            "sourceType": it["sourceType"],
            "date": it["date"],
            "firstSeen": NOW.astimezone(TAIPEI).isoformat(timespec="seconds"),
            "score": score,
            "substance": substance,
            "featured": featured,
            "impact": ai.get("impact") if ai.get("impact") in ("high", "medium", "low") else "low",
            "impactNote": ai.get("impactNote", ""),
            "dimensions": {"relevance": rel, "authority": auth, "timeliness": tim,
                           "businessValue": bus, "marketImpact": mkt},
            "eventCluster": None,
            "isMainEvent": True,
            "relatedIds": [],
            "topic": ai.get("topic", ""),
        })
        out[-1].update(it.get("_fixed", {}))
    return out

# ---------- 输出 ----------
REPORTS_DIR = os.path.join(DATA_DIR, "daily-reports")

def load_issues(reports_dir):
    """读取全部已出日报，{日期: 日报}。日报文件本身就是"已刊登"台账。"""
    issues = {}
    if os.path.isdir(reports_dir):
        for fn in os.listdir(reports_dir):
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.json", fn):
                with open(os.path.join(reports_dir, fn), encoding="utf-8") as f:
                    issues[fn[:-5]] = json.load(f)
    return issues

def same_event(a, b):
    """疑似同一事件：国别相容，且原文标题词重合度 >= 0.5"""
    if a["country"] != b["country"] and "GLOBAL" not in (a["country"], b["country"]):
        return False
    return jaccard(a.get("titleOriginal", ""), b.get("titleOriginal", "")) >= 0.5

def generate_daily(all_items, health, now, reports_dir):
    """每个台北日期出一期，只收从未刊登过的精选资讯。返回新出的日报，未出刊返回 None。
    - 当天 DAILY_ISSUE_HOUR 点后的首次运行出刊，重跑不改写；之后入库的进下一期
    - 采集或 AI 全部失败时写 status=failed 占位，当天后续运行成功可补出
    - 每版块最多 DAILY_SECTION_MAX 条，超出的顺延到下一期"""
    local = now.astimezone(TAIPEI)
    date_str = local.strftime("%Y-%m-%d")
    issues = load_issues(reports_dir)
    if date_str in issues and issues[date_str].get("status") != "failed":
        print(f"[日报] {date_str} 已出刊，不改写")
        return None
    if local.hour < config.DAILY_ISSUE_HOUR:
        print(f"[日报] 未到出刊时间（台北时间 {config.DAILY_ISSUE_HOUR} 点）")
        return None

    reported = {}   # 资讯 id -> 刊登日期
    for d, rep in issues.items():
        for sec in rep["sections"]:
            for row in sec["items"]:
                for rid in [row["id"]] + [r["id"] for r in row.get("related", [])]:
                    reported[rid] = min(d, reported.get(rid, d))

    all_failed = (len(health["failed"]) >= health["sources"] or
                  (health["aiBatches"] and health["aiFailed"] >= health["aiBatches"]))
    sections = []
    if not all_failed:
        published = [i for i in all_items if i["id"] in reported]
        fresh = sorted([i for i in all_items if i["featured"] and i["id"] not in reported],
                       key=lambda x: x["score"], reverse=True)
        events = []     # [(主报道, [同事件其他报道])]
        for it in fresh:
            group = next((g for g in events if same_event(g[0], it)), None)
            if group:
                group[1].append(it)
            else:
                events.append((it, []))
        for sec in config.DAILY_SECTIONS:
            rows = []
            for it, related in [e for e in events if e[0]["category"] == sec["category"]][:config.DAILY_SECTION_MAX]:
                row = {k: it.get(k, "") for k in ("id", "title", "summary", "country", "source", "sourceUrl",
                                                  "sourceTier", "date", "impact", "impactNote")}
                if related:
                    row["related"] = [{k: r[k] for k in ("id", "title", "source", "sourceUrl")} for r in related]
                prev = next((p for p in published if same_event(p, it)), None)
                if prev:    # 可能是新进展也可能是转载，保留并标明，由读者判断
                    row["followUpOf"] = {"title": prev["title"], "issue": reported[prev["id"]]}
                rows.append(row)
            if rows:
                sections.append({"title": sec["title"], "icon": sec["icon"], "items": rows})

    report = {
        "date": date_str,
        "generatedAt": local.isoformat(timespec="seconds"),
        "status": "failed" if all_failed else "ok" if sections else "empty",
        "failedSources": health["failed"],
        "aiIncomplete": health["aiFailed"] > 0,
        "sections": sections,
    }
    os.makedirs(reports_dir, exist_ok=True)
    with open(os.path.join(reports_dir, f"{date_str}.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    return report

def write_daily_index(reports_dir):
    """汇总最近若干期供网页读取。无 status 的是旧格式日报（逐日重复），不展示但保留原文件。"""
    issues = load_issues(reports_dir)
    recent = [issues[d] for d in sorted(issues, reverse=True) if "status" in issues[d]][:config.DAILY_INDEX_SIZE]
    with open(os.path.join(DATA_DIR, "daily.json"), "w", encoding="utf-8") as f:
        json.dump({"issues": recent}, f, ensure_ascii=False, indent=2)
    return recent


def load_case_alerts():
    """读取案件节点提醒（ATRC 关键节点倒计时），供网页与离线包使用。"""
    path = os.path.join(DATA_DIR, "case-alerts.json")
    if not os.path.exists(path):
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

def regenerate_bundle(news, issues, alerts=None):
    with open(os.path.join(DATA_DIR, "countries.json"), encoding="utf-8") as f:
        countries = f.read().strip()
    with open(os.path.join(DATA_DIR, "bundle.js"), "w", encoding="utf-8") as f:
        f.write("// 自动生成：news.json + countries.json + 日报 + 案件提醒 的离线打包\n")
        f.write("window.__INSULATION_DATA__ = {\n")
        f.write("news: " + json.dumps(news, ensure_ascii=False) + ",\n")
        f.write("countries: " + countries + ",\n")
        f.write("daily: " + json.dumps({"issues": issues}, ensure_ascii=False) + ",\n")
        f.write("alerts: " + json.dumps(alerts or {}, ensure_ascii=False) + "\n};\n")

def main():
    if not API_KEY:
        print("错误：未配置 AIHUBMIX_API_KEY")
        sys.exit(1)

    news_path = os.path.join(DATA_DIR, "news.json")
    with open(news_path, encoding="utf-8") as f:
        old = json.load(f)
    # 仅保留真实抓取的历史（id 含8位哈希后缀）；首次运行时丢弃模拟数据
    history = [i for i in old.get("items", []) if re.search(r"-[0-9a-f]{8}$", i.get("id", ""))]
    existing_urls = {i["sourceUrl"] for i in history}
    existing_titles = {norm_title(i.get("titleOriginal") or i["title"]) for i in history}

    print("=== 第1步 抓取 ===")
    raw = fetch_all()
    print(f"原始合计: {len(raw)} 条")

    # 案件关键节点倒计时提醒：与日报出刊无关，抓完即写（倒计时每天要重算）
    try:
        import atrc
        atrc.write_alerts()
    except Exception as e:
        print(f"[ATRC 提醒生成失败] {e}")

    print("=== 第2步 预筛+去重 ===")
    fresh = prefilter(raw, existing_urls, existing_titles)
    print(f"送AI处理: {len(fresh)} 条")
    fill_bodies(fresh)

    print("=== 第3步 AI 处理 ===")
    ai_results = ai_process(fresh)
    print(f"AI判定相关: {sum(1 for v in ai_results.values() if v.get('relevant'))} 条")

    print("=== 第4步 评分组装 ===")
    code2region = load_regions()
    new_items = assemble(fresh, ai_results, code2region)

    print("=== 第4.5步 网页变化哨兵 ===")
    watch_alerts = []
    watch_sources = getattr(config, "WATCH_SOURCES", [])
    enabled_watch_sources = [s for s in watch_sources if s.get("enabled") is not False]
    if enabled_watch_sources:
        from watcher import run_watchers
        watch_alerts = run_watchers(enabled_watch_sources, os.path.join(DATA_DIR, "watch-state.json"), now=NOW)
        for a in watch_alerts:
            a["region"] = code2region.get(a["country"], "全球")
        # 哨兵仅在页面哈希变化时产出，天然不重复（无需再按 url 去重，
        # 否则同一页面的二次真实变动会被误压制）
        print(f"哨兵新增提醒: {len(watch_alerts)} 条")

    # 合并历史，按日期+分数排序，丢弃超期
    cutoff = (NOW - timedelta(days=config.KEEP_DAYS)).strftime("%Y-%m-%d")
    merged = watch_alerts + new_items + [i for i in history if i["date"] >= cutoff]
    merged.sort(key=lambda x: (x["date"], x["score"]), reverse=True)

    news = {
        "lastUpdated": NOW.astimezone().isoformat(),
        "dailyDate": NOW.astimezone(TAIPEI).strftime("%Y-%m-%d"),
        "totalSources": len(config.RSS_SOURCES) + len(config.HTML_SOURCES) + len(config.GOOGLE_NEWS_QUERIES) + len(enabled_watch_sources),
        "items": merged,
    }
    with open(news_path, "w", encoding="utf-8") as f:
        json.dump(news, f, ensure_ascii=False, indent=2)

    print("=== 第5步 日报+打包 ===")
    daily = generate_daily(merged, HEALTH, NOW, REPORTS_DIR)
    regenerate_bundle(news, write_daily_index(REPORTS_DIR), load_case_alerts())

    featured = sum(1 for i in merged if i["featured"])
    print(f"完成：新增 {len(new_items)} 条 | 库内共 {len(merged)} 条 | 精选 {featured} 条")
    if daily:
        print(f"[日报] {daily['date']} 出刊：{sum(len(s['items']) for s in daily['sections'])} 条（{daily['status']}）")
    if HEALTH["failed"]:
        print(f"[来源异常] {len(HEALTH['failed'])}/{HEALTH['sources']}: " + "、".join(HEALTH["failed"]))

if __name__ == "__main__":
    main()
