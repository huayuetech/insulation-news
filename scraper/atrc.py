# -*- coding: utf-8 -*-
"""ATRC 案件雷达 —— 直接抓澳洲贸易救济委员会（Australian Trade Remedies
Commission）的案件页与电子公共记录（EPR）文件清单。

背景：ATRC 官网 www.atrc.gov.au（301 → www.industry.gov.au）对脚本访问一律 403，
官方 RSS 同样拿不到，所以之前只能用 Google News 的 site: 检索兜底——结果只能
看到 18 份 EPR 文件中的 2 份。改走 fetcher.py 的多通道取页后，可以直接拿到
案件清单（商品、案号、涉案国、下一节点、最后更新日）与每个案件页上的完整
EPR 文件表（编号、类型、标题、日期、PDF 链接），并按“与上次的差异”只推送新增
文件，避免重复刷屏。

产出条目与主流水线同构：titleOriginal / summaryOriginal / sourceUrl /
source / sourceTier / sourceType / date / _dt，可直接进 AI 批处理。
"""
import html as html_mod
import json
import math
import os
import re
import sys
import time
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config
import fetcher

BASE = "https://www.industry.gov.au/australian-trade-remedies-commission"
CASE_LIST_URL = f"{BASE}/current-cases-and-electronic-public-record-epr"
CASE_BASE = f"{BASE}/current-cases-and-electronic-public-record-epr"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE_FILE = os.path.join(ROOT, "data", "atrc-state.json")
ALERTS_FILE = os.path.join(ROOT, "data", "case-alerts.json")

SOURCE_NAME = "Australian Trade Remedies Commission"


# ---------- 解析工具 ----------
def _text(s):
    s = re.sub(r"<[^>]+>", " ", s or "")
    s = html_mod.unescape(s)
    return re.sub(r"\s+", " ", s).strip()


def _page_text(page_html):
    page = re.sub(r"<(script|style)\b[\s\S]*?</\1>", " ", page_html, flags=re.I)
    return _text(page)


def _rows(page_html):
    """返回每个 <tr> 的单元格列表：[{'text':..., 'links':[...]}, ...]"""
    out = []
    for tr in re.findall(r"<tr[\s\S]*?</tr>", page_html, flags=re.I):
        cells = []
        for td in re.findall(r"<t[dh][\s\S]*?</t[dh]>", tr, flags=re.I):
            cells.append({
                "text": _text(td),
                "links": re.findall(r'href="([^"]+)"', td),
            })
        if cells:
            out.append(cells)
    return out


def _abs(url):
    if not url:
        return ""
    if url.startswith("http"):
        return url
    if url.startswith("/"):
        return "https://www.industry.gov.au" + url
    return url


