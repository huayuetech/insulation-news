# -*- coding: utf-8 -*-
"""信源配置 —— 对应《信源清单.md》第九节首批接入建议"""

# RSS 信源（已验证可用）
RSS_SOURCES = [
    {
        "name": "Global Insulation",
        "url": "https://www.globalinsulation.com/news?format=feed&type=rss",
        "tier": "T2",
        "sourceType": "行业媒体",
        "trusted": True,   # 垂直行业媒体，全部条目默认相关，跳过相关性预筛
    },
    {
        "name": "Middle East Construction News",
        "url": "https://meconstructionnews.com/feed",
        "tier": "T2",
        "sourceType": "行业媒体",
        "trusted": False,  # 泛建筑媒体，需要相关性预筛
    },
    # 第2批（2026-06-13 接入，泛源→关键词预筛过滤非保温内容）
    {
        "name": "CBNME",
        "url": "https://www.cbnme.com/feed/",
        "tier": "T2",
        "sourceType": "行业媒体",
        "trusted": False,
    },
    {
        "name": "MEP Middle East",
        "url": "https://www.mepmiddleeast.com/feed",
        "tier": "T2",
        "sourceType": "行业媒体",
        "trusted": False,
    },
    {
        "name": "The Investor (Vietnam)",
        "url": "https://theinvestor.vn/feed.rss",
        "tz": 7,               # 日期为 16/12/2026 09:28:47 格式，越南时间
        "tier": "T2",
        "sourceType": "行业媒体",
        "trusted": False,
    },
    # 第3批（2026-06-13 接入，东南亚法规追踪主力，RSS 已验证每小时更新）
    {
        "name": "Enviliance ASIA",
        "url": "https://enviliance.com/feed",
        "tier": "T2",          # EHS/能效法规追踪服务，一站覆盖越南/泰国/印尼
        "sourceType": "法规追踪",
        "trusted": False,      # 泛 EHS 内容，需关键词预筛过滤非保温/非建筑
    },
    {
        "name": "SEDA Malaysia",
        "url": "https://www.seda.gov.my/feed/",
        "tier": "T1",
        "sourceType": "官方源",
        "trusted": False,      # SEDA RSS 很泛（招标/招聘/可再生能源），仍需关键词预筛
    },
    # 第4批（2026-12-16 接入，RSS 均已实测可用）
    {
        "name": "EU Commission Trade",
        "url": "https://policy.trade.ec.europa.eu/node/2/rss_en",
        "tier": "T1",
        "sourceType": "官方源",
        "trusted": False,     # 欧盟反倾销/反补贴/保障措施、自贸协定
    },
    {
        "name": "EU Commission Taxation & Customs",
        "url": "https://taxation-customs.ec.europa.eu/node/2/rss_en",
        "tier": "T1",
        "sourceType": "官方源",
        "trusted": False,     # CBAM 碳边境税官方动态
    },
    {
        "name": "EU Commission Single Market",
        "url": "https://single-market-economy.ec.europa.eu/node/2/rss_en",
        "tier": "T1",
        "sourceType": "官方源",
        "trusted": False,     # 建筑产品法规 CPR、数字产品护照
    },
    {
        "name": "EU Commission Energy",
        "url": "https://energy.ec.europa.eu/node/2/rss_en",
        "tier": "T1",
        "sourceType": "官方源",
        "trusted": False,     # 建筑能效指令 EPBD
    },
    {
        "name": "Singapore Green Building Council",
        "url": "https://www.sgbc.sg/feed/",
        "tier": "T1.5",
        "sourceType": "行业协会",
        "trusted": False,     # Green Mark 绿建认证
    },
    {
        "name": "Insulation Institute (NAIMA)",
        "url": "https://insulationinstitute.org/feed/",
        "tier": "T1.5",
        "sourceType": "行业协会",
        "trusted": True,      # 北美玻璃棉/岩棉制造商协会
    },
    {
        "name": "BuVEG Germany",
        "url": "https://buveg.de/feed/",
        "tier": "T1.5",
        "sourceType": "行业协会",
        "trusted": True,      # 德国建筑围护结构节能协会，德语
    },
    {
        "name": "Construction Week Online",
        "url": "https://www.constructionweekonline.com/feed",
        "tier": "T2",
        "sourceType": "行业媒体",
        "trusted": False,     # 中东泛建筑媒体
    },
    {
        "name": "PBC Today",
        "url": "https://www.pbctoday.co.uk/news/feed/",
        "tier": "T2",
        "sourceType": "行业媒体",
        "trusted": False,     # 英国建筑法规/改造/防火
    },
    {
        "name": "Fletcher Insulation",
        "url": "https://insulation.com.au/feed/",
        "tier": "T2",
        "sourceType": "企业官方",
        "trusted": True,      # 澳洲玻璃棉厂，ROCKWOOL 合作方
    },
    # 第5批：澳大利亚（2026-12-16 接入，RSS 均已实测可用）
    {
        "name": "Insulation Australasia",
        "url": "https://www.insulationaustralasia.org/index.php/media-advocacy/industry-news?format=feed&type=rss",
        "tier": "T1.5",
        "sourceType": "行业协会",
        "trusted": True,      # 澳洲保温行业协会，约每月一条
    },
    {
        "name": "Energy Efficiency Council (AU)",
        "url": "https://eec.org.au/feed/",
        "tier": "T1.5",
        "sourceType": "行业协会",
        "trusted": False,     # 各州节能补贴、建筑能效政策
    },
    {
        "name": "Australian Passivhaus Association",
        "url": "https://www.passivhausassociation.com.au/news?format=rss",
        "tier": "T1.5",
        "sourceType": "行业协会",
        "trusted": False,     # 被动房、住宅能效政策
    },
    {
        "name": "Master Builders Australia",
        "url": "https://masterbuilders.com.au/feed/",
        "tier": "T1.5",
        "sourceType": "行业协会",
        "trusted": False,     # 建筑商协会，NCC 规范与行业立场
    },
    {
        "name": "The Fifth Estate",
        "url": "https://thefifthestate.com.au/feed/",
        "tier": "T2",
        "sourceType": "行业媒体",
        "trusted": False,     # 绿色建筑与能效政策
    },
    {
        "name": "Sourceable",
        "url": "https://sourceable.net/feed/",
        "tier": "T2",
        "sourceType": "行业媒体",
        "trusted": False,     # 澳洲建筑业，规范争论
    },
]

