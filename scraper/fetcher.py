# -*- coding: utf-8 -*-
"""多通道取页：目标站对程序访问返回 403 / 超时时的绕行方案。

背景：澳洲 ATRC（Australian Trade Remedies Commission，官网 www.atrc.gov.au，
301 跳到 www.industry.gov.au）对脚本访问一律拒绝，直接 curl 拿不到正文。
实测三种通道：

  1. 直连      —— 带完整浏览器头的 urllib 请求；403 / 超时即失败
  2. jina 读者 —— https://r.jina.ai/<目标URL>，服务端用真实浏览器抓取；
                   加 X-Return-Format: html 返回原始 HTML（已实测 723 案件页
                   能完整拿到 EPR 文件表）。免费额度约 20 次/分钟，配 key 更高。
  3. Wayback   —— https://web.archive.org/web/2id_/<目标URL> 取最近快照，
                   有延迟但稳定，且网页归档通常不带 403 拦截。

返回 (内容字节, 实际生效的通道名)，全部失败则抛异常。
"""
import gzip
import io
import os
import re
import time
import urllib.error
import urllib.request
import zlib

BROWSER_UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")

BROWSER_HEADERS = {
    "User-Agent": BROWSER_UA,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "en-AU,en;q=0.9,zh-CN;q=0.8",
    "Accept-Encoding": "gzip, deflate",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
    "Upgrade-Insecure-Requests": "1",
    "Connection": "close",
}

JINA_READER = "https://r.jina.ai/"
WAYBACK = "https://web.archive.org/web/2id_/"


def _decompress(raw, encoding):
    enc = (encoding or "").lower()
    try:
        if "gzip" in enc:
            return gzip.GzipFile(fileobj=io.BytesIO(raw)).read()
        if "deflate" in enc:
            try:
                return zlib.decompress(raw)
            except zlib.error:
                return zlib.decompress(raw, -zlib.MAX_WBITS)
    except Exception:
        return raw
    return raw


def _read(resp):
    raw = resp.read()
    return _decompress(raw, resp.headers.get("Content-Encoding"))


def _request(url, headers, timeout):
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return _read(r)


def fetch_direct(url, timeout=30, referer=None, extra_headers=None):
    """通道 1：直连。403/超时抛异常。"""
    headers = dict(BROWSER_HEADERS)
    if referer:
        headers["Referer"] = referer
    if extra_headers:
        headers.update(extra_headers)
    return _request(url, headers, timeout)


def fetch_jina(url, timeout=60, api_key=None):
    """通道 2：jina 读者服务，返回原始 HTML。"""
    headers = {"X-Return-Format": "html", "Accept": "text/html"}
    key = api_key or os.environ.get("JINA_API_KEY", "")
    if key:
        headers["Authorization"] = f"Bearer {key}"
    body = _request(JINA_READER + url, headers, timeout)
    # jina 偶尔在 HTML 前加一行元信息（Title:/URL Source:），去掉再交解析器
    text = body.decode("utf-8", "ignore")
    if "<html" not in text[:400].lower():
        idx = text.lower().find("<html")
        if idx > 0:
            text = text[idx:]
    return text.encode("utf-8")


def fetch_wayback(url, timeout=60):
    """通道 3：Wayback 最近快照（id_ 取原始内容，不带归档工具条）。"""
    return _request(WAYBACK + url, {"User-Agent": BROWSER_UA}, timeout)


def fetch_page(url, order=("direct", "jina", "wayback"), timeout=40, referer=None,
               log=print):
    """按顺序尝试各通道，返回 (内容, 通道名)。"""
    errors = []
    for ch in order:
        try:
            if ch == "direct":
                return fetch_direct(url, timeout=timeout, referer=referer), ch
            if ch == "jina":
                return fetch_jina(url, timeout=timeout + 20), ch
            if ch == "wayback":
                return fetch_wayback(url, timeout=timeout), ch
        except urllib.error.HTTPError as e:
            errors.append(f"{ch}:HTTP{e.code}")
        except Exception as e:
            errors.append(f"{ch}:{type(e).__name__}")
        time.sleep(1)
    raise RuntimeError(f"所有通道失败 {url} -> {', '.join(errors)}")


# 各通道超时：直连被限流时是“连接被掐断、没有任何响应”，所以给短超时快速切换
CHANNEL_TIMEOUT = {"direct": 12, "jina": 60, "wayback": 45}


class PageFetcher:
    """带通道降级的取页器。

    实测：www.industry.gov.au 对程序访问不是稳定 403，而是“短时间请求几轮后
    连接被掐断（无响应）”，静置几十秒又恢复。因此：
      · 直连给 12 秒短超时，失败立刻切到 jina 读者（服务端 IP，稳定）
      · 某个通道失败一次就降级（排到队尾），避免后面每次都白等超时
      · jina 一次约 1 秒取回整页（253KB HTML），比直连还快
    """

    def __init__(self, order=("direct", "jina", "wayback"), log=print):
        self.order = list(order)
        self.log = log
        self.used = {}          # 通道 → 成功次数
        self.failed = {}        # 通道 → 失败次数

    def _demote(self, channel):
        if channel in self.order:
            self.order.remove(channel)
            self.order.append(channel)

    def fetch(self, url, referer=None):
        last_err = []
        for ch in list(self.order):
            tmo = CHANNEL_TIMEOUT.get(ch, 30)
            try:
                if ch == "direct":
                    data = fetch_direct(url, timeout=tmo, referer=referer)
                elif ch == "jina":
                    data = fetch_jina(url, timeout=tmo)
                elif ch == "wayback":
                    data = fetch_wayback(url, timeout=tmo)
                else:
                    continue
                self.used[ch] = self.used.get(ch, 0) + 1
                if looks_like_blocked(data):
                    last_err.append(f"{ch}:拦截页")
                    self.failed[ch] = self.failed.get(ch, 0) + 1
                    self._demote(ch)
                    continue
                return data, ch
            except urllib.error.HTTPError as e:
                last_err.append(f"{ch}:HTTP{e.code}")
                self.failed[ch] = self.failed.get(ch, 0) + 1
                self._demote(ch)
            except Exception as e:
                last_err.append(f"{ch}:{type(e).__name__}")
                self.failed[ch] = self.failed.get(ch, 0) + 1
                self._demote(ch)
            time.sleep(1)
        raise RuntimeError(f"所有通道失败 {url} -> {', '.join(last_err)}")

    def report(self):
        return {"used": dict(self.used), "failed": dict(self.failed)}


def looks_like_blocked(body):
    """粗判返回的是拦截页/错误页而非正文。

    jina 读者遇到目标站报错时会用 200 返回一段提示文字，形如
    "Warning: Target URL returned error 403"，同样要判为失败再切通道。
    """
    head = body[:4000].decode("utf-8", "ignore").lower()
    markers = ["access denied", "403 forbidden", "request blocked",
               "enable javascript and cookies", "are you a robot",
               "bot detection", "captcha",
               "target url returned error", "error 403", "error 429", "error 404",
               "this site is unreachable", "no content"]
    return any(m in head for m in markers)


def clean_text(s, limit=None):
    s = re.sub(r"<[^>]+>", " ", s or "")
    s = re.sub(r"&[a-zA-Z#0-9]+;", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s[:limit] if limit else s