def _parse_au_date(s):
    """ATRC 页面日期格式 dd/mm/yyyy（EPR 表）与 dd Month yyyy（案件信息表）。"""
    s = (s or "").strip()
    if not s:
        return None
    for fmt in ("%d/%m/%Y", "%d %B %Y", "%d %b %Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def parse_case_list(page_html):
    """案件清单表：商品 | 案号 | 案件类型 | 涉案国 | 下一节点 | 最后更新日 | 状态"""
    cases = []
    for cells in _rows(page_html):
        if len(cells) < 6:
            continue
        first = cells[0]["text"].lower()
        if "case number" in first or "commodity" == first:
            continue                      # 表头
        if not re.fullmatch(r"[A-Z]{0,4}\d{2,5}", cells[1]["text"].replace(" ", "")):
            continue                      # 不是案件行
        case_no = cells[1]["text"].replace(" ", "")
        link = cells[1]["links"][0] if cells[1]["links"] else ""
        cases.append({
            "caseNo": case_no,
            "commodity": cells[0]["text"],
            "caseType": cells[2]["text"],
            "country": cells[3]["text"],
            "milestone": cells[4]["text"],
            "lastUpdated": cells[5]["text"],
            "status": cells[6]["text"] if len(cells) > 6 else "",
            "url": _abs(link) or f"{CASE_BASE}/{case_no}",
        })
    return cases


def parse_epr(page_html):
    """案件页 EPR 表：EPR编号 | 文件类型 | 标题(PDF链接) | 日期"""
    docs, total_shown = [], (0, 0)
    for cells in _rows(page_html):
        texts = [c["text"] for c in cells]
        if len(cells) < 4:
            continue
        if "epr number" in texts[0].lower():
            continue
        if not re.fullmatch(r"\d+", texts[0]):
            continue
        docs.append({
            "eprNo": texts[0],
            "docType": texts[1],
            "title": texts[2],
            "url": _abs(cells[2]["links"][0]) if cells[2]["links"] else "",
            "date": texts[3],
        })
    m = re.search(r"Showing results from (\d+) to (\d+) of (\d+)", page_html, flags=re.I)
    if m:
        total_shown = (int(m.group(1)), int(m.group(3)))
    return docs, total_shown


def parse_case_context(page_html):
    """案件页正文：涉案商品描述、申请人、关键日期。"""
    txt = _page_text(page_html)
    ctx = {}
    m = re.search(r"The goods the subject of the application[^:]*:\s*(.+?)(?:Case information|Applicant)",
                  txt, flags=re.I)
    if m:
        ctx["goods"] = m.group(1).strip()[:800]
    m = re.search(r"Applicant\s+(.{3,120}?)\s+Tariff Classification", txt, flags=re.I)
    if m:
        ctx["applicant"] = m.group(1).strip()
    for label, key in (("Initiation Date", "initiation"),
                       ("Initial submissions due", "initialSubmissions"),
                       ("PAD\\*? earliest date", "pad"),
                       ("SEF\\*? no later than", "sef"),
                       ("Final recommendation due no later than", "finalRec")):
        m = re.search(label + r"\s+(\d{1,2}\s+[A-Za-z]+\s+\d{4})", txt, flags=re.I)
        if m:
            ctx[key] = m.group(1)
    m = re.search(r"Inquiry Period\s+([\d\w\s]+?to\s*[\d\w\s]+?)\s+Injury Examination", txt, flags=re.I)
    if m:
        ctx["inquiryPeriod"] = m.group(1).strip()
    ctx["milestones"] = _milestones(ctx)
    return ctx


# 案件关键节点（页面标签 → 中文标签）。顺序即时间轴顺序。
MILESTONE_LABELS = [
    ("initiation", "立案"),
    ("initialSubmissions", "初始材料递交截止"),
    ("pad", "初步肯定裁定 PAD 最早日"),
    ("sef", "事实声明 SEF 最迟日"),
    ("finalRec", "终裁建议最迟日"),
]


def _milestones(ctx):
    """把案件页日期转成 [{key,label,date}]，date 为 YYYY-MM-DD。"""
    out = []
    for key, label in MILESTONE_LABELS:
        raw = ctx.get(key)
        if not raw:
            continue
        dt = _parse_au_date(raw)
        if dt:
            out.append({"key": key, "label": label, "date": dt.strftime("%Y-%m-%d")})
    return out


# ---------- 状态 ----------
def load_state():
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"cases": {}}


def save_state(state):
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)


# ---------- 主流程 ----------
def _relevant(case):
    """商品描述命中保温/纤维类关键词，或该案件已在跟踪列表里。"""
    blob = (case["commodity"] + " " + case["caseType"]).lower()
    return any(k in blob for k in config.ATRC_RELEVANT_KEYWORDS)