# 无 RSS 但有规整新闻列表的网站：用正则提取条目，命名组 link/title/date 必填，desc 可选
_BUILD_UP_RE = (r'<h5 class="title">\s*<a href="(?P<link>[^"]+)">(?P<title>[\s\S]*?)</a>'
                r'(?:(?:(?!<h5 class="title">)[\s\S])*?field-abstract-rich">(?P<desc>[\s\S]*?)</div>)?'
                r'(?:(?!<h5 class="title">)[\s\S])*?<time datetime="(?P<date>[^"]+)"')
HTML_SOURCES = [
    {
        "name": "EU BUILD UP",
        "url": "https://build-up.ec.europa.eu/en/news-and-events/news",
        "tier": "T1",          # 欧盟委员会建筑节能门户；其 RSS 已停在 2025-09，改为解析列表页
        "sourceType": "官方源",
        "trusted": False,
        "item_re": _BUILD_UP_RE,
    },
    {
        "name": "EU BUILD UP",
        "url": "https://build-up.ec.europa.eu/en/resources-and-tools/articles",
        "tier": "T1",
        "sourceType": "官方源",
        "trusted": False,
        "item_re": _BUILD_UP_RE,
    },
    {
        "name": "ROCKWOOL Group",
        "url": "https://www.rockwool.com/group/about-us/news/",
        "tier": "T2",
        "sourceType": "企业官方",
        "trusted": True,       # 并购、建厂、财报的一手来源
        "item_re": (r'&quot;url&quot;:&quot;(?P<link>/group/about-us/news/20[^&]+)&quot;'
                    r'(?:(?!&quot;BaseCard&quot;)[\s\S])*?&quot;title&quot;:&quot;(?P<title>.*?)&quot;,&quot;hasTitle'
                    r'(?:(?!&quot;BaseCard&quot;)[\s\S])*?&quot;description&quot;:&quot;(?P<desc>.*?)&quot;,&quot;hasDescription'
                    r'(?:(?!&quot;BaseCard&quot;)[\s\S])*?&quot;labels&quot;:\[[^\]]*?&quot;(?P<date>\d{1,2} \w{3} \d{4})&quot;'),
    },
    {
        "name": "GORD Qatar",
        "url": "https://www.gord.qa/news/",
        "tier": "T1.5",        # 卡塔尔 GSAS 绿建体系管理机构
        "sourceType": "官方源",
        "trusted": False,
        "item_re": (r'itemprop="datePublished">(?:<[^>]+>[^<]*</[^>]+>)*(?P<date>\w+ \d{1,2}, \d{4})</li>'
                    r'(?:(?!datePublished)[\s\S])*?entry-title">\s*<a href="(?P<link>[^"]+)"[^>]*>(?P<title>[\s\S]*?)</a>'),
    },
    # 澳大利亚第二批（2026-12-16 接入）。fetch_body：标题信息不足，补抓正文开头给 AI 判断
    {
        "name": "ABCB",
        "url": "https://www.abcb.gov.au/news",
        "tier": "T1",          # 澳洲建筑规范委员会，NCC 官方发布方
        "sourceType": "官方源",
        "trusted": True,       # 每月约 1-3 条，标题常为 "CEO Update"，跳过关键词预筛
        "fetch_body": True,
        "item_re": (r'image-card-meta">\s*(?P<date>\d{1,2} \w{3,9} \d{4})\s*</div>\s*'
                    r'<div class="image-card-title[^"]*"><a href="(?P<link>[^"]+)"[^>]*>(?P<title>[\s\S]*?)</a>'),
    },
    {
        "name": "Australian Treasury",
        "url": "https://treasury.gov.au/media-release",
        "tier": "T1",          # 建筑部长会议公报，决定 NCC 修订方向
        "sourceType": "官方源",
        "trusted": True,
        "fetch_body": True,
        "keep_re": r"building[- ]ministers",   # 其余为金融、原住民事务等公报
        "item_re": (r'<a href="(?P<link>/media-release/[^"]+)" hreflang="en">(?P<title>[\s\S]*?)</a>\s*</p>\s*</div>\s*'
                    r'<div[^>]*field--name-field-date-range[^>]*><time datetime="(?P<date>[^"]+)"'),
    },
]

