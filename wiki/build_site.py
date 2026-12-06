# -*- coding: utf-8 -*-
r"""
build_site.py — 用新生成系统产出站点内容树（VitePress）。

职责：把 data/<lang>/**/*.md 变成新站的 content 树，并保住既有 URL 空间：
  - 有实体ID 的详情页 → pages/<所在目录>/<实体ID>.md
    （与旧站 /pages/items/Mission/Mission/140488.html 同构，8,486 条入链依赖它）
  - 无实体ID 的页面   → pages/<原相对路径>.md
Obsidian 双链 [[data/<lang>/<路径>\|显示名]] 解析为标准链接，指向解析后的目标地址。
规模数字按实测生成，不手写（ADR-0011）。零外部依赖。
"""
import argparse
import json
import os
import pathlib
import subprocess
from urllib.parse import quote
import re
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
BUILD = ROOT / "wiki" / "_content"
THEME = ROOT / "wiki" / "vitepress-theme"
ICONS = ROOT / "wiki" / "assets" / "icons"

ID_RE = re.compile(r"^>\s*实体ID[:：]\s*(\d+)\s*$", re.M)
WIKILINK_RE = re.compile(r"\[\[([^\[\]]+?)\]\]")
MD_LINK_RE = re.compile(r"(?<!!)\[([^\]\n]+?)\]\(([^)\s]+)(?:\s+&quot;[^&quot;]*&quot;)?\)")
SPLIT_RE = re.compile(r"\\?\|")


def urlq(path):
    """URL 编码路径：中文与特殊字符需编码，否则与产物路径对不上（与现有生成器同一口径）。"""
    return quote(path, safe="/")


# Vite 把 "#" 当作 URL 的 fragment 分隔符：源文件名带 "#" 时，VitePress 生成的
# .temp 模块名会被截断，resolvePageImports 读到 undefined.imports，整站构建直接崩。
# 源文件名改用安全 slug（"#" → "-"），旧 URL 由 public/ 下的重定向页兜住。
SAFE_SLUG_MAP = {"#": "-"}


def safe_slug(key):
    """把页面键里的 "#" 换成 "-"，得到 VitePress 能安全处理的源文件名。"""
    for bad, good in SAFE_SLUG_MAP.items():
        key = key.replace(bad, good)
    return key


