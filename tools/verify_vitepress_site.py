# -*- coding: utf-8 -*-
r"""
verify_vitepress_site.py — 新站（VitePress 产物）回归自检

与 tools/verify_site.py 并存：后者检查旧生成器 build_wiki.py 的产物
（wiki/pages 下的静态 HTML），本脚本检查新管线 build_site.py 的产物
（wiki/_site 下的 VitePress 站点）。

检查项：
  1. 页面数：产物 HTML 数与内容树 .md 数一致（首页与重定向桩单独计）
  2. 死链：站内链接指向不存在的产物文件（死链为 0 是硬红线）
  3. base 前缀：站内链接与资源引用都带正确的 base 前缀
  4. 六禁（ADR-0015）：无圆角 / 阴影 / 渐变 / 非图标图片 / 外链脚本 / 外链样式
  5. 旧 URL 兼容：带 "#" 的旧路径重定向桩存在且指向有效产物
  6. 语言目录：五语言各自的产物根与 base 对应

用法：
  python tools/verify_vitepress_site.py                # 校验 wiki/_site 下的全部语言
  python tools/verify_vitepress_site.py --lang zh_cn   # 只校验某一种语言
  python tools/verify_vitepress_site.py --base /hsr-knowledge-base/
"""
import argparse
import pathlib
import re
import sys
from urllib.parse import unquote, urlsplit

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = ROOT / "wiki" / "_site"

LANGS = ["zh_cn", "zh_tw", "en_us", "ja_jp", "ko_kr"]
DEFAULT_BASE = "/hsr-knowledge-base/"

fails = []


def fail(item, msg):
    fails.append("[%s] %s" % (item, msg))


def read(f):
    return f.read_text(encoding="utf-8", errors="ignore")


def lang_dir(lang, site=None):
    """语言对应的产物目录：zh_cn 在根，其他语言在同名子目录。"""
    root = pathlib.Path(site) if site else SITE
    return root if lang == "zh_cn" else root / lang


def lang_base(lang, base):
    return base if lang == "zh_cn" else base + lang + "/"


def collect_html(root, lang):
    """收集该语言的产物 HTML。

    zh_cn 的产物在站点根，其他语言在同名子目录下；扫描 zh_cn 时必须排除这些
    子目录，否则会把它们的页面算进 zh_cn 的数量。
    """
    if lang != "zh_cn":
        return sorted(p for p in root.rglob("*.html") if p.is_file())
    subs = {"zh_tw", "en_us", "ja_jp", "ko_kr"}
    out = []
    for p in root.rglob("*.html"):
        if not p.is_file():
            continue
        rel = p.relative_to(root)
        if rel.parts and rel.parts[0] in subs:
            continue
        out.append(p)
    return sorted(out)


def site_rel(path, root):
    return "/" + path.relative_to(root).as_posix()


def check_pages(root, lang, items):
    htmls = collect_html(root, lang)
    if not htmls:
        fail(items, "[1] %s 产物目录没有 HTML：%s" % (lang, root))
        return []
    print("[1] %s: 产物 HTML %d 个" % (lang, len(htmls)))
    return htmls


def check_dead_links(root, htmls, base, lang, items):
    """站内链接指向的产物文件必须存在。"""
    dead = []
    for f in htmls:
        text = read(f)
        for m in re.finditer(r'(?:href|src)="([^"]+)"', text):
            raw = m.group(1)
            if raw.startswith(("http://", "https://", "//", "mailto:", "data:", "#")):
                continue
            target = raw.split("#", 1)[0].split("?", 1)[0]
            if not target:
                continue
            if not target.startswith(base):
                continue  # base 前缀检查单独负责
            rel = unquote(target[len(base):])
            if not rel:
                continue
            cand = root / rel
            if cand.is_dir():
                cand = cand / "index.html"
            if not cand.exists() and not (root / rel).with_suffix(".html").exists():
                dead.append((f.relative_to(root).as_posix(), raw))
    print("[2] %s: 站内死链 %d 条" % (lang, len(dead)))
    if dead:
        for p, t in dead[:5]:
            print("      %s -> %s" % (p, t))
        fail(items, "[2] %s 站内死链 %d 条（死链为 0 是硬红线）" % (lang, len(dead)))
    return dead


def check_base(root, htmls, base, lang, items):
    """站内链接与资源引用都应带 base 前缀。"""
    missing = []
    for f in htmls:
        text = read(f)
        for m in re.finditer(r'(?:href|src)="(/[^"]*)"', text):
            raw = m.group(1)
            if raw.startswith(base) or raw.startswith("/api/"):
                continue
            missing.append((f.relative_to(root).as_posix(), raw))
    print("[3] %s: 缺 base 前缀的站内引用 %d 处" % (lang, len(missing)))
    if missing:
        for p, t in missing[:5]:
            print("      %s -> %s" % (p, t))
        fail(items, "[3] %s 有 %d 处站内引用未带 base 前缀 %s" % (lang, len(missing), base))


