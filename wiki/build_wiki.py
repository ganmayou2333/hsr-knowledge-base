#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_wiki.py — 零依赖静态 Wiki 生成器
用法：python wiki/build_wiki.py
扫描 zh_cn/ 下所有 .md，生成 wiki/pages/ 静态 HTML + data/ 索引。
不改任何 .md 源文件。
"""
import os, re, json, html, pathlib, shutil, urllib.parse
from datetime import datetime

ROOT = pathlib.Path(__file__).resolve().parent.parent
WIKI = ROOT / "wiki"
PAGES = WIKI / "pages"
DATA = WIKI / "data"
SRC = ROOT / "data" / "zh_cn"
TIMELINE_DATA = DATA / "timeline.js"
TIMELINE_SRC = "quest/主线任务"          # 时间线唯一数据源（已入库，CI 安全）
STATS_DATA = DATA / "stats.js"           # 首页仪表盘数据（W-4.6-87）
CHARACTERS_DATA = DATA / "characters.js" # 角色直达面板数据（W-4.6-94）
CHAR_PANEL_PAGE = "character/角色"       # 面板注入目标页（rel，去 .md；depth=2 → up="../../"）
RECENT_N = 30                            # 「最新收录」保留条数

# 角色面板排序用官方序（§3：同数按官方序；数值下界为兜底，避免类别库新增时抛异常）
OFFICIAL_PATH_ORDER = ["毁灭","巡猎","智识","同谐","虚无","存护","丰饶","欢愉","记忆"]
OFFICIAL_ELEMENT_ORDER = ["物理","火","冰","雷","风","量子","虚数"]

# 顶层类别目录（**动态推导**，避免新增类别时白名单漏项 —— 见 D-041）
# 旧实现把类别名硬编码进 resolve()，新增 `enemies/`、`音乐/` 后未同步，
# 导致链接被当作相对路径拼接，产生 9 条死链。
try:
    TOP_DIRS = tuple(sorted(d.name + "/" for d in SRC.iterdir() if d.is_dir()))
except OSError:
    TOP_DIRS = ()

def esc(s): return html.escape(s, quote=True)

def urlq(path):
    """把页面相对路径编码为合法 URL（含全角引号/空格/中文）。保留 '/'。
    修复 D-030：库内存在含 “ ” 的文件名（线索信息·“香味”.md），未编码时浏览器请求会破链。"""
    return urllib.parse.quote(path, safe="/")

# 全站侧边导航：13 个类别（顺序/锚定与 index.html 完全一致）
# 每项 = (顶层目录名, pages/ 下相对路径, 显示名)；顶层目录名用于当前类别高亮。
SIDENAV = [
    ("character",  "character/角色.html",         "角色"),
    ("lightcone",  "lightcone/光锥.html",         "光锥"),
    ("relic",      "relic/遗器.html",             "遗器"),
    ("items",      "items/物品总索引.html",       "物品"),
    ("simulated",  "simulated/模拟宇宙.html",     "模拟宇宙"),
    ("quest",      "quest/索引.html",             "剧情"),
    ("events",     "events/活动.html",            "活动"),
    ("enemies",    "enemies/敌人.html",           "敌人"),
    ("stages",     "stages/关卡.html",            "关卡"),
    ("音乐",        "音乐/音乐.html",              "音乐"),
    ("rules",      "rules/规则.html",             "规则"),
    ("货币战争",    "货币战争/货币战争.html",       "货币战争"),
    ("worldview",  "worldview/世界观总览.html",    "世界观"),
]

# 顶层目录 → 显示名（复用侧边导航的既有标签；首页「最新收录」的分类标签取自此表，
# 避免出现 items / stages 这类裸目录名）
DIR_LABEL = {top: label for top, _href, label in SIDENAV}

# #21-3：侧栏条目必须唯一 —— 这是「幂等构建」的硬前提。
# 同一 href 或同一显示名重复出现时，两次构建的导航条目数会不一致（并发/重跑时表现为
# 「偶发重复条目」）。此处**导入即断言**：宁可构建失败，也不静默产出脏侧栏。
_HREFS = [h for _, h, _ in SIDENAV]
_LABELS = [l for _, _, l in SIDENAV]
_DUP_HREF = sorted({h for h in _HREFS if _HREFS.count(h) > 1})
_DUP_LABEL = sorted({l for l in _LABELS if _LABELS.count(l) > 1})
assert not _DUP_HREF, "SIDENAV href 重复：%s" % _DUP_HREF
assert not _DUP_LABEL, "SIDENAV 显示名重复：%s" % _DUP_LABEL


def sidenav_html(up, cur_top):
    """生成可折叠、零 JS 的侧边导航；cur_top = 当前页顶层目录，命中则高亮。"""
    rows = []
    for top, href, label in SIDENAV:
        cls = ' class="cur"' if top == cur_top else ""
        rows.append(f'<li{cls}><a href="{up}pages/{href}">{label}</a></li>')
    lis = "\n".join(rows)
    return f'''<nav class="sidenav">
<details open>
<summary>分类导航</summary>
<ul>
{lis}
</ul>
</details>
<ul class="sidenav-aux">
<li><a href="{up}index.html">首页 / 搜索</a></li>
</ul>
</nav>'''

# 全局：所有页面 key 集合（剥 zh_cn/ 前缀，相对 pages/ 根，无后缀）
PAGE_SET = set()
# 全局：源路径(去.md) → 页面键（有数值实体ID时换成 <目录>/<ID>）
SRC2KEY = {}

def convert_inline(text, depth, current_rel=""):
    """depth = 当前页面在 pages/ 下的目录层数；current_rel = 当前页面相对 pages/ 根的路径（无后缀）"""
    up = "../" * depth
    codes = []
    markup = []
    def stash_markup(value):
        markup.append(value)
        return f"\x00MARKUP{len(markup)-1}\x00"

    def stash_code(m):
        codes.append(m.group(1)); return f"\x00CODE{len(codes)-1}\x00"
    text = re.sub(r"`([^`]+)`", stash_code, text)

    def resolve(t):
        """把链接目标解析为 PAGE_SET key（剥 zh_cn/、.md，相对路径基于 current_rel 所在目录）"""
        if t.endswith(".md"):
            t = t[:-3]
        if t.startswith("data/zh_cn/"):
            t = t[len("data/zh_cn/"):]
        elif t.startswith("zh_cn/"):
            t = t[6:]
        # 相对路径：不以顶层目录开头时，基于当前页面所在目录拼接
        if not t.startswith(TOP_DIRS):
            base = current_rel.rsplit("/", 1)[0] if "/" in current_rel else ""
            t = (base + "/" + t).replace("//", "/") if base else t
        t = SRC2KEY.get(t, t)
        return t

    # ---- Markdown 链接 [text](path.md) → .html 内链 ----
    def md_link(m):
        disp = html.unescape(m.group(1))
        href_raw = m.group(2).strip()
        if href_raw.startswith("http"):
            return f'<a href="{esc(href_raw)}">{esc(disp)}</a>'
        t = resolve(href_raw)
        if t not in PAGE_SET:
            # 目标不在本次构建范围内（如按合规决定不入库的 quest/剧情文本/）
            # → 降级为纯文本，避免在 CI/公开站产生死链（W-4.6-59）
            return (f'<span class="missing" title="本站未收录该页面">'
                    f'{esc(disp)}<span class="missing-note">（本站未收录）</span></span>')
        return f'<a href="{up}pages/{urlq(t)}.html">{esc(disp)}</a>'
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda m: stash_markup(md_link(m)), text)

    # ---- 双链 [[a|b]] ----
    def wikilink(m):
        raw = m.group(0)[2:-2]
        raw = raw.replace("\\|", "|")
        parts = raw.split("|", 1)
        target = parts[0].strip()
        disp = html.unescape(parts[1].strip() if len(parts) > 1 else target)
        if not target:
            return f"<span>{esc(disp)}</span>"
        target = resolve(target)
        if target not in PAGE_SET:
            return (f'<span class="missing" title="本站未收录该页面">'
                    f'{esc(disp)}<span class="missing-note">（本站未收录）</span></span>')
        return f'<a href="{up}pages/{urlq(target)}.html">{esc(disp)}</a>'
    text = re.sub(r"\[\[[^\]]+\]\]", lambda m: stash_markup(wikilink(m)), text)

    # Preserve simple line breaks and existing game-text formatting.
    text = re.sub(r"<br\s*/?>", lambda m: stash_markup("<br>"), text, flags=re.I)
    text = re.sub(r"</?unbreak\s*>", "", text, flags=re.I)
    # Decode character references before escaping so they render as text once.
    text = esc(html.unescape(text))
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    for i, value in enumerate(markup):
        text = text.replace(f"\x00MARKUP{i}\x00", value)
    for i, c in enumerate(codes):
        text = text.replace(f"\x00CODE{i}\x00", f"<code>{esc(c)}</code>")
    return text

def md_to_html(md, depth, current_rel=""):
    lines = md.split("\n")
    out = []
    i = 0
    in_ul = in_ol = in_quote = False
    used_ids = set()          # 标题锚点去重（时间线用 #anchor 跳转，见 W-4.6-85）
    def close_all():
        nonlocal in_ul,in_ol,in_quote
        if in_ul: out.append("</ul>"); in_ul=False
        if in_ol: out.append("</ol>"); in_ol=False
        if in_quote: out.append("</blockquote>"); in_quote=False
    while i < len(lines):
        line = lines[i]
        if line.strip().startswith("```"):
            close_all(); i += 1; buf=[]
            while i < len(lines) and not lines[i].strip().startswith("```"):
                buf.append(lines[i]); i += 1
            out.append("<pre><code>"+esc("\n".join(buf))+"</code></pre>"); i += 1; continue
        if line.strip().startswith("|") and i+1 < len(lines) and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i+1]):
            close_all(); out.append("<table><thead>")
            def split_row(row):
                row = row.replace("\\|", "\x01")
                cells = [c.strip().replace("\x01","|") for c in row.strip().strip("|").split("|")]
                return cells
            cells = split_row(line)
            out.append("<tr>"+"".join(f"<th>{convert_inline(c, depth, current_rel)}</th>" for c in cells)+"</tr>")
            out.append("</thead><tbody>")
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = split_row(lines[i])
                out.append("<tr>"+"".join(f"<td>{convert_inline(c, depth, current_rel)}</td>" for c in cells)+"</tr>")
                i += 1
            out.append("</tbody></table>"); continue
        if line.startswith(">"):
            if not in_quote:
                close_all(); out.append("<blockquote>"); in_quote=True
            out.append("<p>"+convert_inline(line[1:].strip(), depth, current_rel)+"</p>"); i += 1; continue
        else:
            if in_quote: out.append("</blockquote>"); in_quote=False
        h = re.match(r"^(#{1,6})\s+(.*)", line)
        if h:
            lvl = len(h.group(1)); close_all()
            hid = slug(h.group(2), used_ids)
            ids = f' id="{hid}"' if hid else ""
            out.append(f"<h{lvl}{ids}>"+convert_inline(h.group(2), depth, current_rel)+f"</h{lvl}>"); i += 1; continue
        if re.match(r"^\s*[-*]\s+", line):
            if in_ol: out.append("</ol>"); in_ol=False
            if not in_ul: out.append("<ul>"); in_ul=True
            out.append("<li>"+convert_inline(re.sub(r"^\s*[-*]\s+","",line), depth, current_rel)+"</li>"); i += 1; continue
        if re.match(r"^\s*\d+\.\s+", line):
            if in_ul: out.append("</ul>"); in_ul=False
            if not in_ol: out.append("<ol>"); in_ol=True
            out.append("<li>"+convert_inline(re.sub(r"^\s*\d+\.\s+","",line), depth, current_rel)+"</li>"); i += 1; continue
        else:
            if in_ul: out.append("</ul>"); in_ul=False
            if in_ol: out.append("</ol>"); in_ol=False
        if re.match(r"^---+\s*$", line):
            out.append("<hr/>"); i+=1; continue
        if not line.strip(): i += 1; continue
        out.append("<p>"+convert_inline(line, depth, current_rel)+"</p>"); i += 1
    close_all()
    return "\n".join(out)

META_KEYS = ["数据来源","官方Wiki","米游社社区图鉴","数据版本","实体ID","来源","状态","任务地区","任务类型"]
def parse_meta(md):
    meta = {}; body = []
    for line in md.split("\n"):
        m = re.match(r"^>\s*(.+?)[:：]\s*(.+)$", line)
        if m and m.group(1).strip() in META_KEYS:
            meta[m.group(1).strip()] = m.group(2).strip()
        else:
            body.append(line)
    return meta, "\n".join(body)


def search_summary(body, limit=240):
    """截取正文开头的可读文本；不将元信息或代码块当作正文。"""
    pieces = []
    in_code = False
    for line in body.splitlines():
        line = line.strip()
        if line.startswith("```"):
            in_code = not in_code
            continue
        if in_code or not line or line.startswith(("#", ">", "|", "---")):
            continue
        line = re.sub(r"!?\[\[([^\]]+)\]\]", lambda m: m.group(1).split("|")[-1], line)
        line = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", line)
        line = re.sub(r"</?unbreak\s*>", "", line, flags=re.I)
        line = html.unescape(line)
        line = re.sub(r"^\s*(?:[-*]\s+|\d+\.\s+)", "", line)
        line = re.sub(r"[*_`]", "", line).strip()
        if line:
            pieces.append(line)
        if sum(map(len, pieces)) >= limit:
            break
    return " ".join(pieces)[:limit]


def page_toc(rendered):
    """Use the renderer's actual heading IDs so duplicate and special headings work."""
    headings = re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', rendered)
    if len(headings) < 2:
        return ""
    links = []
    for anchor, label in headings:
        label = html.unescape(re.sub(r"<[^>]*>", "", label))
        links.append(f'<li><a href="#{esc(anchor)}">{esc(label)}</a></li>')
    return '<nav class="page-toc" aria-label="本页目录"><details><summary>本页目录</summary><ol>' + "".join(links) + '</ol></details></nav>'