# —— 澳洲 ATRC 案件雷达（2026-12-16 新增，直接抓官网）——
# ATRC 官网 www.atrc.gov.au（301 → www.industry.gov.au）对程序访问一律 403，官方 RSS 同样拿不到，
# 之前只能靠 Google News 的 site: 检索兜底（723 号案官网 18 份 EPR 文件只被收录 2 份）。
# 改为直接抓：scraper/atrc.py 用 fetcher.py 的多通道取页（直连 → jina 读者 → Wayback），
# 拿到案件清单与每个案件页的完整 EPR 文件表，按与上次的差异只推送新增文件。
ATRC_TIER = "T1"
# 案件商品命中这些关键词才值得跟踪（其余案件只记状态、不抓页面，省请求）
ATRC_RELEVANT_KEYWORDS = [
    "wool", "insulat", "fiberglass", "fibreglass", "glass fibre", "glass fibre",
    "batts", "mineral wool", "rock wool", "polyiso", "polystyrene", "pir", "xps", "eps",
]
# 单次运行最多抓几个案件页（jina 免费额度约 20 次/分钟，宁可少抓也别被限流）
ATRC_MAX_CASE_FETCH = 6
# 首次建档时单个案件只推最近几份 EPR 文件，避免历史文件一次性涌进日报
ATRC_FIRST_RUN_DOC_LIMIT = 5
# 单个案件最多翻几页 EPR（每页 100 份；691 号案有 834 份，不翻页会漏文件）
ATRC_MAX_EPR_PAGES = 6
# 案件页之间的礼貌间隔（秒）。官网连打几轮会掐断连接，静置几十秒才恢复
ATRC_FETCH_INTERVAL = 4
# 取页通道顺序（直连 → jina 读者 → Wayback）。直连实测 20/20 成功、0.34 秒；
# IP 被限（GitHub 出口 IP）时 12 秒超时后自动切 jina
ATRC_CHANNEL_ORDER = ("direct", "jina", "wayback")

