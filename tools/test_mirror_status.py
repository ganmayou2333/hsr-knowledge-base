"""首页四语镜像来源汇总的回归测试，运行：python -m unittest tools.test_mirror_status。

只检查标记计数与展示接线；不核实译文、来源真伪或与中文基准的同步。
"""
import tempfile
import unittest
from pathlib import Path

from wiki.build_wiki import mirror_provenance_summary

ROOT = Path(__file__).resolve().parents[1]
LABEL = "> 本地化来源：非官方（工具：LLM；来源：示例）\n"
PARTIAL = "> 状态：部分收录\n"


def write(root, lang, cat, name, text):
    path = root / lang / cat / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class MirrorProvenanceSummaryTests(unittest.TestCase):
    def test_counts_label_partial_and_unknown_per_language(self):
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder)
            write(data, "en_us", "character", "a.md", "# A\n" + LABEL)
            write(data, "en_us", "character", "b.md", "# B\n")  # 未标注：来源未知
            write(data, "en_us", "relic", "c.md", "# C\n" + LABEL + PARTIAL)
            write(data, "en_us", "events", "d.md", "# D\n" + PARTIAL)  # 部分收录但未标非官方
            write(data, "en_us", "quest", "ignored.md", "# 不属于四类\n" + LABEL)
            summary = mirror_provenance_summary(data)

        en = next(r for r in summary["languages"] if r["lang"] == "en_us")
        self.assertEqual(en["total"], 4)
        self.assertEqual(en["unofficialLabel"], 2)
        self.assertEqual(en["partial"], 2)
        self.assertEqual(en["unknown"], 2)
        self.assertEqual(en["unofficialLabel"] + en["unknown"], en["total"])

    def test_label_outside_first_8192_bytes_is_not_counted(self):
        # 与 gen_metrics.py 的字节窗口一致：标记必须位于文件头部。
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder)
            late = "# L\n" + "正" * 3000 + "\n" + LABEL
            write(data, "ko_kr", "lightcone", "late.md", late)
            summary = mirror_provenance_summary(data)
        ko = next(r for r in summary["languages"] if r["lang"] == "ko_kr")
        self.assertEqual(ko["total"], 1)
        self.assertEqual(ko["unofficialLabel"], 0)
        self.assertEqual(ko["unknown"], 1)

    def test_missing_directories_yield_zero_counts(self):
        with tempfile.TemporaryDirectory() as folder:
            summary = mirror_provenance_summary(Path(folder))
        self.assertEqual([r["lang"] for r in summary["languages"]], ["en_us", "zh_tw", "ja_jp", "ko_kr"])
        for row in summary["languages"]:
            self.assertEqual((row["total"], row["unofficialLabel"], row["partial"], row["unknown"]), (0, 0, 0, 0))

    def test_real_mirror_rows_are_internally_consistent(self):
        summary = mirror_provenance_summary(ROOT / "data")
        self.assertEqual(summary["scope"], "角色、光锥、遗器、活动")
        for row in summary["languages"]:
            with self.subTest(lang=row["lang"]):
                self.assertGreater(row["total"], 0)
                self.assertEqual(row["unofficialLabel"] + row["unknown"], row["total"])
                self.assertLessEqual(row["partial"], row["total"])

    def test_home_page_wires_the_summary_with_no_js_fallback(self):
        index = (ROOT / "wiki" / "index.html").read_text(encoding="utf-8")
        script = (ROOT / "wiki" / "assets" / "home.js").read_text(encoding="utf-8")
        self.assertIn('id="dash-mirror"', index)
        self.assertIn("需要 JavaScript", index)
        self.assertIn("docs/mirror-provenance.md", index)
        self.assertIn("S.mirrorProvenance", script)
        self.assertIn("来源未知", script)
        self.assertIn('getElementById("dash-mirror")', script)


if __name__ == "__main__":
    unittest.main()