# 图标映射：KB 顶层目录 → (SRR icon 子目录, 文件命名, 显示尺寸)
ICON_CONF = {
    "character": [("avatar", "{id}.png", 96, 96), ("character", "{id}.png", 200, 280)],
    "lightcone": [("light_cone", "{id}.png", 96, 96)],
    "relic":     [("relic", "{id}.png", 64, 64)],
    "items":     [("item", "{id}.png", 48, 48)],
    "simulated": [("curio", "{id}.png", 64, 64)],
}

def inject_icon(meta, rel, depth, title):
    up = "../" * depth
    eid = meta.get("实体ID", "")
    if not eid or eid.startswith("无"):
        return ""
    m = re.match(r"(\d+)", eid)
    if not m:
        return ""
    eid = m.group(1)
    top = rel.split("/")[0]
    if top not in ICON_CONF:
        return ""
    parts = []
    for sub, tpl, w, h in ICON_CONF[top]:
        fname = tpl.format(id=eid)
        rel_path = f"assets/icons/{sub}/{fname}"
        abs_path = WIKI / rel_path
        if abs_path.exists():
            cls = "entity-icon" + (" entity-big" if w >= 200 else "")
            parts.append(f'<img class="{cls}" src="{up}{rel_path}" alt="{esc(title)}" loading="lazy" width="{w}" height="{h}">')
        else:
            parts.append(f'<div class="icon-fallback" style="width:{w}px;height:{h}px"></div>')
    return '<div class="entity-card">' + "".join(parts) + "</div>"