# 网页变化哨兵（T1 政府/标准源，无 RSS、页面结构乱，只监测"是否更新"不解析内容）
# 变化后生成一条提醒资讯，由人工点进原文判断。content_selector 留空则用全文本去噪后比对。
WATCH_SOURCES = [
    # —— 中东 P0 ——
    {
        "name": "SASO 技术法规",
        "url": "https://www.saso.gov.sa/en/Laws-And-Regulations/Technical_regulations/Pages/default.aspx",
        "country": "SA",
        "tier": "T1",
        "enabled": False,  # "页面有更新"提醒说不出具体变化、且反复误报(SASO一天报2次)，价值低已停用。
                           # 待将来升级为"抽取变化内容"再启用，仅靠监测哈希无意义
        "note": "沙特标准组织技术法规页，建材/保温强制认证变动来源（SASO 2870 能效要求）",
    },
    {
        "name": "Saudi Building Code (SBC)",
        "url": "https://sbc.gov.sa/En",
        "country": "SA",
        "tier": "T1",
        "enabled": False,  # GitHub Actions 美国IP被沙特政府站防火墙拒绝(Network unreachable)，待代理
        "note": "沙特建筑规范，2024 版含保温要求",
    },
    {
        "name": "SEEC 节能中心",
        "url": "https://www.seec.gov.sa/en/rules/saudi-building-code-thermal-insulation-guidelines",
        "country": "SA",
        "tier": "T1",
        "enabled": False,  # 同上，沙特政府站地理封锁
        "note": "沙特节能中心，保温专页",
    },
    {
        "name": "Dubai Civil Defence",
        "url": "https://www.dcd.gov.ae",
        "country": "AE",
        "tier": "T1",
        "enabled": False,  # 迪拜政府站对美国IP超时(firewall timeout)，待代理
        "note": "UAE Fire & Life Safety Code，覆层/NFPA 285 防火要求来源",
    },
    {
        "name": "Emirates Safety Laboratory (ESL)",
        "url": "https://www.dcd.gov.ae/portal/en/item/1537-the-uae-safety-lab-undergoes-major-service-transformation-starting-from-2024.jsp",
        "country": "AE",
        "tier": "T1",
        "enabled": False,  # 同 dcd.gov.ae 地理封锁
        "note": "2024 起负责 façade/覆层材料合格认证，保温材料准入风向标",
    },
    # —— 东南亚 P0 ——
    {
        "name": "越南建设部",
        "url": "https://moc.gov.vn/en",
        "country": "VN",
        "tier": "T1",
        "enabled": False,  # 首页哈希变动没有实际内容价值；待定制 HTML 新闻列表解析
        "note": "越南建设部英文版，QCVN 09 建筑节能规范来源",
    },
    {
        "name": "Thailand DEDE — Building Energy Code",
        "url": "https://bec.dede.go.th/",
        "country": "TH",
        "tier": "T1",
        "enabled": False,  # /feed/ 实际返回 HTML(2026-12 核查,从未入库)，站内多为地方培训，由泰语关键词组覆盖
        "note": "泰国能源部 BEC，2023 生效、2025 起强制，含围护结构 OTTV/RTTV 保温要求",
    },
    {
        "name": "SEDA Malaysia — MS 1525",
        "url": "https://www.seda.gov.my/",
        "country": "MY",
        "tier": "T1",
        "enabled": False,  # 已改用 https://www.seda.gov.my/feed/，避免只报首页变化
        "note": "马来 MS 1525:2019 能效标准，规定屋面 U 值上限，GBI 强制引用",
    },
    {
        "name": "GORD — GSAS（卡塔尔）",
        "url": "https://www.gord.qa/",
        "country": "QA",
        "tier": "T1.5",
        "enabled": False,  # 官网首页变化无法产出可读资讯；待找到新闻/RSS/API 后再接入
        "note": "海湾可持续评估体系 GSAS，QCS 2014 已部分强制，卡塔尔绿建/能效来源",
    },
    {
        "name": "Indonesia GBCI — Greenship",
        "url": "https://www.gbcindonesia.org/",
        "country": "ID",
        "tier": "T1.5",
        "enabled": False,  # 新闻列表为动态接口，需单独解析，首页哈希报警价值低
        "note": "印尼绿建委 Greenship 评级，英文可及，补 BSN SNI（印尼语）的不足",
    },
]