REDIRECT_HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta http-equiv="refresh" content="0; url=%(target)s">
<link rel="canonical" href="%(target)s">
<title>页面已迁移</title>
</head>
<body>
<p>本页已迁移到 <a href="%(target)s">%(target)s</a>。</p>
</body>
</html>
"""


def collect(lang):
    base = DATA / lang
    out = []
    if not base.exists():
        return out
    for md in sorted(base.rglob("*.md")):
        rel = md.relative_to(base).with_suffix("")
        text = md.read_text(encoding="utf-8", errors="ignore")
        m = ID_RE.search(text)
        out.append((md, rel.as_posix(), m.group(1) if m else None))
    return out


_ZH_INDEX = {}


def zh_index():
    """zh_cn 的 源相对路径→实体ID 与 实体ID→页面键 索引。

    多语言数据里的双链仍指向 data/zh_cn/…（源文件名是简体），而各语言目录下的
    文件名已本地化，同名路径基本不存在。跨语言解析靠实体ID 对齐：先在 zh_cn 找到
    目标实体的 ID，再用同一 ID 在当前语言里定位页面。
    """
    if not _ZH_INDEX:
        rel_eid = {}
        eid_key = {}
        for _, rel, eid in collect("zh_cn"):
            if not eid:
                continue
            rel_eid[rel] = eid
            d = rel.rsplit("/", 1)[0] if "/" in rel else ""
            eid_key.setdefault(eid, "%s/%s" % (d, eid))
        _ZH_INDEX["rel_eid"] = rel_eid
        _ZH_INDEX["eid_key"] = eid_key
    return _ZH_INDEX["rel_eid"], _ZH_INDEX["eid_key"]


def build_map(pages):
    """源相对路径 → 页面键。有实体ID的用 <所在目录>/<ID>，与现有生成器同一口径。

    目录层级必须保留：线上旧站实体页在 /pages/items/Mission/Mission/140488.html，
    若按顶层分类扁平化成 /pages/items/140488.html，全部实体页的旧 URL 都会 404，
    且不同子目录的同名 ID 会撞成同一个输出路径。实测旧口径下键冲突为 0。
    键冲突时回退到原相对路径（现有生成器同一口径），避免丢页。
    """
    mapping = {}
    used = {}
    dup = []
    legacy = {}
    for _, rel, eid in pages:
        d = rel.rsplit("/", 1)[0] if "/" in rel else ""
        key = "%s/%s" % (d, eid) if eid else rel
        raw = key
        key = safe_slug(key)
        if key in used:
            dup.append((rel, key))
            key = safe_slug(rel)
        used[key] = rel
        mapping[rel] = key
        if raw != key:
            legacy[raw] = key
    return mapping, dup, legacy


def rewrite(text, lang, mapping, stats, current_rel, top_dirs, page_set, id_map, base="/"):
    """与现有生成器同一口径解析链接：
    1) 剥 .md 与 data/<lang>/ 前缀；
    2) 目标不以顶层分类开头时，按当前页所在目录拼接（相对路径）；
    3) 映射到页面键（<分类>/<实体ID>）；
    4) 跨语言目标（data/zh_cn/…）按实体ID 在当前语言里定位；
    5) 目标不在本次构建范围内时降级为「本站未收录」文本，不产生死链（死链为 0 是硬红线）。"""
    prefix = "data/%s/" % lang
    base_dir = current_rel.rsplit("/", 1)[0] if "/" in current_rel else ""
    zh_rel_eid, zh_eid_key = zh_index()

    def resolve(target):
        t = target.strip()
        # Obsidian 源里管道符写作 \| ，去掉转义用的反斜杠
        t = t.rstrip("\\").strip()
        if t.endswith(".md"):
            t = t[:-3]
        # 跨语言目标：源路径固定指向 data/zh_cn/…，靠实体ID 在本语言里定位
        # zh_cn 自身按本地路径解析（它就是源语言）
        if lang != "zh_cn":
            for zp in ("data/zh_cn/", "zh_cn/"):
                if t.startswith(zp):
                    zeid = zh_rel_eid.get(t[len(zp):])
                    if zeid and zeid in id_map:
                        return id_map[zeid]
                    return t
        if t.startswith(prefix):
            t = t[len(prefix):]
        if not t.startswith(top_dirs):
            t = (base_dir + "/" + t).replace("//", "/") if base_dir else t
        return mapping.get(t, t)

    def repl_md(m):
        """标准 Markdown 内链 [文字](路径.md) → .html 内链；外链原样保留。"""
        label = m.group(1)
        target = m.group(2).strip()
        if target.startswith("http") or target.startswith("#") or target.startswith("mailto:"):
            return m.group(0)
        key = resolve(target)
        if key not in page_set:
            stats["unresolved"] += 1
            return ('<span class="missing" title="本站未收录该页面">%s<span class="missing-note">（本站未收录）</span></span>' % label)
        stats["resolved"] += 1
        # 不写 base 前缀：VitePress 渲染时会给站内链接自动加 base
        return "[%s](/pages/%s.html)" % (label, urlq(key))

    def repl(m):
        parts = SPLIT_RE.split(m.group(1), maxsplit=1)
        target = parts[0].strip()
        label = parts[1].strip() if len(parts) > 1 else ""
        if not target:
            return "<span>%s</span>" % label
        key = resolve(target)
        if key not in page_set:
            stats["unresolved"] += 1
            return ('<span class="missing" title="本站未收录该页面">%s<span class="missing-note">（本站未收录）</span></span>' % (label or target))
        stats["resolved"] += 1
        text_label = label if label else key.split("/")[-1]
        return "[%s](/pages/%s.html)" % (text_label, urlq(key))

    text = MD_LINK_RE.sub(repl_md, text)
    text = WIKILINK_RE.sub(repl, text)
    # VitePress 会把 {{ }} 当作 Vue 插值求值；数据里的双花括号需转义为实体，否则构建报错。
    text = text.replace("{{", "&#123;&#123;").replace("}}", "&#125;&#125;")
    return text


def write_site(lang, pages, mapping, stats, top_dirs, page_set, id_map, base="/"):
    out_root = BUILD / lang
    for md, rel, eid in pages:
        key = mapping[rel]
        dst = out_root / ("pages/" + key + ".md")
        dst.parent.mkdir(parents=True, exist_ok=True)
        text = md.read_text(encoding="utf-8", errors="ignore")
        dst.write_text(rewrite(text, lang, mapping, stats, rel, top_dirs, page_set, id_map, base), encoding="utf-8", newline="")
        stats["pages"] += 1
        if eid:
            stats["id_pages"] += 1
            for sub in ("avatar", "character", "item", "light_cone", "relic", "curio"):
                icon = ICONS / sub / ("%s.png" % eid)
                if icon.exists():
                    target = out_root / "public" / "assets" / "icons" / sub / ("%s.png" % eid)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(icon, target)
                    stats["icons"] += 1
                    break


def write_legacy_redirects(lang, legacy, base="/"):
    """旧 URL 用 public/ 下的重定向页兜住。

    GitHub Pages 不支持 _redirects；旧站带 "#" 的文件名是靠 URL 里的 %23 还原成
    磁盘上的 "#" 命中的。这里沿用同一口径：public/ 里放同名 .html，
    请求 /pages/.../%7B...%2361%7D.html 会被还原成 pages/.../{TEXTJOIN#61}.html。
    """
    out_root = BUILD / lang / "public" / "pages"
    for raw, new in sorted(legacy.items()):
        dst = out_root / (raw + ".html")
        dst.parent.mkdir(parents=True, exist_ok=True)
        target = "%spages/%s.html" % (base, urlq(new))
        dst.write_text(REDIRECT_HTML % {"target": target}, encoding="utf-8", newline="")


# 语言代码 → 显示名
LANG_NAMES = {
    "zh_cn": "简体中文",
    "zh_tw": "繁體中文",
    "en_us": "English",
    "ja_jp": "日本語",
    "ko_kr": "한국어",
}


# 首页分类入口：显示名 → 分类目录名 → 索引页源路径
HOME_CATEGORIES = [
    ("character", "角色"),
    ("lightcone", "光锥"),
    ("relic", "遗器"),
    ("items", "物品"),
    ("simulated", "模拟宇宙"),
    ("quest", "剧情"),
    ("events", "活动"),
    ("enemies", "敌人"),
    ("stages", "关卡"),
    ("rules", "规则"),
    ("worldview", "世界观"),
]


def write_home(lang, pages, mapping, stats):
    """生成首页。


    分类入口按分类目录下的索引页定位（索引页在 zh_cn 里是固定文件名，其他语言

    目录下的文件名随翻译变化，故按目录内第一个 .md 定位该语言的索引页）。
    """
    data_base = DATA / lang
    cats = []
    if data_base.exists():
        for d in sorted(data_base.iterdir()):
            if d.is_dir():
                n = sum(1 for _ in d.rglob("*.md"))
                if n:
                    cats.append((d.name, n))
    # 分类 → 索引页：取该分类下第一层里与分类同名的 .md，没有则取任一页
    index_of = {}
    for name, _n in cats:
        d = data_base / name
        same = d / (name + ".md")
        if same.exists():
            index_of[name] = same.relative_to(data_base).with_suffix("").as_posix()
            continue
        first = sorted(d.glob("*.md"))
        if first:
            index_of[name] = first[0].relative_to(data_base).with_suffix("").as_posix()
    # 主入口取第一个有索引页的分类
    entry = ""
    for cat, _label in HOME_CATEGORIES:
        if cat in index_of:
            entry = "/pages/%s.html" % mapping[index_of[cat]]
            break
    # hero 与 features 必须写在同一个 frontmatter 块里：VitePress 只解析首个
    # --- ... --- 之间的 YAML，闭合之后再写 hero 会被当成正文渲染。
    lines = [
        "---",
        "layout: home",
        "hero:",
        "  name: %s 知识库" % LANG_NAMES.get(lang, lang),
        "  text: 《崩坏：星穹铁道》非官方资料档案",
        "  tagline: 角色、物品、光锥、遗器与剧情时间线，按分类索引逐层查阅。",
        "  actions:",
        "    - theme: brand",
        "      text: 开始浏览",
        "      link: %s" % (entry or "/"),
        "features:",
    ]
    for cat, label in HOME_CATEGORIES:
        if cat not in index_of:
            continue
        n = dict(cats).get(cat, 0)
        lines += [
            "    - title: %s" % label,
            "      link: /pages/%s.html" % mapping[index_of[cat]],
            "      details: %d 页" % n,
        ]
    lines += [
        "---",
        "",
        "## 全部分类",
        "",
        "| 分类 | 页面数 |",
        "|---|---|",
    ]
    for name, n in cats:
        idx = index_of.get(name)
        link = "[%s](/pages/%s.html)" % (name, mapping[idx]) if idx else name
        lines.append("| %s | %d |" % (link, n))
    lines += [
        "",
        "合计 %d 页，其中 %d 页带实体ID。" % (stats["pages"], stats["id_pages"]),
        "",
    ]
    (BUILD / lang / "index.md").parent.mkdir(parents=True, exist_ok=True)
    (BUILD / lang / "index.md").write_text("\n".join(lines), encoding="utf-8", newline="")


def write_config(lang, pages, mapping, base="/"):
    data_base = DATA / lang
    groups = []
    if data_base.exists():
        for d in sorted(data_base.iterdir()):
            if not d.is_dir():
                continue
            items = []
            idx = mapping.get(d.name)
            if idx:
                items.append({"text": d.name, "link": "/pages/%s.html" % idx})
            for sub in sorted(d.iterdir()):
                if sub.is_dir():
                    k = mapping.get("%s/%s" % (d.name, sub.name))
                    if k:
                        items.append({"text": sub.name, "link": "/pages/%s.html" % k})
            if items:
                groups.append({"text": d.name, "items": items})
    config = {
        "title": "%s 知识库" % lang,
        "description": "由新生成系统产出",
        "lang": "zh-CN" if lang == "zh_cn" else lang,
        "base": base,
        "cleanUrls": False,
        "ignoreDeadLinks": False,
        # metaChunk 把站点元数据（页面哈希表与站点数据）抽成共享文件，而不是
        # 逐页内联。默认每个页面都内联一份全站哈希表：站点 6878 页时每页多约
        # 380 KB，五语言产物因此达到 GB 级，GitHub Pages 的 1 GB 产物上限与
        # Cloudflare 的静态资源数量上限都会被顶穿。抽成共享文件后每页只引用它。
        "metaChunk": True,
        # favicon 与主题色：href 必须带 base，多语言镜像时路径才正确
        "head": [
            ["meta", {"name": "theme-color", "content": "#1f6b5c"}],
            ["link", {"rel": "icon", "type": "image/svg+xml", "href": base + "assets/logo.svg"}],
        ],
        "vite": {
            # Vite 默认用 esbuild 做 JS 压缩与转译，它会把 >1 MiB 的 chunk 落到临时
            # 文件再删除；实测在部分 Windows 环境下该删除失败（Access is denied），
            # 整站构建中断。改用 terser 做 JS 压缩（纯 JS 实现，不产生临时文件），
            # 转译目标设为 esnext 不再向下编译。搜索索引体积因此保持在可接受范围。
            "build": {"target": "esnext", "minify": "terser", "cssMinify": "esbuild"},
        },
        "themeConfig": {
            "sidebar": groups,
            "search": {"provider": "local"},
            "outline": {"level": [2, 3], "label": "本页目录"},
            "docFooter": {"prev": "上一篇", "next": "下一篇"},
            "returnToTopLabel": "返回顶部",
            "sidebarMenuLabel": "目录",
            "darkModeSwitchLabel": "深色模式",
        },
    }
    # 图标与 favicon 随产物走：放到 public/assets/ 下，页面引用时带 base
    public_assets = BUILD / lang / "public" / "assets"
    public_assets.mkdir(parents=True, exist_ok=True)
    logo = THEME / "logo.svg"
    if logo.exists():
        shutil.copy2(logo, public_assets / "logo.svg")
    vp = BUILD / lang / ".vitepress"
    vp.mkdir(parents=True, exist_ok=True)
    body = "import {defineConfig} from 'vitepress'\n\nexport default defineConfig(" + json.dumps(config, ensure_ascii=False, indent=2) + ")\n"
    (vp / "config.mjs").write_text(body, encoding="utf-8", newline="")
    shutil.copytree(THEME, vp / "theme", dirs_exist_ok=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", default="zh_cn")
    ap.add_argument("--build", action="store_true",
                    help="产出内容后立刻执行 vitepress build（Windows 上自动用项目内临时目录）")
    ap.add_argument("--base", default=None,
                    help="站点 base 前缀，默认：zh_cn 为 /，其他语言为 /<lang>/")
    ap.add_argument("--out-root", default=None,
                    help="构建产物根目录，默认 wiki/_site；多语言镜像时用它统一摆放")
    args = ap.parse_args()
    lang = args.lang
    pages = collect(lang)
    if not pages:
        print("[build_site] data/%s 下没有 .md" % lang)
        return 1
    mapping, dup, legacy = build_map(pages)
    data_base = DATA / lang
    top_dirs = tuple(sorted(d.name for d in data_base.iterdir() if d.is_dir())) if data_base.exists() else ()
    stats = {"pages": 0, "id_pages": 0, "resolved": 0, "unresolved": 0, "icons": 0}
    # 跨语言解析用：实体ID → 本语言页面键
    id_map = {}
    for _, rel, eid in pages:
        if eid:
            id_map.setdefault(eid, mapping[rel])
    # 非 zh_cn 的站点部署在 base 下的子目录
    site_base = args.base if args.base is not None else ("/" if lang == "zh_cn" else "/%s/" % lang)
    if BUILD.exists():
        shutil.rmtree(BUILD)
    write_site(lang, pages, mapping, stats, top_dirs, set(mapping.values()), id_map, site_base)
    write_legacy_redirects(lang, legacy, site_base)
    write_home(lang, pages, mapping, stats)
    write_config(lang, pages, mapping, site_base)
    print("[build_site] %s: 页面 %d（带实体ID %d）、双链解析 %d、未解析 %d、注入图标 %d" % (lang, stats["pages"], stats["id_pages"], stats["resolved"], stats["unresolved"], stats["icons"]))
    if dup:
        print("[build_site] 输出路径冲突 %d 处：%s" % (len(dup), dup[:5]))
    if args.build:
        return build_vitepress(lang, args.out_root)
    return 0


def build_vitepress(lang, out_root=None):
    """执行 vitepress build。"""
    content = BUILD / lang
    root = pathlib.Path(out_root) if out_root else (ROOT / "wiki" / "_site")
    # zh_cn 放在产物根，其他语言放在同名子目录，与线上目录结构一致
    out = root if lang == "zh_cn" else root / lang
    # Windows 上 npx 是 npx.cmd，subprocess 不会自动解析 .cmd，必须显式指定。
    npx = "npx.cmd" if sys.platform == "win32" else "npx"
    cmd = [npx, "vitepress", "build", str(content), "--outDir", str(out)]
    print("[build_site] %s: vitepress build → %s" % (lang, out))
    proc = subprocess.run(cmd, cwd=str(ROOT))
    if proc.returncode != 0:
        print("[build_site] vitepress 构建失败（退出码 %d）" % proc.returncode)
        return proc.returncode
    html = len(list(out.rglob("*.html")))
    print("[build_site] %s: 构建完成，产物 HTML %d 个" % (lang, html))
    return 0


if __name__ == "__main__":
    sys.exit(main())