# ===== 剧情时间线（W-4.6-85） =====
# 数据源唯一：zh_cn/quest/主线任务.md（**已入库** → CI/公开站同样有数据）。
# 零新增手写内容：章节名 / 版本号 / 官方日期 / 子任务列表全部机械解析。
def slug(s, used=None):
    """标题 → 锚点 id。只保留 \\w（含中日韩）与连字符，重复时追加序号。"""
    x = re.sub(r"[^\w\u3400-\u4dbf-]+", "-", s).strip("-")
    x = re.sub(r"-{2,}", "-", x)
    if used is not None and x:
        base, n = x, 2
        while x in used:
            x = f"{base}-{n}"; n += 1
        used.add(x)
    return x


# 区域与分支口径（命路歧图式改造）：全部取自 `## <单元>：<章节名>（<区域> <支线类型>）`
# 这一行章节标题，不对数据做任何人工补写；识别不出区域时退回整段章节名，渲染层照常显示。
_BRANCH_KINDS = ("续闻", "终章", "终末任务", "后日谈", "本库分组", "活动")
_TRUNK_LABEL = re.compile(r"^(序章|第[一二三四五六七八九十百]+章)$")


def quest_region_of(sub):
    """「冬梦激醒（雅利洛-VI 续闻）」→ ("雅利洛-VI", "续闻")；无括号时整段即区域。"""
    def clean(s):
        return re.sub(r"(及后续任务|及后续)$", "", s).strip() or s

    m = re.search(r"[（(]([^）)]*)[）)]", sub)
    if m:
        keep, kind = [], ""
        for tok in m.group(1).split():
            if tok in _BRANCH_KINDS:
                kind = tok
            else:
                keep.append(tok)
        if keep:
            return clean("".join(keep)), kind
        head = sub[:m.start()].strip()
        if head:
            return clean(head), kind
    return clean(sub), ""


def parse_main_quest_timeline():
    """解析主线任务文档 → 时间线单元列表。解析不到就返回 []（构建方自行降级）。"""
    src = SRC / (TIMELINE_SRC + ".md")
    if not src.exists():
        return []
    text = src.read_text(encoding="utf-8", errors="ignore")
    units = []
    for chunk in re.split(r"^## ", text, flags=re.M)[1:]:
        lines = chunk.splitlines()
        if not lines:
            continue
        title = lines[0].strip()
        # 排除「阅读说明」与末尾「待补充」小节
        if not title or title.startswith("阅读说明") or title.startswith("待补充"):
            continue
        secs = {}
        for part in re.split(r"^### ", chunk, flags=re.M)[1:]:
            pl = part.splitlines()
            secs[pl[0].strip()] = "\n".join(pl[1:]).strip()
        m = re.match(r"^([0-9]+(?:\.[0-9]+)*(?:~[0-9]*(?:\.[0-9]+)*)?)（([^）]*)）",
                     secs.get("版本", "").strip())
        if not m:
            continue
        ver, dates_raw = m.group(1).strip(), m.group(2).strip()
        d_start = re.match(r"(\d{4}-\d{2}-\d{2})", dates_raw)
        d_end = re.search(r"~\s*(\d{4}-\d{2}-\d{2})", dates_raw)
        unit, _, rest = title.partition("：")
        unit, sub = unit.strip(), rest.strip()
        head = re.match(r"^([0-9]+)", ver)
        region, branch_kind = quest_region_of(sub or unit)
        units.append({
            "unit": unit,
            "title": sub or unit,
            "region": region,
            "kind": "trunk" if _TRUNK_LABEL.match(unit) else "branch",
            "branch_kind": branch_kind,
            "ver": ver,
            "start": d_start.group(1) if d_start else "",
            "end": d_end.group(1) if d_end else "",
            "major": int(head.group(1)) if head else 0,
            "order": [int(x) for x in ver.split("~")[0].split(".")],
            "names": [x.strip() for x in re.split(r"\s*/\s*", secs.get("章节名", "")) if x.strip()],
            "subtasks": re.findall(r"^\s*\d+\.\s+(.+)$", secs.get("子任务列表", ""), re.M),
            "anchor": slug(title),
            "page": TIMELINE_SRC,
        })
    # 按**官方发布顺序**（版本号）排序 —— 文档本身是主题序，两者不同
    units.sort(key=lambda u: (u["order"], u["ver"]))
    return units


def _quest_node_html(u, up, trunk, extra=""):
    """单个任务结点：版本 / 章节名 / 日期 / 支线类型 / 子任务。静态可读，无 JS 依赖。"""
    href = f'{up}pages/{urlq(u["page"])}.html'
    if u["anchor"]:
        href += "#" + urllib.parse.quote(u["anchor"], safe="")
    names = "".join(f'<span class="ta-name">{esc(x)}</span>'
                    for x in u["names"] if x not in u["title"])
    subs = ""
    if u["subtasks"]:
        items = "".join(f"<li>{esc(x)}</li>" for x in u["subtasks"])
        subs = (f'<details class="tl-sub"><summary>{len(u["subtasks"])} 个子任务</summary>'
                f"<ol class=\"tl-sublist\">{items}</ol></details>")
    span = esc(u["start"]) + ("–" + esc(u["end"]) if u["end"] else "")
    tag = f'<span class="ta-tag">{esc(u["branch_kind"])}</span>' if u.get("branch_kind") else ""
    cls = "ta-node ta-trunk" if trunk else "ta-node ta-branch"
    return (f'<li class="{cls}" data-major="{u["major"]}" data-ver="{esc(u["ver"])}">'
            f'<a class="ta-card" href="{href}">'
            f'<span class="ta-ver">{esc(u["ver"])}</span>'
            f'<span class="ta-title-main">{esc(u["unit"])}'
            f'<span class="tl-sep"> · </span>{esc(u["title"])}</span>'
            f'<span class="ta-date">{span}</span>{tag}</a>'
            f'{names}{subs}{extra}</li>')