def fetch_items(log=print):
    """返回 (条目列表, 统计信息)。失败时返回空列表，不影响主流水线。"""
    stats = {"cases": 0, "fetched": 0, "newDocs": 0, "newCases": 0, "channel": "", "error": ""}
    state = load_state()
    known = state.setdefault("cases", {})
    first_run = not known

    try:
        # 通道顺序统一为 直连 → jina 读者 → Wayback。
        # 直连实测（2026-12-16，本机日本出口）20/20 成功、中位 0.34 秒、内容指纹完全一致，
        # 且拿到的是服务端原始 HTML；jina 是 IP 被限时的兜底（CI 的 GitHub 出口 IP 可能被拒）。
        # 直连超时上限只给 12 秒，IP 被拦最多浪费 12 秒就切走。
        pf = fetcher.PageFetcher(order=config.ATRC_CHANNEL_ORDER, log=log)
        page, ch = pf.fetch(CASE_LIST_URL)
        stats["channel"] = ch
    except Exception as e:
        stats["error"] = str(e)
        log(f"[ATRC] 案件清单抓取失败: {e}")
        return [], stats

    cases = parse_case_list(page.decode("utf-8", "ignore"))
    stats["cases"] = len(cases)
    if not cases:
        stats["error"] = "案件清单解析为 0 条（页面结构可能已改版）"
        log(f"[ATRC] 解析异常：{stats['error']}")
        return [], stats
    log(f"[ATRC] 案件清单 {len(cases)} 条（通道 {ch}）")

    # 排序：保温相关 + 未跟踪的案件优先，其次按最后更新时间
    def priority(c):
        tracked = c["caseNo"] in known
        rel = _relevant(c)
        dt = _parse_au_date(c["lastUpdated"])
        return (0 if (rel and not tracked) else 1 if rel else 2,
                0 if tracked else 1,
                -(dt.timestamp() if dt else 0))

    # 只抓两类案件：① 商品命中保温/建材关键词的；② 已跟踪且尚未抓到节点数据的
    # （skipped 的无关案件不再重复抓，避免把 800+ 份无关 EPR 文档灌进管线）
    def _tracked(case):
        prev = known.get(case["caseNo"])
        return bool(prev) and not prev.get("skipped")

    todo = [c for c in sorted(cases, key=priority)
            if _relevant(c) or _tracked(c)][: config.ATRC_MAX_CASE_FETCH]

    items = []
    for case in todo:
        cn = case["caseNo"]
        prev = known.get(cn)
        changed = prev is None or (prev.get("lastUpdated") or "") != case["lastUpdated"]
        if prev is not None and not changed and prev.get("milestones"):
            continue                      # 案件未更新且已有节点，不必重复抓页面
        try:
            cpage, cch = pf.fetch(case["url"])
        except Exception as e:
            log(f"[ATRC] 案件 {cn} 页面抓取失败: {e}")
            continue
        time.sleep(config.ATRC_FETCH_INTERVAL)   # 礼貌间隔，避免触发频率限制
        stats["fetched"] += 1
        html_text = cpage.decode("utf-8", "ignore")
        docs, (shown_from, total) = parse_epr(html_text)
        # EPR 分页：Drupal 视图每页 100 条，长案（691 有 834 份）不翻页会漏文件
        if total > len(docs) and shown_from:
            pages = math.ceil(total / shown_from)
            for p in range(1, min(pages, config.ATRC_MAX_EPR_PAGES)):
                try:
                    ppage, _ = pf.fetch(f"{case['url']}?page={p}")
                except Exception as e:
                    log(f"[ATRC] 案件 {cn} 第 {p + 1} 页抓取失败: {e}")
                    break
                time.sleep(config.ATRC_FETCH_INTERVAL)
                pdocs, _ = parse_epr(ppage.decode("utf-8", "ignore"))
                if not pdocs:
                    break
                docs += pdocs
            if len(docs) < total:
                log(f"[ATRC] 案件 {cn} EPR 取到 {len(docs)} / 共 {total} 份（未翻满）")
        ctx = parse_case_context(html_text)
        seen_ids = set((prev or {}).get("docs") or [])
        new_docs = [d for d in docs if d["eprNo"] not in seen_ids]
        if prev is None:
            # 案件首见：历史文件可能几十上百份，只推最近几份，其余留在状态里按需比对
            new_docs = sorted(new_docs, key=lambda d: _parse_au_date(d["date"]) or datetime.min.replace(tzinfo=timezone.utc),
                               reverse=True)[: config.ATRC_FIRST_RUN_DOC_LIMIT]

        for d in new_docs:
            dt = _parse_au_date(d["date"]) or _parse_au_date(case["lastUpdated"])
            if dt is None:
                continue
            items.append({
                "titleOriginal": f"ATRC investigation {cn} — {d['docType']}: {d['title']}",
                "summaryOriginal": _context_text(case, ctx, d, html_text),
                "sourceUrl": d["url"] or f"{case['url']}#epr-{d['eprNo']}",
                "source": SOURCE_NAME,
                "sourceTier": config.ATRC_TIER,
                "sourceType": "官方源",
                "date": dt.strftime("%Y-%m-%d"),
                "_dt": dt,
                "_trusted": True,
                "_aiChars": 1400,
            })
            stats["newDocs"] += 1

        if prev is None:
            # 新案件：单独出一条立案信息（即使 EPR 已有文档也保留立案条目）
            dt = _parse_au_date(case["lastUpdated"])
            if dt:
                items.append({
                    "titleOriginal": (f"New ATRC investigation {cn}: {case['commodity']} "
                                      f"from {case['country']} ({case['caseType']})"),
                    "summaryOriginal": _context_text(case, ctx, None, html_text),
                    "sourceUrl": case["url"],
                    "source": SOURCE_NAME,
                    "sourceTier": config.ATRC_TIER,
                    "sourceType": "官方源",
                    "date": dt.strftime("%Y-%m-%d"),
                    "_dt": dt,
                    "_trusted": True,
                    "_aiChars": 1400,
                })
                stats["newCases"] += 1

        known[cn] = {
            "commodity": case["commodity"],
            "lastUpdated": case["lastUpdated"],
            "docs": [d["eprNo"] for d in docs],
            "url": case["url"],
            "milestones": ctx.get("milestones") or (prev or {}).get("milestones") or [],
            "applicant": ctx.get("applicant") or (prev or {}).get("applicant") or "",
            "goods": (ctx.get("goods") or (prev or {}).get("goods") or "")[:600],
            "country": case["country"],
            "caseType": case["caseType"],
            "skipped": not _relevant(case),
            "firstSeen": (prev or {}).get("firstSeen") or datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        }

    # 与保温无关的案件也记进状态，避免每次都当“新案件”反复请求
    for case in cases:
        if case["caseNo"] not in known and not _relevant(case):
            known[case["caseNo"]] = {
                "commodity": case["commodity"],
                "lastUpdated": case["lastUpdated"],
                "docs": [],
                "url": case["url"],
                "skipped": True,
                "firstSeen": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            }

    save_state(state)
    stats["channels"] = pf.report()
    log(f"[ATRC] 新增文件 {stats['newDocs']} 份 / 新案件 {stats['newCases']} 个"
        f"（抓取案件页 {stats['fetched']} 个，通道 {stats['channel']}）")
    return items, stats


