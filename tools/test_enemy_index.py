"""Verify the generated enemy indexes link to every tracked detail page."""
import re
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "data" / "zh_cn" / "enemies"
PAGES = ROOT / "wiki" / "pages" / "enemies"
CATEGORIES = ("普通敌人", "精英敌人", "首领", "周本BOSS")
NEWS = "https://hsr.hoyoverse.com/zh-cn/news/"
# 官方更新说明「其他内容 ▸ 敌方」名单，2026-11-28 从官网内容接口逐条核对。
OFFICIAL_ENEMY_NOTICES = {
    "163625": ("4.2", ["极乐颠倒•邪愿莲华主", "乐变化天人", "魔法少女急袭剧团"]),
    "164415": ("4.3", ["始作画者，无量塔绘世", "吞神子嗣", "迷惘之渊的裁定者"]),
    "165195": ("4.4", ["万色返空主，归寂", "喜剧学家"]),
    "165767": ("4.5", ["『灯塔』", "千星戍卫", "弗有垂暮的不老仙"]),
    "166468": ("4.6", ["堕神之血•亚婆离", "狂兽的胚芽"]),
    "167246": ("4.7", ["贪欢的神颅", "渊兽原体", "喜剧的残渣"]),
}
# 官方原文写作「『灯塔』」，库内沿用社区标题「灯塔」；口径未定，在此显式登记，不静默判等。
OFFICIAL_NAME_VARIANTS = {"『灯塔』": "「灯塔」"}


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.active = None
        self.links = []
        self.table_links = []
        self.table_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.table_depth += 1
        if tag == "a":
            self.active = [dict(attrs).get("href", ""), ""]

    def handle_data(self, data):
        if self.active is not None:
            self.active[1] += data

    def handle_endtag(self, tag):
        if tag == "a" and self.active is not None:
            self.links.append(self.active)
            if self.table_depth:
                self.table_links.append(self.active)
            self.active = None
        if tag == "table":
            self.table_depth -= 1


class EnemyIndexTests(unittest.TestCase):
    def test_indexes_distinguish_local_inventory_from_source_coverage(self):
        main = (SOURCE / '敌人.md').read_text(encoding='utf-8')
        self.assertIn('不代表游戏中全部敌人', main)
        self.assertIn('不证明全部名单、分类或技能', main)
        for category in ('普通敌人', '精英敌人', '首领', '周本BOSS'):
            text = (SOURCE / category / (category + '.md')).read_text(encoding='utf-8')
            with self.subTest(category=category):
                self.assertIn('更新说明不覆盖所有条目', text)
                self.assertNotRegex(text, re.compile(r'\|\s*4\.[67]\s*\|\s*$', re.M))

    def test_official_enemy_notices_are_recorded_and_sourced(self):
        name_to_category = {}
        for category in CATEGORIES:
            for source in (SOURCE / category).glob("*.md"):
                if source.stem != category:
                    name_to_category[source.stem] = category
        main = (SOURCE / "敌人.md").read_text(encoding="utf-8")
        for notice_id, (version, names) in OFFICIAL_ENEMY_NOTICES.items():
            url = NEWS + notice_id
            self.assertIn(url, main, version)
            for official in names:
                name = OFFICIAL_NAME_VARIANTS.get(official, official)
                with self.subTest(version=version, name=official):
                    self.assertIn(name, name_to_category)
                    category = name_to_category[name]
                    header = (SOURCE / category / (category + ".md")).read_text(encoding="utf-8")
                    self.assertIn(url, header)

    def assert_page_links_to(self, page, label, destination):
        parser = Links()
        parser.feed(page.read_text(encoding="utf-8"))
        actual = [
            (page.parent / unquote(urlsplit(href).path)).resolve()
            for href, text in parser.links if text.strip() == label
        ]
        self.assertEqual(actual.count(destination.resolve()), 1, (page, label, actual))
        self.assertTrue(destination.is_file(), destination)

    def test_main_index_counts_match_detail_files(self):
        text = (SOURCE / "敌人.md").read_text(encoding="utf-8")
        total = 0
        for category in ("普通敌人", "精英敌人", "首领", "周本BOSS"):
            details = sum(1 for p in (SOURCE / category).glob("*.md") if p.stem != category)
            rows = re.findall(rf"^\|\s*{re.escape(category)}\s*\|\s*(\d+)\s*\|", text, re.M)
            self.assertEqual(rows, [str(details)], category)
            total += details
        totals = re.findall(r"^\|\s*\*\*合计\*\*\s*\|\s*\*\*(\d+)\*\*", text, re.M)
        self.assertEqual(totals, [str(total)])

    def test_category_details_are_rendered_inside_table(self):
        for category in ("普通敌人", "精英敌人", "首领", "周本BOSS"):
            page = PAGES / category / (category + ".html")
            parser = Links()
            parser.feed(page.read_text(encoding="utf-8"))
            labels = [text.strip() for _, text in parser.table_links]
            for source in (SOURCE / category).glob("*.md"):
                if source.stem != category:
                    with self.subTest(category=category, source=source):
                        self.assertEqual(labels.count(source.stem), 1)

    def test_indexes_link_to_each_detail_by_name_and_numeric_id(self):
        main = PAGES / "敌人.html"
        self.assertTrue(main.is_file(), "Run python wiki/build_wiki.py first")
        details = 0
        for category in ("普通敌人", "精英敌人", "首领", "周本BOSS"):
            category_page = PAGES / category / (category + ".html")
            self.assert_page_links_to(main, category + "索引", category_page)
            for source in (SOURCE / category).glob("*.md"):
                if source.stem == category:
                    continue
                text = source.read_text(encoding="utf-8")
                match = re.search(r"^>\s*实体ID[：:]\s*([0-9]+)\s*$", text, re.M)
                target = PAGES / category / ((match.group(1) if match else source.stem) + ".html")
                for page in (main, category_page):
                    with self.subTest(page=page, source=source):
                        self.assert_page_links_to(page, source.stem, target)
                details += 1
        self.assertGreater(details, 0, "No enemy detail pages were tested")


if __name__ == "__main__":
    unittest.main()
