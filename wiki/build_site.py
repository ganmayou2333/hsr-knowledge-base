# -*- coding: utf-8 -*-
"""
build_site.py — 用新生成系统产出站点内容树（VitePress）。

职责：把 data/<lang>/**/*.md 变成新站的 content 树，并保住既有 URL 空间：
  - 有实体ID 的详情页 → pages/<实体ID>.md（对应 /pages/<id>.html，8,486 条入链依赖它）
  - 无实体ID 的页面   → pages/<原相对路径>.md
Obsidian 双链 [[data/<lang>/<路径>\|显示名]] 解析为标准链接，指向解析后的目标地址。
规模数字按实测生成，不手写（ADR-0011）。零外部依赖。
"""
import argparse
import json
import os
import pathlib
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
SPLIT_RE = re.compile(r"\\?\|")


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


def build_map(pages):
    """源相对路径 → 页面键。有实体ID的用 <分类>/<ID>，与现有生成器一致；
    键冲突时回退到原相对路径（现有生成器同一口径），避免丢页。"""
    mapping = {}
    used = {}
    dup = []
    for _, rel, eid in pages:
        key = "pages/%s/%s" % (rel.split("/")[0], eid) if eid else "pages/%s" % rel
        if key in used:
            dup.append((rel, key))
            key = rel
        used[key] = rel
        mapping[rel] = key
    return mapping, dup


def rewrite(text, lang, mapping, stats, current_rel):
    prefix = "data/%s/" % lang
    base_dir = current_rel.rsplit("/", 1)[0] if "/" in current_rel else ""

    def lookup(rel):
        if rel in mapping:
            return mapping[rel]
        # 相对当前页目录解析（与现有生成器同一口径）
        cand = "%s/%s" % (base_dir, rel) if base_dir else rel
        cand = os.path.normpath(cand).replace("\\", "/")
        return mapping.get(cand)

    def repl(m):
        parts = SPLIT_RE.split(m.group(1), maxsplit=1)
        target = parts[0].strip()
        label = parts[1].strip() if len(parts) > 1 else ""
        if target.startswith(prefix):
            rel = target[len(prefix):]
        elif target.startswith("data/"):
            rel = target[len("data/"):]
            if "/" in rel:
                rel = rel.split("/", 1)[1]
        else:
            rel = target
        key = lookup(rel)
        if not key:
            stats["unresolved"] += 1
            return m.group(0)
        stats["resolved"] += 1
        text_label = label if label else rel.split("/")[-1]
        return "[%s](/%s.html)" % (text_label, key)

    text = WIKILINK_RE.sub(repl, text)
    # VitePress 会把 {{ }} 当作 Vue 插值求值；数据里的双花括号需转义为实体，否则构建报错。
    text = text.replace("{{", "&#123;&#123;").replace("}}", "&#125;&#125;")
    return text


def write_site(lang, pages, mapping, stats):
    out_root = BUILD / lang
    for md, rel, eid in pages:
        key = mapping[rel]
        dst = out_root / (key + ".md")
        dst.parent.mkdir(parents=True, exist_ok=True)
        text = md.read_text(encoding="utf-8", errors="ignore")
        dst.write_text(rewrite(text, lang, mapping, stats, rel), encoding="utf-8", newline="")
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


def write_home(lang, pages, mapping, stats):
    base = DATA / lang
    cats = []
    if base.exists():
        for d in sorted(base.iterdir()):
            if d.is_dir():
                cats.append((d.name, sum(1 for _ in d.rglob("*.md"))))
    lines = ["---", "layout: home", "---", "", "# %s 知识库" % lang, "", "| 分类 | 页面数 |", "|---|---|"]
    for name, n in cats:
        idx = mapping.get(name)
        link = "[%s](/%s.html)" % (name, idx) if idx else name
        lines.append("| %s | %d |" % (link, n))
    lines += ["", "合计 %d 页，其中 %d 页带实体ID。" % (stats["pages"], stats["id_pages"]), ""]
    (BUILD / lang / "index.md").parent.mkdir(parents=True, exist_ok=True)
    (BUILD / lang / "index.md").write_text("\n".join(lines), encoding="utf-8", newline="")


def write_config(lang, pages, mapping):
    base = DATA / lang
    groups = []
    if base.exists():
        for d in sorted(base.iterdir()):
            if not d.is_dir():
                continue
            items = []
            idx = mapping.get(d.name)
            if idx:
                items.append({"text": d.name, "link": "/%s.html" % idx})
            for sub in sorted(d.iterdir()):
                if sub.is_dir():
                    k = mapping.get("%s/%s" % (d.name, sub.name))
                    if k:
                        items.append({"text": sub.name, "link": "/%s.html" % k})
            if items:
                groups.append({"text": d.name, "items": items})
    config = {
        "title": "%s 知识库" % lang,
        "description": "由新生成系统产出",
        "lang": "zh-CN" if lang == "zh_cn" else lang,
        "base": "/" if lang == "zh_cn" else "/%s/" % lang,
        "cleanUrls": False,
        "ignoreDeadLinks": False,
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
    vp = BUILD / lang / ".vitepress"
    vp.mkdir(parents=True, exist_ok=True)
    body = "import {defineConfig} from 'vitepress'\n\nexport default defineConfig(" + json.dumps(config, ensure_ascii=False, indent=2) + ")\n"
    (vp / "config.mjs").write_text(body, encoding="utf-8", newline="")
    shutil.copytree(THEME, vp / "theme", dirs_exist_ok=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", default="zh_cn")
    args = ap.parse_args()
    lang = args.lang
    pages = collect(lang)
    if not pages:
        print("[build_site] data/%s 下没有 .md" % lang)
        return 1
    mapping, dup = build_map(pages)
    stats = {"pages": 0, "id_pages": 0, "resolved": 0, "unresolved": 0, "icons": 0}
    if BUILD.exists():
        shutil.rmtree(BUILD)
    write_site(lang, pages, mapping, stats)
    write_home(lang, pages, mapping, stats)
    write_config(lang, pages, mapping)
    print("[build_site] %s: 页面 %d（带实体ID %d）、双链解析 %d、未解析 %d、注入图标 %d" % (lang, stats["pages"], stats["id_pages"], stats["resolved"], stats["unresolved"], stats["icons"]))
    if dup:
        print("[build_site] 输出路径冲突 %d 处：%s" % (len(dup), dup[:5]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