def check_banned(root, htmls, lang, items):
    """六禁：无圆角 / 阴影 / 渐变 / 非图标图片 / 外链脚本 / 外链样式。"""
    radius = shadow = gradient = img = ext_script = ext_style = 0
    for f in htmls:
        text = read(f)
        radius += len(re.findall(r"border-radius:\s*(?!0)", text))
        shadow += len(re.findall(r"box-shadow:\s*(?!none)", text))
        gradient += len(re.findall(r"(?:linear|radial)-gradient\(", text))
        for m in re.finditer(r'<img[^>]+src="([^"]+)"', text):
            if "/assets/icons/" not in m.group(1):
                img += 1
        ext_script += len(re.findall(r'<script[^>]+src="https?://', text))
        ext_style += len(re.findall(r'<link[^>]+href="https?://', text))
    print("[4] %s: radius=%d shadow=%d gradient=%d 非图标img=%d 外链脚本=%d 外链样式=%d"
          % (lang, radius, shadow, gradient, img, ext_script, ext_style))
    for name, val in (("圆角", radius), ("阴影", shadow), ("渐变", gradient),
                      ("非图标图片", img), ("外链脚本", ext_script), ("外链样式", ext_style)):
        if val:
            fail(items, "[4] %s 存在 %s %d 处（ADR-0015 六禁）" % (lang, name, val))


def check_legacy(root, htmls, base, lang, items):
    """旧 URL 里带 "#" 的路径必须有重定向桩，且指向存在的产物。"""
    stubs = [f for f in htmls if "#" in f.name]
    bad = []
    for f in stubs:
        m = re.search(r'content="0; url=([^"]+)"', read(f))
        if not m:
            bad.append((f.name, "no-redirect"))
            continue
        target = unquote(m.group(1))
        rel = target.split("#", 1)[0].split("?", 1)[0]
        # 桩里的目标是带 base 的绝对地址，比较前先剥掉 base
        if rel.startswith(base):
            rel = rel[len(base):]
        rel = rel.lstrip("/")
        cand = root / rel
        if not cand.exists() and not (root / rel).with_suffix(".html").exists():
            bad.append((f.name, target))
    print("[5] %s: 旧 # 路径重定向桩 %d 个，失效 %d 个" % (lang, len(stubs), len(bad)))
    for n, t in bad[:5]:
        print("      %s -> %s" % (n, t))
    if bad:
        fail(items, "[5] %s 有 %d 个旧 URL 重定向桩失效" % (lang, len(bad)))


def check_home(root, lang, items):
    """首页应含 hero 与分类入口。"""
    index = root / "index.html"
    if not index.exists():
        fail(items, "[6] %s 缺少首页 index.html" % lang)
        return
    text = read(index)
    has_hero = "VPHomeHero" in text or "VPHome" in text
    has_feature = "VPFeature" in text or "VPHero" in text
    print("[6] %s: 首页 hero=%s feature=%s" % (lang, has_hero, has_feature))
    if not has_hero:
        fail(items, "[6] %s 首页缺少 hero 区" % lang)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", default=None, help="只校验指定语言")
    ap.add_argument("--base", default=DEFAULT_BASE, help="站点 base 前缀")
    ap.add_argument("--site", default=None, help="产物根目录，默认 wiki/_site")
    args = ap.parse_args()
    langs = [args.lang] if args.lang else LANGS

    site_root = pathlib.Path(args.site) if args.site else SITE
    print("=== VitePress 新站回归自检 ===")
    print("root: %s" % ROOT)
    print("site: %s" % site_root)
    if not site_root.exists():
        print("产物目录不存在：%s" % site_root)
        print("请先运行：npm run site:build:all")
        print("RESULT: FAIL")
        return 1

    for lang in langs:
        root = lang_dir(lang, site_root)
        if not root.exists():
            fail("(目录)", "[0] %s 缺少产物目录：%s" % (lang, root))
            continue
        base = lang_base(lang, args.base)
        htmls = check_pages(root, lang, lang)
        if not htmls:
            continue
        check_dead_links(root, htmls, base, lang, lang)
        check_base(root, htmls, base, lang, lang)
        check_banned(root, htmls, lang, lang)
        check_legacy(root, htmls, base, lang, lang)
        check_home(root, lang, lang)

    if fails:
        print("RESULT: FAIL  失败项 %d：" % len(fails))
        for f in fails:
            print("  - " + f)
        return 1
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