def build_quest_lanes(units):
    """按区域分块：主线为干、幕间 / 终幕为枝；区域序 = 在版本序里首次出现的顺序。"""
    order, lanes = [], {}
    for u in units:
        r = u.get("region") or u["unit"]
        if r not in lanes:
            lanes[r] = {"region": r, "nodes": []}
            order.append(r)
        lanes[r]["nodes"].append(u)
    for r in order:
        lane = lanes[r]
        trunks = [u for u in lane["nodes"] if u.get("kind") == "trunk"]
        branches = [u for u in lane["nodes"] if u.get("kind") != "trunk"]
        if not trunks:
            # 该区域没有主线章节（纯续闻块）→ 枝结点直接作为顶层结点，不虚构主干
            lane["cols"] = [{"unit": None, "branches": branches}] if branches else []
            continue
        cols = [{"unit": t, "branches": []} for t in trunks]
        for b in branches:
            owner = cols[0]
            for c in cols:
                if c["unit"] is not None and c["unit"]["order"] <= b["order"]:
                    owner = c
            owner["branches"].append(b)
        for c in cols:
            c["branches"].sort(key=lambda x: (x["order"], x["ver"]))
        lane["cols"] = cols
    return [lanes[r] for r in order if lanes[r]["cols"]]


def timeline_html(units, up):
    """命路歧图式区域路线图：区域分块、主线成干、续闻成枝。
    静态渲染（无 JS 亦可读），JS 只负责按大版本段筛选。"""
    if not units:
        return ""
    lanes = build_quest_lanes(units)
    if not lanes:
        return ""
    rows = []
    for n, lane in enumerate(lanes):
        cols = []
        for c in lane["cols"]:
            if c["unit"] is None:
                cols.extend(_quest_node_html(b, up, False) for b in c["branches"])
                continue
            inner = "".join(_quest_node_html(b, up, False) for b in c["branches"])
            branch_list = f'<ol class="ta-branches">{inner}</ol>' if inner else ""
            cols.append(_quest_node_html(c["unit"], up, True, branch_list))
        vers = sorted({u["ver"] for u in lane["nodes"]},
                      key=lambda v: [int(x) for x in v.split("~")[0].split(".")])
        rows.append(
            f'<li class="ta-lane" style="--i:{n}">'
            f'<span class="ta-lane-dot" aria-hidden="true"></span>'
            f'<div class="ta-lane-body">'
            f'<p class="ta-region">{esc(lane["region"])}'
            f'<span class="ta-region-ver">{esc(" · ".join(vers))}</span></p>'
            f'<ol class="ta-chain">{"".join(cols)}</ol>'
            f'</div></li>')
    trunk_n = sum(1 for u in units if u.get("kind") == "trunk")
    return (f'<section class="timeline ta mv" id="timeline-root" style="--i:1" '
            f'aria-label="剧情时间线（命路歧图式区域路线图）">'
            f'<h2 class="tl-h2">剧情时间线 · 命路歧图</h2>'
            f'<p class="tl-note">按<b>区域</b>分块，块内按<b>官方版本发布顺序</b>排列：'
            f'主线为干、幕间 / 终幕为枝（{len(units)} 个剧情单元 · {len(lanes)} 个区域 · '
            f'主线 {trunk_n} / 支线 {len(units) - trunk_n}）。区域与枝条归属均取自 '
            f'<code>{esc(TIMELINE_SRC)}.md</code> 的章节标题，未手工补写。点击结点跳转对应小节。</p>'
            f'<ol class="ta-map">{"".join(rows)}</ol></section>')


# ===== 角色直达面板（W-4.6-94） =====
# 数据源唯一：zh_cn/character/**（已入库 → CI 安全）。全部机械解析，不编造任何角色数据。
# 三个实测坑：① `### 配音演员` 子表在 `## 基本信息` 区内，须截断；② 表头行 `| 属性 | 值 |`
# 与真字段 `| 属性 | 物理 |` 同名，须丢弃 `值 == "值"` 行；③ 禁止对全文裸取 `| 属性 |`。
# 第四个坑（Lv.80 数值表）：`## 基础属性（Lv.80）` 表头是 `| 属性 | 数值 |`（值 == "数值"，
# 与 ② 的 "值" 不同名），故不能只靠丢弃表头行取字段，只能**按键名白名单**取值（LV80_STAT_KEYS）。
def parse_characters():
    """扫描 zh_cn/character/**/*.md，机械解析含 `实体ID` 的详情文件 → 角色清单（确定性排序）。"""
    items = []
    for p in sorted(SRC.rglob("character/*/*.md")):
        text = p.read_text(encoding="utf-8", errors="ignore").lstrip("\ufeff")
        # 仅取含 `> 实体ID：<数字>` 的文件（索引页天然无此字段 → 自动排除）
        m = re.search(r"^>\s*实体ID[：:]\s*([0-9]+)\s*$", text, re.M)
        if not m:
            continue
        eid = m.group(1)
        # 字段限定在 `## 基本信息` 节内（坑 3）
        bi = re.search(r"^## 基本信息\s*$", text, re.M)
        if not bi:
            continue
        seg = text[bi.end():]
        # 截断到下一个 `### ` 或 `## ` 或 `---`（坑 1）
        cut = re.search(r"^### |^## |^---+", seg, re.M)
        if cut:
            seg = seg[:cut.start()]
        fields = {}
        for row in re.finditer(r"^\| ([^|]+) \| ([^|]*) \|", seg, re.M):
            k = row.group(1).strip(); v = row.group(2).strip()
            if v == "值":      # 表头行 `| 属性 | 值 |`（坑 2）
                continue
            fields[k] = v
        name = fields.get("角色名称", "").strip()
        path = fields.get("命途", "").strip()
        element = fields.get("属性", "").strip()
        rarity = fields.get("稀有度", "").strip()
        star = rarity.count("★")           # 由 稀有度 的 ★ 个数机械推导（实测仅 4 / 5）
        if not (name and path and element and rarity):
            continue
        # Lv.80 数值（可排序表格用）：`## 基础属性（Lv.80）` 表 → 5 项 [显示文本, 纯数字串]。
        # 解析器 _lv80_stats 定义在下方「角色详情信息卡」区（与详情信息卡同源同一节），
        # main() 调用本函数时模块已加载完毕；单角色解析失败 → 5 项全空，绝不让构建崩溃。
        try:
            stats = _lv80_stats(text)
        except Exception:
            stats = {k: ["", ""] for k in LV80_STAT_KEYS}
        items.append({
            "id": eid, "name": name,
            "h1": "%s（%s·%s）" % (name, element, path),
            "path": path, "element": element, "rarity": rarity, "star": star,
            "url": "character/%s/%s.html" % (path, eid),
            "icon": "assets/icons/avatar/%s.png" % eid,
            "hasIcon": (WIKI / "assets" / "icons" / "avatar" / (eid + ".png")).exists(),
            "stats": stats,
        })
    # 确定性排序（§3）：paths/elements 按条目数降序、同数按官方序；items 按 paths 分组、组内 name 升序
    def _count_key(seq, official):
        return lambda x: (-sum(1 for i in items if i[seq] == x),
                          official.index(x) if x in official else len(official))
    paths = sorted({i["path"] for i in items}, key=_count_key("path", OFFICIAL_PATH_ORDER))
    elements = sorted({i["element"] for i in items}, key=_count_key("element", OFFICIAL_ELEMENT_ORDER))
    order = {p: k for k, p in enumerate(paths)}
    items.sort(key=lambda i: (order[i["path"]], i["name"]))
    rarities = sorted(((r, sum(1 for i in items if i["rarity"] == r))
                       for r in {i["rarity"] for i in items}), key=lambda rc: -rc[1])
    return {"source": "zh_cn/character/**", "count": len(items),
            "paths": paths, "elements": elements,
            "rarities": [[r, c] for r, c in rarities], "items": items}