# Google News RSS 关键词组（兜底网）：(语言, 关键词[, 组级设置])
# 组级设置可选：window 时间窗、trusted 跳过预筛、source/tier/sourceType 固定来源标签、context 告诉 AI 的检索背景、
# untitled 原文无标题时的固定文案
# 默认排序会混入大量旧文（实测 100 条里近 30 天不足 10 条），必须用 when: 限定时间窗。
GOOGLE_NEWS_WINDOW = "7d"
GOOGLE_NEWS_QUERIES = [
    ("en", "glass wool OR rock wool OR mineral wool insulation"),
    ("en", "building insulation regulation OR standard OR code"),
    ("en", '"thermal insulation" Saudi OR UAE OR Vietnam OR Indonesia'),
    ("en", "insulation plant OR factory investment OR capacity"),
    # 竞品
    ("en", '("Knauf Insulation" OR Rockwool OR Isover OR Kingspan OR Armacell OR "Owens Corning") (plant OR factory OR acquisition OR results OR launch)'),
    # 贸易壁垒
    ("en", '(insulation OR "building materials") ("anti-dumping" OR countervailing) duty'),
    # 重点市场
    # 沙特：英文报道极少，此组为守候词，有法规动态时才会命中
    ("en", '"Saudi Building Code" OR (SASO Saudi (conformity OR standards OR "technical regulation"))'),
    ("en", '("green building" OR "building code" OR "energy efficiency" OR insulation) (Saudi OR UAE OR Qatar OR Kuwait OR Oman) buildings'),
    ("en", '("building energy code" OR "green building" OR "energy efficiency") (Malaysia OR Thailand OR Indonesia) buildings'),
    ("en", '(insulation OR rockwool OR "glass wool") India (ECBC OR BIS OR plant OR building)'),
    # 澳大利亚：NCC（国家建筑规范）修订与能效要求
    ("en-AU", '("National Construction Code" OR "NCC 2025" OR NatHERS OR CodeMark) (insulation OR "energy efficiency")'),
    # 澳洲贸易救济委员会（ATRC）：官网对程序访问一律 403、官方 RSS 同样拿不到，
    # 已改为直抓官网案件页（见下方 ATRC 案件雷达与 scraper/atrc.py），
    # 这里保留 site: 检索作为第二层网，捕捉被收录的公告与新案件页。
    ("en-AU", 'site:industry.gov.au ("glass wool" OR glasswool OR rockwool OR "mineral wool" OR "insulation batts")', {
        "window": "30d", "trusted": True,
        "source": "Australian Trade Remedies Commission", "tier": "T1", "sourceType": "官方源",
        "untitled": {"title": "澳洲贸易救济委员会发布一份玻璃棉相关文件（标题未识别）",
                     "summary": "官网文件未标注标题，内容未经识别，可能与 723 号玻璃棉反倾销案有关，请打开原文确认。",
                     "impactNote": "内容待人工确认", "topic": ""},
        "context": ("Official document on the website of the Australian Department of Industry, home of the Australian Trade "
                    "Remedies Commission (formerly Anti-Dumping Commission, Australia, AU). It was found by searching that site for "
                    "glass wool / mineral wool insulation, so it mentions these products. Known case: Investigation 723, alleged "
                    "dumping and subsidisation of glass wool insulation batts exported from China and Malaysia, initiated "
                    "23 October 2026. Only the title and date are known; do not state any finding, rate or decision "
                    "that the title does not say."),
    }),
    # 防火与工业保温
    ("en", '(cladding OR insulation) (combustible OR "non-combustible" OR "fire safety") building regulation'),
    ("en", '"pipe insulation" OR "industrial insulation" OR "cryogenic insulation"'),
    # 当地语言（英文媒体覆盖不到的本地厂商与工程）；越南语、阿拉伯语组实测 30 天无有效产出，未接入
    ("th", '"ฉนวนกันความร้อน"'),
    ("id", "insulasi (bangunan OR pabrik OR atap OR SNI)"),
]
GOOGLE_NEWS_LOCALES = {
    "en": "hl=en-US&gl=US&ceid=US:en",
    "en-AU": "hl=en-AU&gl=AU&ceid=AU:en",
    "th": "hl=th&gl=TH&ceid=TH:th",
    "id": "hl=id&gl=ID&ceid=ID:id",
}
GOOGLE_NEWS_URL = "https://news.google.com/rss/search?q={q}&{loc}"

