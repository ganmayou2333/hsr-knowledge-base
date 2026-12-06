"""内容页阅读层回归测试（纸面长文 · PR②）。

运行：python -m unittest tools.test_content_reading -v
"""
import re
import unittest
from pathlib import Path

from wiki.build_wiki import md_to_html, page_toc

ROOT = Path(__file__).resolve().parents[1]
STYLE = ROOT / "wiki" / "assets" / "style.css"
TOCJS = ROOT / "wiki" / "assets" / "toc.js"
RADIUS_ZERO = {"0", "0px", "0%", "0em", "0rem", "0pt", "0pc", "0cm", "0mm", "0in", "0q"}


class ReadingLayerTests(unittest.TestCase):
    def test_table_is_wrapped_in_scroll_container(self):
        html = md_to_html("| a | b |\n| --- | --- |\n| 1 | 2 |", 0, "")
        self.assertIn('<div class="tscroll"><table><thead>', html)
        self.assertIn("</tbody></table></div>", html)

    def test_table_head_stays_adjacent_to_table(self):
        """滚动容器只能包在 table 外面：table 与 thead 之间不能插东西。"""
        html = md_to_html("| a | b |\n| --- | --- |\n| 1 | 2 |", 0, "")
        self.assertRegex(html, r"<table[^>]*>\s*<thead")

    def test_wide_table_gets_scroll_class(self):
        wide = md_to_html("| a | b | c | d | e |\n| --- | --- | --- | --- | --- |\n| 1 | 2 | 3 | 4 | 5 |", 0, "")
        narrow = md_to_html("| a | b |\n| --- | --- |\n| 1 | 2 |", 0, "")
        self.assertIn("tscroll--wide", wide)
        self.assertNotIn("tscroll--wide", narrow)

    def test_heading_gets_anchor_without_text(self):
        html = md_to_html("## 基本信息\n\n正文", 0, "")
        self.assertIn('<h2 id="基本信息">', html)
        self.assertIn('<a class="anchor" href="#基本信息" aria-label="链接到本节"></a>', html)

    def test_h1_has_no_anchor(self):
        html = md_to_html("# 标题\n\n正文", 0, "")
        self.assertNotIn('class="anchor"', html)

    def test_toc_nests_h3_under_h2(self):
        rendered = md_to_html("## 甲\n\n文本\n\n### 乙\n\n文本\n\n## 丙\n\n文本", 0, "")
        toc = page_toc(rendered)
        self.assertIn("<details><summary>本页目录</summary>", toc)
        self.assertIn('<li><a href="#甲">甲</a>', toc)
        self.assertIn('<li><a href="#乙">乙</a></li>', toc)
        self.assertIn('<li><a href="#丙">丙</a>', toc)
        # h3 必须是二级条目（嵌套在 h2 的 <ol> 里），不能与 h2 平级
        self.assertNotIn('<li><a href="#乙">乙</a></li></li>', toc)

    def test_toc_label_is_not_polluted_by_anchor(self):
        rendered = md_to_html("## 甲\n\n文本\n\n## 乙\n\n文本", 0, "")
        toc = page_toc(rendered)
        self.assertNotIn("#", toc.split("<details>")[1].split("</nav>")[0].replace("#甲", "").replace("#乙", ""))

    def test_toc_needs_two_h2(self):
        self.assertEqual(page_toc(md_to_html("## 甲\n\n文本", 0, "")), "")
        self.assertNotEqual(page_toc(md_to_html("## 甲\n\n文本\n\n## 乙\n\n文本", 0, "")), "")

    def test_new_assets_have_no_banned_literals(self):
        for path in (TOCJS,):
            text = path.read_text(encoding="utf-8")
            self.assertEqual(re.findall(r"box-shadow", text, re.I), [], path.name)
            self.assertEqual(re.findall(r"linear-gradient", text, re.I), [], path.name)
            for value in re.findall(r"border-radius\s*:\s*([^;}\"']*)", text, re.I):
                self.assertIn(value.strip().lower(), RADIUS_ZERO, path.name)

    def test_toc_js_has_no_external_resources(self):
        text = TOCJS.read_text(encoding="utf-8")
        self.assertIsNone(re.search(r'(?:src|href)\s*=\s*["\']https?://', text))

    def test_style_has_rail_and_print_rules(self):
        style = STYLE.read_text(encoding="utf-8")
        self.assertRegex(style, r"@media\s*\(min-width:1200px\)")
        self.assertRegex(style, r"main:has\(\.page-toc\)\s*>\s*\.page-toc\{[^}]*grid-column:2")
        self.assertRegex(style, r"@media\s*print\s*\{[^@]*?\.page-toc\s*>\s*details::details-content")


if __name__ == "__main__":
    unittest.main()