# ===== 角色详情信息卡（BWIKI 页顶那块） =====
# 取数铁律：全部机械解析自该角色 md 的既有表格，不编造任何角色数据。
# 与 parse_characters 同源的两个实测坑：
#   ① `## 基本信息` 区里的 `### 配音演员` 子表须截断；
#   ② 表头行 `| 属性 | 值 |` 与真字段 `| 属性 | 雷 |` 同名，必须丢弃「值 == 值」的行。
RARITY_STAR = {"五星": 5, "四星": 4}     # 中文星级 → ★ 个数（表格里稀有度实际写的是 ★★…）
STAR_LABEL = {5: "五星", 4: "四星"}      # ★ 个数 → 面板/卡片统一使用的星级文案
CINFO_STAT_ROWS = (("生命值", "基础生命值"), ("攻击力", "基础攻击力"), ("防御力", "基础防御力"),
                   ("速度", "基础速度"), ("能量上限", "能量上限"))


def _md_section_fields(md, heading):
    """取 `## <heading>` 小节内的 `| k | v |` 字段表；截断到下一个 ### / ## / ---。
    小节不存在返回 None；表头行（值 == "值"）丢弃。"""
    m = re.search(r"^##\s*" + heading + r"[^\n]*$", md, re.M)
    if not m:
        return None
    seg = md[m.end():]
    cut = re.search(r"^### |^## |^---+", seg, re.M)
    if cut:
        seg = seg[:cut.start()]
    fields = {}
    for row in re.finditer(r"^\| ([^|]+) \| ([^|]*) \|", seg, re.M):
        k, v = row.group(1).strip(), row.group(2).strip()
        if v == "值":
            continue
        fields[k] = v
    return fields


# Lv.80 数值表的 5 列（键名与表格左列**逐字一致**；`嘲讽` 不是展示列，不取）
LV80_STAT_KEYS = ("基础生命值", "基础攻击力", "基础防御力", "基础速度", "能量上限")


def _lv80_stats(md):
    """`## 基础属性（Lv.80）` 表 → {键: [显示文本, 纯数字串]}（键固定为 LV80_STAT_KEYS）。

    显示文本保留源文件原样（如 `1,319`，千分位不动）；纯数字串去逗号供前端排序。
    取值按**键名白名单**而非「丢弃表头行」：该表表头是 `| 属性 | 数值 |`，"数值" ≠ "值"，
    漏网后也不会污染这 5 个键。
    解析不到、或值不是纯数字（实测 1 例：阿哈的 `待补充（…不使用能量…）`）→ ["", ""]，
    不编造、不填 0。"""
    try:
        base = _md_section_fields(md, "基础属性") or {}
    except Exception:                    # 任何解析异常都只等于「这 5 项没数据」
        base = {}
    out = {}
    for key in LV80_STAT_KEYS:
        text = re.sub(r"\s+", "", base.get(key, ""))
        num = re.sub(r"[,，]", "", text)
        if not num.isdigit():            # 空串 / 散文 / 带单位的值 → 视为缺值
            text, num = "", ""
        out[key] = [text, num]
    return out


def parse_character_info(md, rel):
    """角色详情 md → 信息卡字段；非角色详情（缺基本信息/命途/属性/稀有度）返回 None。"""
    bi = _md_section_fields(md, "基本信息")
    if not bi:
        return None
    path = bi.get("命途", "").strip()
    element = bi.get("属性", "").strip()
    rarity = bi.get("稀有度", "").strip()
    if not (path and element and rarity):
        return None
    # 星级：优先数 ★；个别源文件若写「五星/四星」则查表兜底
    star = rarity.count("★") or RARITY_STAR.get(rarity, 0)
    # 角色名：H1 `名（属性·命途）` 里 `（` 之前的部分（94/94 与「角色名称」一致）；
    # 无 H1 时退回文件名去掉 `_属性_星级` 后缀（契约允许的二选一）
    m = re.search(r"^#\s+(.+)$", md, re.M)
    name = re.split(r"[（(]", m.group(1).strip())[0].strip() if m else ""
    if not name:
        name = re.sub(r"_[^_]+_[^_]+$", "", rel.rsplit("/", 1)[-1])
    base = _md_section_fields(md, "基础属性") or {}
    stats = [(label, base.get(key, "").strip()) for label, key in CINFO_STAT_ROWS]
    return {
        "name": name, "path": path, "element": element,
        "rarity": rarity, "star": star,
        "camp": bi.get("阵营", "").strip(),
        "stats": [(label, value) for label, value in stats if value],
    }