# 泛信源关键词预筛（recall 优先，宁松勿紧；命中任一即送 AI 处理）
RELEVANCE_KEYWORDS = [
    "insulat", "glass wool", "rock wool", "mineral wool", "stone wool",
    "aerogel", "thermal", "cladding", "fireproof", "fire safety", "fire-rated",
    "energy efficiency", "energy code", "epbd", "hvac", "façade", "facade",
    "PIR", "polyiso", "polyurethane", "EPS", "XPS", "foam board",
    "building energy code", "bec", "ms 1525", "green building", "greenship",
    "building envelope", "u-value", "ottv", "rttv", "qcvn 09",
    # 贸易壁垒与准入
    "anti-dumping", "countervailing", "cbam", "carbon border", "saber", "saso",
    "esma", "conformity", "construction product", "safeguard investigation",
    "building code", "building regulation", "green mark", "gsas", "retrofit",
    # 澳大利亚：国家建筑规范、住宅能效评级、被动房
    "construction code", "ncc", "nathers", "7-star", "seven-star", "passive house", "passivhaus",
    # 当地语言：泰国/印尼语的"保温/隔热"
    "ฉนวน", "insulasi",
]

# 屏蔽：付费市场研究报告软文（"市场规模/预测/趋势"模板化内容，信息价值低）
# 按来源名屏蔽（不区分大小写，子串匹配）
BLOCKED_SOURCES = [
    "indexbox", "market.us", "marketsandmarkets", "mordor intelligence",
    "grand view research", "straits research", "fortune business insights",
    "research and markets", "globe newswire", "openpr", "einpresswire",
    "future market insights", "precedence research",
    "cognitive market research", "polaris market research", "imarc",
    "data bridge", "verified market", "persistence market", "fact.mr",
    "ein presswire", "ein news", "market research future", "maximize market research",
    "sns insider", "tracxn",
]
# 按标题模板屏蔽（命中即丢弃，针对"World X - Market Analysis, Forecast, Size, Trends"类）
BLOCKED_TITLE_PATTERNS = [
    "market analysis, forecast, size",
    "market size, share, growth",
    "market size, share & trends",
    "market to grow", "market worth", "market forecast to 20",
    "cagr", "billion by 20", "market size", "size, share", "market to reach", "market to hit",
    "market advances toward", "fact.mr", "stock forecast", "net worth",
]

# 单次运行处理条数上限（控制 AI 成本与运行时间）
# 2026-12-16 由 60 上调：接入澳洲后排队约 74 条，60 会挤掉较早的资讯
MAX_ITEMS_PER_RUN = 90
# 每批送 AI 处理的条数
AI_BATCH_SIZE = 8
# 数据保留天数
KEEP_DAYS = 30

# 信源等级 → 权威分（满分25，对应五维评分中的"权威性"）
TIER_AUTHORITY = {"T1": 25, "T1.5": 22, "T2": 16, "T3": 10}

# 精选阈值（recall 优先，宁松勿紧）
FEATURED_THRESHOLD = 72

# 实质性系数：AI 判内容类型，代码乘罚分。解决"软文/科普最切题却最没价值"的漏洞。
# high=真实新闻事件 / medium=有实质或含真实数据 / low=营销软文/科普/无数据市场展望
SUBSTANCE_MULTIPLIER = {"high": 1.0, "medium": 0.85, "low": 0.4}
# low 实质性永不进精选（硬门槛，即便原始分很高）
SUBSTANCE_FEATURED_BLOCK = ("low",)

CATEGORIES = ["标准政策", "产品与材料", "市场价格", "工程应用", "企业展会", "技术观点"]

# 日报：台北时间（UTC+8）几点后的首次运行出刊 / 每版块上限 / 网页展示最近几期
DAILY_ISSUE_HOUR = 6
DAILY_SECTION_MAX = 5
DAILY_INDEX_SIZE = 14

# 日报版块 ↔ 分类映射
DAILY_SECTIONS = [
    {"title": "政策法规变动", "icon": "policy",  "category": "标准政策"},
    {"title": "产品与材料动态", "icon": "product", "category": "产品与材料"},
    {"title": "市场价格信号", "icon": "market",  "category": "市场价格"},
    {"title": "工程与应用案例", "icon": "project", "category": "工程应用"},
    {"title": "企业与展会动态", "icon": "company", "category": "企业展会"},
    {"title": "技术与选型观点", "icon": "tech",    "category": "技术观点"},
]