# ---------- 案件节点倒计时提醒 ----------
def build_alerts(today=None):
    """从状态文件生成案件关键节点提醒（含倒计时）。

    只取仍在跟踪的保温相关案件（skipped 的无关案件不进提醒）。
    倒计时每次运行都重新算，案件页不必重复抓。
    """
    known = load_state().get("cases", {})
    today = today or datetime.now(timezone.utc).date()
    alerts = []
    for cn, c in known.items():
        if c.get("skipped"):
            continue
        # 只保留与保温/建材相关的案件（无关案件只记状态、不进提醒）
        if not _relevant({"commodity": c.get("commodity", ""), "caseType": c.get("caseType", "")}):
            continue
        ms = c.get("milestones") or []
        if not ms:
            continue
        items = []
        for m in ms:
            try:
                d = datetime.strptime(m["date"], "%Y-%m-%d").date()
            except ValueError:
                continue
            left = (d - today).days
            items.append({
                "key": m["key"], "label": m["label"], "date": m["date"],
                "daysLeft": left,
                "state": "done" if left < 0 else ("today" if left == 0 else "upcoming"),
            })
        if not items:
            continue
        nxt = next((i for i in items if i["daysLeft"] >= 0), None)
        alerts.append({
            "caseNo": cn,
            "commodity": c.get("commodity", ""),
            "country": c.get("country", ""),
            "caseType": c.get("caseType", ""),
            "caseUrl": c.get("url", ""),
            "applicant": c.get("applicant", ""),
            "goods": c.get("goods", ""),
            "lastUpdated": c.get("lastUpdated", ""),
            "milestones": items,
            "next": nxt,
            "allPassed": nxt is None,
        })
    alerts.sort(key=lambda a: (a["next"]["daysLeft"] if a["next"] else 9999, a["caseNo"]))
    return alerts


def write_alerts(path=None, log=print):
    """写 data/case-alerts.json。抓取异常导致提醒为空时保留原文件，不清空。"""
    path = path or ALERTS_FILE
    alerts = build_alerts()
    if not alerts and os.path.exists(path):
        log("[ATRC] 案件提醒为空（抓取异常），保留原文件")
        return None
    payload = {
        "updatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "alerts": alerts,
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    log(f"[ATRC] 案件节点提醒已写入 {os.path.basename(path)}：{len(alerts)} 个案件")
    return payload


def _context_text(case, ctx, doc, page_html):
    """给 AI 的背景说明：让模型知道这是什么、涉及什么产品、时间节点如何。"""
    parts = [
        f"Official document from the Australian Trade Remedies Commission (ATRC) "
        f"electronic public record (EPR) for investigation {case['caseNo']}: "
        f"{case['commodity']} from {case['country']} ({case['caseType']}).",
    ]
    if ctx.get("applicant"):
        parts.append(f"Applicant: {ctx['applicant']}.")
    if ctx.get("goods"):
        parts.append(f"Goods description: {ctx['goods']}")
    dates = []
    for label, key in (("initiated", "initiation"), ("initial submissions due", "initialSubmissions"),
                       ("earliest preliminary affirmative determination", "pad"),
                       ("SEF", "sef"), ("final recommendation due", "finalRec")):
        if ctx.get(key):
            dates.append(f"{label} {ctx[key]}")
    if dates:
        parts.append("Key dates: " + "; ".join(dates) + ".")
    if doc:
        parts.append(f"Document type: {doc['docType']}. Document title: {doc['title']}. "
                     f"EPR number {doc['eprNo']}, dated {doc['date']}.")
        if doc.get("url"):
            parts.append(f"Document PDF: {doc['url']}")
    parts.append(f"Case page: {case['url']}")
    parts.append("This is an official government record of a trade remedy case; "
                 "state only what the document and case page show, do not infer "
                 "duty rates or outcomes that are not written there.")
    return " ".join(parts)


if __name__ == "__main__":
    items, stats = fetch_items()
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    for it in items:
        print("-", it["date"], it["titleOriginal"][:120])
        print("   ", it["sourceUrl"])