def character_info_html(info, eid, up):
    """详情页信息卡：图标 + 名称 ★ + 标签 + 字段行 + 基础属性速览。
    零圆角 / 零阴影 / 零渐变：只输出语义结构，样式由 style.css 负责。
    <img> 必须是 class="entity-icon" 且 src 含 assets/icons/ —— verify_site 的 [5]
    只放行图标 <img>，其余一律计入「非图标 img」FAIL。"""
    star = info["star"]
    star_label = STAR_LABEL.get(star, "")
    attrs = (f' data-element="{esc(info["element"])}" data-path="{esc(info["path"])}"'
             f' data-rarity="{star}"')
    portrait = "assets/icons/character/%s.png" % eid
    avatar = "assets/icons/avatar/%s.png" % eid
    if (WIKI / portrait).exists():
        # 优先用 200×280 立绘：BWIKI 信息卡就是立绘压住正文，头像太弱
        figure = (f'<img class="entity-icon cinfo-av cinfo-portrait" src="{up}{portrait}" '
                  f'alt="{esc(info["name"])}" width="200" height="280" loading="lazy">')
    elif (WIKI / avatar).exists():
        figure = (f'<img class="entity-icon cinfo-av" src="{up}{avatar}" alt="{esc(info["name"])}" '
                  f'width="96" height="96" loading="lazy">')
    else:
        figure = '<div class="icon-fallback" style="width:96px;height:96px"></div>'   # 缺图占位（D-015）

    name_line = f'<p class="cinfo-name-line"><span class="cinfo-name">{esc(info["name"])}</span>'
    if star_label:
        name_line += (f'<span class="cinfo-stars" aria-label="{star_label}">'
                      f'{"★" * star}</span>')
    name_line += "</p>"

    tags = [f'<span class="ctag ctag-path">{esc(info["path"])}</span>',
            f'<span class="ctag ctag-el">{esc(info["element"])}</span>']
    if star_label:
        tags.append(f'<span class="ctag ctag-rar">{star_label}</span>')

    rows = [("命途", info["path"]), ("战斗属性", info["element"]),
            ("稀有度", star_label or info["rarity"]), ("阵营", info["camp"])]
    rows_html = "".join(f"<div><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>" for k, v in rows if v)
    stats_html = ""
    if info["stats"]:
        stats_html = '<dl class="cinfo-stats">' + "".join(
            f"<div><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>" for k, v in info["stats"]) + "</dl>"

    return (f'<aside class="cinfo"{attrs}>'
            f'<div class="cinfo-figure">{figure}</div>'
            f'<div class="cinfo-main">{name_line}'
            f'<p class="cinfo-tags">{"".join(tags)}</p>'
            f'<dl class="cinfo-rows">{rows_html}</dl>{stats_html}'
            f'</div></aside>')


def character_panel_html(data, up):
    """渲染角色直达面板：概览条 + 筛选 chips + 视图切换 + 全部卡片 + Lv.80 数值表。
    全部服务端静态输出：无 JS 时只有卡片视图（表格 hidden），筛选/跳转照常可用。"""
    if not data or not data.get("items"):
        return ""
    items = data["items"]
    count = len(items)
    five = sum(1 for i in items if i["star"] == 5)
    four = count - five

    meta = (f'<p class="cp-meta">角色 <b>{count}</b> · 命途 <b>{len(data["paths"])}</b> · '
            f'属性 <b>{len(data["elements"])}</b> · 五星 <b>{five}</b> / 四星 <b>{four}</b></p>')

    def count_of(group, value):
        """该组该值下的角色数（命途/属性/星级**各自独立**统计，不是交叉筛选后的数）。"""
        if group == "path":
            return sum(1 for i in items if i["path"] == value)
        if group == "element":
            return sum(1 for i in items if i["element"] == value)
        if group == "rarity":
            return sum(1 for i in items if i["star"] == RARITY_STAR.get(value, 0))
        return 0

    def chips(group, label, values):
        # 计数只加 <span class="chip-n"> 子节点：data-group / data-value / aria-pressed 三个
        # 契约属性与既有顺序**原样保留**（wiki/assets/character-panel.js 依赖它们）。
        def chip(value, text):
            pressed = "true" if value == "" else "false"
            n = count if value == "" else count_of(group, value)   # 「全部」= 角色总数
            return (f'<button type="button" class="chip" data-group="{group}" '
                    f'data-value="{esc(value)}" aria-pressed="{pressed}">'
                    f'{esc(text)}<span class="chip-n">{n}</span></button>')
        allb = chip("", "全部")
        rest = "".join(chip(v, v) for v in values)
        return (f'<span class="cp-label">{esc(label)}</span>'
                f'<div class="cp-filters" role="group" aria-label="{esc(label)}筛选">{allb}{rest}</div>')

    f_path = chips("path", "命途", data["paths"])
    f_elem = chips("element", "属性", data["elements"])
    f_rar = chips("rarity", "星级", ["五星", "四星"])

    cards = []
    for i in items:
        href = "%spages/%s" % (up, urlq(i["url"]))
        if i["hasIcon"]:
            img = (f'<img class="cicon" src="{up}{i["icon"]}" alt="{esc(i["h1"])}" '
                   f'loading="lazy" width="96" height="96">')
        else:
            img = '<div class="icon-fallback cicon-fb"></div>'   # 缺图占位（D-015）
        cards.append(
            f'<li class="citem" data-path="{esc(i["path"])}" data-element="{esc(i["element"])}" '
            f'data-rarity="{"五星" if i["star"] == 5 else "四星"}">'
            f'<a class="ccard" href="{href}" aria-label="{esc(i["h1"])}">{img}'
            f'<span class="cname">{esc(i["name"])}</span>'
            f'<span class="csub">{esc(i["element"])}·{esc(i["path"])}</span>'
            f'<span class="cstar">{esc(i["rarity"])}</span></a></li>')
    grid = f'<ul class="cgrid" aria-label="角色直达面板（全部 {count} 个角色）">{"".join(cards)}</ul>'

    # 视图切换条（DOM 契约：位于 .cgrid 之前）。静态输出默认「卡片」视图 → 表格带 hidden；
    # 无 JS 时表格保持 hidden，用户仍能用卡片完成一切。
    views = ('<div class="cp-views" role="group" aria-label="视图切换">'
             '<button type="button" class="chip cp-view" data-view="cards" aria-pressed="true">卡片</button>'
             '<button type="button" class="chip cp-view" data-view="table" aria-pressed="false">表格</button>'
             '</div>')

    # Lv.80 数值表：行序 = items 既有顺序（服务端不排序，排序交给 JS）。
    # 表头 5 个数值列与 LV80_STAT_KEYS 同序：生命值/攻击力/防御力/速度/能量上限；
    # data-v 是去千分位的纯数字串（空串 = 缺值），单元格文本保留源文件原样（如 `1,319`）。
    thead = ('<thead><tr><th scope="col">名称</th><th scope="col">稀有度</th>'
             '<th scope="col">命途</th><th scope="col">属性</th>'
             '<th scope="col" class="num" data-sort="num" aria-sort="none">生命值</th>'
             '<th scope="col" class="num" data-sort="num" aria-sort="none">攻击力</th>'
             '<th scope="col" class="num" data-sort="num" aria-sort="none">防御力</th>'
             '<th scope="col" class="num" data-sort="num" aria-sort="none">速度</th>'
             '<th scope="col" class="num" data-sort="num" aria-sort="none">能量上限</th></tr></thead>')
    trows = []
    for i in items:
        href = "%spages/%s" % (up, urlq(i["url"]))
        st = i.get("stats") or {}
        rarity_label = "五星" if i["star"] == 5 else "四星"     # 与 li.citem 的 data-rarity 一致
        cells = []
        for key in LV80_STAT_KEYS:
            text, num = st.get(key) or ("", "")
            if num:
                cells.append(f'<td class="num" data-v="{num}">{esc(text)}</td>')
            else:
                cells.append('<td class="num" data-v="">—</td>')   # 缺值：U+2014 破折号
        trows.append(
            f'<tr class="crow" data-path="{esc(i["path"])}" data-element="{esc(i["element"])}" '
            f'data-rarity="{rarity_label}">'
            f'<td><a href="{href}">{esc(i["name"])}</a></td>'
            f'<td>{esc(rarity_label)}</td><td>{esc(i["path"])}</td><td>{esc(i["element"])}</td>'
            f'{"".join(cells)}</tr>')
    table = ('<table class="ctable" id="cp-table" hidden>'
             '<caption class="ctable-cap">角色数值速览（Lv.80）· 点击表头排序</caption>'
             + thead + '<tbody>' + "".join(trows) + '</tbody></table>')

    return (f'<section class="cpanel mv" id="character-panel" aria-label="角色直达面板">'
            f'<h2 class="cp-h2">角色直达面板</h2>{meta}'
            f'<div class="cp-row">{f_path}</div>'
            f'<div class="cp-row">{f_elem}</div>'
            f'<div class="cp-row">{f_rar}'
            f'<span class="cp-count" id="cp-count" aria-live="polite">显示 {count} / {count}</span>'
            f'<button type="button" class="chip cp-reset" id="cp-reset">重置</button></div>'
            f'{views}{grid}{table}'
            f'<noscript><p class="cp-noscript">筛选需 JavaScript；下方全部 {count} 个角色可直接点击进入详情。</p></noscript>'
            f'</section>')


