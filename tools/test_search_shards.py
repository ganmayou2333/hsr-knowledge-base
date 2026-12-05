"""全文检索分片回归测试（PR③）。

运行：python -m unittest tools.test_search_shards -v
"""
import re
import unittest
from pathlib import Path

from wiki.build_wiki import search_text, write_shards

ROOT = Path(__file__).resolve().parents[1]
APPJS = ROOT / "wiki" / "assets" / "app.js"
INDEX = ROOT / "wiki" / "index.html"


class SearchShardTests(unittest.TestCase):
    def test_search_text_keeps_body_and_drops_markup(self):
        body = "# 标题\n> 数据来源：示例\n\n正文段落。\n\n## 小节\n\n```\ncode block\n```\n\n- 列表项"
        text = search_text(body)
        self.assertIn("正文段落。", text)
        self.assertIn("小节", text)
        self.assertIn("列表项", text)
        self.assertNotIn("数据来源", text)
        self.assertNotIn("code block", text)
        self.assertNotIn("#", text)
        self.assertNotIn("|", text)

    def test_search_text_unwraps_wiki_links(self):
        body = "这是一段[[zh_cn/items/星核|星核]]记录。"
        self.assertIn("星核记录", search_text(body))

    def test_shards_are_written_with_manifest(self):
        import tempfile
        import wiki.build_wiki as bw
        with tempfile.TemporaryDirectory() as folder:
            old = bw.SHARD_DIR
            bw.SHARD_DIR = Path(folder) / "shards"
            try:
                records = {"items": [{"path": "items/1.html", "title": "星核", "text": "描述文字" * 100}]}
                manifest = write_shards(records)
            finally:
                bw.SHARD_DIR = old
            self.assertEqual(manifest["pages"], 1)
            self.assertEqual(len(manifest["shards"]), 1)
            shard = manifest["shards"][0]
            self.assertEqual(shard["category"], "items")
            self.assertTrue(shard["file"].endswith(".js"))
            written = Path(folder) / "shards" / (shard["id"] + ".js")
            self.assertTrue(written.exists())
            self.assertEqual(written.stat().st_size, shard["bytes"])
            body = written.read_text(encoding="utf-8")
            self.assertIn("window.SHARDS", body)
            self.assertIn("星核", body)

    def test_large_category_is_split_into_multiple_shards(self):
        import tempfile
        import wiki.build_wiki as bw
        with tempfile.TemporaryDirectory() as folder:
            old = bw.SHARD_DIR
            bw.SHARD_DIR = Path(folder) / "shards"
            try:
                big = [{"path": "items/%d.html" % i, "title": "T%d" % i, "text": "x" * 4000}
                       for i in range(300)]
                manifest = write_shards({"items": big})
            finally:
                bw.SHARD_DIR = old
            self.assertGreater(len(manifest["shards"]), 1)
            self.assertEqual(sum(s["pages"] for s in manifest["shards"]), 300)
            for s in manifest["shards"]:
                self.assertLessEqual(s["bytes"], bw.BUDGET_SHARD_MAX)

    def test_app_js_has_no_banned_literals(self):
        text = APPJS.read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"box-shadow", text, re.I), [])
        self.assertEqual(re.findall(r"linear-gradient", text, re.I), [])
        self.assertEqual(re.findall(r"border-radius", text, re.I), [])
        self.assertIn("encodeURIComponent", text)
        self.assertIn("esc(h.t.title)", text)

    def test_app_js_loads_shards_via_script_injection(self):
        text = APPJS.read_text(encoding="utf-8")
        self.assertIn("SHARD_MANIFEST", text)
        self.assertIn("createElement", text)
        self.assertNotIn("fetch(", text)

    def test_index_loads_manifest(self):
        index = INDEX.read_text(encoding="utf-8")
        self.assertIn("data/shards/manifest.js", index)


if __name__ == "__main__":
    unittest.main()