def main():
    global PAGE_SET, SRC2KEY
    if PAGES.exists(): shutil.rmtree(PAGES)
    PAGES.mkdir(parents=True); DATA.mkdir(parents=True, exist_ok=True)
    files = sorted(SRC.rglob("*.md"))
    rel_paths = [(p, str(p.relative_to(SRC).with_suffix("")).replace(os.sep,"/")) for p in files]
    # 源路径(去.md) → 页面键：有数值实体ID则用 <目录>/<ID>，否则保留原相对路径
    SRC2KEY = {}
    for p, rel in rel_paths:
        head = p.read_text(encoding="utf-8", errors="ignore")[:2048]
        m = re.search(r"^>\s*实体ID[：:]\s*([0-9]+)\s*$", head, re.M)
        if m:
            d = rel.rsplit("/", 1)[0] if "/" in rel else ""
            key = (d + "/" + m.group(1)) if d else m.group(1)
        else:
            key = rel
        SRC2KEY[rel] = key
    # 冲突保护：同 key 重复则后者退回原文件名并告警
    _seen = {}
    for rel, key in list(SRC2KEY.items()):
        if key in _seen:
            print(f"WARN key conflict: {rel} vs {_seen[key]} -> keep filename for {rel}")
            SRC2KEY[rel] = rel
        else:
            _seen[key] = rel
    # 第一遍：填充 PAGE_SET
    PAGE_SET = set(SRC2KEY.values())
    # ---- 剧情时间线：解析失败则静默降级（不插容器），构建照常成功（对齐 D-044）----
    tl_units = parse_main_quest_timeline()
    if tl_units:
        TIMELINE_DATA.write_text(
            "window.TIMELINE = " + json.dumps(
                {"source": TIMELINE_SRC + ".md", "count": len(tl_units), "units": tl_units},
                ensure_ascii=False) + ";", encoding="utf-8")
        print("时间线: %d 个单元（数据源 %s.md）" % (len(tl_units), TIMELINE_SRC))
    else:
        print("WARN 时间线: 未能从 %s.md 解析到任何单元 → 不插入时间线容器" % TIMELINE_SRC)

    # ---- 角色直达面板（W-4.6-94）：数据文件先写，供页面注入与 [15] 校验 ----
    char_data = parse_characters()
    if char_data and char_data["items"]:
        CHARACTERS_DATA.write_text(
            "window.CHARACTERS = " + json.dumps(char_data, ensure_ascii=False) + ";",
            encoding="utf-8")
        print("角色面板: %d 个角色 | 命途 %d | 属性 %d | 无图 %d"
              % (char_data["count"], len(char_data["paths"]), len(char_data["elements"]),
                 sum(1 for i in char_data["items"] if not i["hasIcon"])))
    else:
        print("WARN 角色面板: 未从 zh_cn/character/** 解析到任何角色 → 不注入面板")

    titles = []
    stat_versions = {}
    stat_recent = []
    for idx, (p, rel) in enumerate(rel_paths):
        md = p.read_text(encoding="utf-8", errors="ignore").lstrip("\ufeff")
        meta, body = parse_meta(md)
        _first = md.split("\n", 1)[0].strip()
        if _first.startswith("# "):
            title = _first[2:].strip()
        else:
            # 首行不是 H1（如 quest/剧情文本 下的 `> 来源：…`）→ 退回文件名，去掉尾部 _数字
            title = re.sub(r"_\d+$", "", rel.split("/")[-1]) or rel
        body = re.sub(r"^#\s+.*\n", "", body, count=1)
        parts = rel.split("/")
        depth = len(parts)
        up = "../" * depth
        crumbs = '<a href="'+up+'index.html">首页</a> / '
        crumbs += " / ".join(f"<span>{esc(x)}</span>" for x in parts[:-1])
        crumbs += f" / <strong>{esc(parts[-1])}</strong>"
        prev_nxt = ""
        if idx > 0:
            pr = rel_paths[idx-1][1]; pt = pr.split("/")[-1]; prk = SRC2KEY[pr]
            prev_nxt += f'<a class="navprev" href="{up}pages/{urlq(prk)}.html">← {esc(pt)}</a>'
        else: prev_nxt += '<span class="navprev"></span>'
        if idx < len(rel_paths)-1:
            nr = rel_paths[idx+1][1]; nt = nr.split("/")[-1]; nrk = SRC2KEY[nr]
            prev_nxt += f'<a class="navnext" href="{up}pages/{urlq(nrk)}.html">{esc(nt)} →</a>'
        else: prev_nxt += '<span class="navnext"></span>'
        meta_html = '<div class="meta mv" style="--i:3">'+"".join(f"<div><b>{esc(k)}:</b> {esc(v)}</div>" for k,v in meta.items())+"</div>" if meta else ""
        icon_html = inject_icon(meta, rel, depth, title)
        # 角色详情页（character/<命途>/<文件> 且含 `> 实体ID：<数字>`）：图标之后追加信息卡。
        # 其它页面（物品/光锥/遗器/…）走原路径，输出与改动前逐字节一致。
        if parts[0] == "character":
            m_eid = re.match(r"^(\d+)$", (meta.get("实体ID") or "").strip())
            info = parse_character_info(md, rel) if m_eid else None
            if info:
                # 信息卡自带立绘 → 取代旧的 entity-card，避免同页出现重复头像
                icon_html = character_info_html(info, m_eid.group(1), up)
        sidenav = sidenav_html(up, parts[0])
        # 仅剧情索引页插入时间线（静态渲染；JS 只做增量增强）
        extra_top = extra_scripts = extra_head = ""
        if rel == TIMELINE_SRC.rsplit("/", 1)[0] + "/索引" and tl_units:
            extra_top = timeline_html(tl_units, up)
            extra_scripts = f'<script src="{up}assets/timeline.js"></script>'
        # 仅角色总索引页插入直达面板（W-4.6-94）；head 内 <noscript><style> 只在此处合规
        if rel == CHAR_PANEL_PAGE and char_data and char_data["items"]:
            extra_head = '<noscript><style>.cp-filters{display:none}</style></noscript>'
            extra_top += character_panel_html(char_data, up)
            extra_scripts += f'<script src="{up}assets/character-panel.js" defer></script>'
        rendered_body = md_to_html(body, depth, rel)
        toc_html = page_toc(rendered_body)
        doc = f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} — HSR Wiki</title>
<link rel="stylesheet" href="{up}assets/style.css">
{extra_head}</head><body>
<div class="topbar"><button id="theme-toggle" class="theme-toggle" type="button">跟随系统</button></div>
<nav class="crumbs">{crumbs}</nav>
{sidenav}
<main>
<h1 class="mv" style="--i:0">{esc(title)}</h1>
{icon_html}
{extra_top}
{toc_html}
<div class="prose mv" style="--i:2">
{rendered_body}
</div>
{meta_html}
<nav class="pager">{prev_nxt}</nav>
<footer class="site-footer">© 米哈游版权所有 · 本站为非官方、非商业同人整理，与 HoYoverse 无关联 · 由 AGPL-3.0 项目（许可仅覆盖代码与编排）hsr-knowledge-base 生成 · 图标数据来自 StarRailRes（AGPL-3.0） · <a class="fb-link" href="https://github.com/ganmayou2333/hsr-knowledge-base/issues/new?title={urlq('[错误反馈] ' + title)}&body={urlq('源文件：data/zh_cn/' + rel)}">报告本页错误</a></footer>
</main>
<script src="{up}assets/theme.js"></script>
{extra_scripts}
</body></html>"""
        key = SRC2KEY[rel]
        outp = (PAGES / key.replace("/", os.sep)).with_suffix(".html")
        outp.parent.mkdir(parents=True, exist_ok=True)
        outp.write_text(doc, encoding="utf-8")
        titles.append({"path": key+".html", "title": title, "category": parts[0] if len(parts)>1 else "", "lang":"zh_cn", "summary": search_summary(body)})
        # ---- 首页仪表盘统计（W-4.6-87）：数据版本分布 + 最新收录 ----
        m_c = re.search(r"^>\s*创建时间[：:]\s*(.+?)\s*$", md, re.M)
        m_u = re.search(r"^>\s*更新时间[：:]\s*(.+?)\s*$", md, re.M)
        v_raw = (meta.get("数据版本") or "").strip()
        m_v = re.match(r"^([0-9]+\.[0-9]+)", v_raw)
        if m_v:
            stat_versions[m_v.group(1)] = stat_versions.get(m_v.group(1), 0) + 1
        if m_u:
            _cat = parts[0] if len(parts) > 1 else ""
            stat_recent.append({
                "path": key + ".html",
                "title": title,
                "category": _cat,
                # 分类显示名复用 SIDENAV 的既有标签，避免出现裸目录名（items / stages）
                "categoryLabel": DIR_LABEL.get(_cat, _cat),
                "updated": m_u.group(1),
                "created": m_c.group(1) if m_c else "",
            })

    # 死链统计
    link_report = {"total":0, "dead":0, "missing":0, "dead_list":[], "missing_list":[]}
    for htmlf in PAGES.rglob("*.html"):
        rel = str(htmlf.relative_to(PAGES)).replace(os.sep,"/")
        content = htmlf.read_text(encoding="utf-8")
        for m in re.finditer(r'<a href="[^"]*pages/([^"]+\.html)"( class="dead")?>([^<]+)</a>', content):
            link_report["total"] += 1
            target_decoded = urllib.parse.unquote(m.group(1))
            if m.group(2):
                link_report["dead"] += 1
                link_report["dead_list"].append({"source": rel, "target": target_decoded, "text": m.group(3)})
        for m in re.finditer(r'<span class="missing"[^>]*>([^<]*)', content):
            link_report["missing"] += 1
            if len(link_report["missing_list"]) < 100:
                link_report["missing_list"].append({"source": rel, "text": m.group(1)})

    (DATA/"titles.js").write_text("window.TITLES = "+json.dumps(titles,ensure_ascii=False)+";", encoding="utf-8")

    # ---- 首页仪表盘数据（W-4.6-87）----
    # 「最新收录」按 `> 更新时间：` 倒序（字符串比较即等价于时间比较：YYYY-MM-DD HH:mm）
    stat_recent.sort(key=lambda r: r["updated"], reverse=True)
    # 注意口径：出现最多的版本（4.5）≠ 库内最新版本（4.6）。首页显示「库内最高版本」，
    # 并把完整分布一并输出，避免单值造成误读（README 的基线口径为 4.6）。
    def _verkey(v):
        return tuple(int(x) for x in v.split("."))
    stats = {
        "generated": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "pages": len(titles),
        "lang": "zh_cn",
        "versions": dict(sorted(stat_versions.items(), key=lambda kv: (-kv[1], kv[0]))),
        "latestVersion": (max(stat_versions, key=_verkey) if stat_versions else ""),
        "versionedPages": sum(stat_versions.values()),
        "datedPages": len(stat_recent),
        "updatedMax": (stat_recent[0]["updated"] if stat_recent else ""),
        "recent": stat_recent[:RECENT_N],
    }
    STATS_DATA.write_text("window.STATS = "+json.dumps(stats,ensure_ascii=False)+";", encoding="utf-8")
    print("首页统计: 页 %d | 库内最高版本 %s | 版本分布 %s | 带日期页 %d | 最近更新 %s | 最新收录 %d 条"
          % (stats["pages"], stats["latestVersion"] or "（无）", stats["versions"] or "（无）",
             stats["datedPages"], stats["updatedMax"] or "（无）", len(stats["recent"])))
    (DATA/"link_report.json").write_text(json.dumps(link_report,ensure_ascii=False,indent=2), encoding="utf-8")
    (DATA/"link_report.js").write_text("window.LINK_REPORT = "+json.dumps(link_report,ensure_ascii=False)+";", encoding="utf-8")
    print(f"生成页面: {len(rel_paths)}")
    print(f"总链接: {link_report['total']}, 死链: {link_report['dead']}")
    print(f"未收录(降级为纯文本): {link_report['missing']} 处")

if __name__ == "__main__":
    main()
