import importlib.util
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location(
    "sample_version_closure", ROOT / "scripts" / "sample_version_closure.py")
svc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(svc)


class SampleOldTests(unittest.TestCase):
    POOL = [f"data/zh_cn/items/entry_{i:03d}.md" for i in range(100)]

    def test_same_seed_gives_same_sample(self):
        first = svc.sample_old(self.POOL, "seed-a", 10)
        second = svc.sample_old(list(reversed(self.POOL)), "seed-a", 10)
        self.assertEqual(first, second)

    def test_sample_is_ten_unique_members_of_pool(self):
        sample = svc.sample_old(self.POOL, "seed-a", 10)
        self.assertEqual(len(sample), 10)
        self.assertEqual(len(set(sample)), 10)
        self.assertTrue(set(sample) <= set(self.POOL))

    def test_different_seed_changes_sample(self):
        self.assertNotEqual(
            svc.sample_old(self.POOL, "seed-a", 10),
            svc.sample_old(self.POOL, "seed-b", 10),
        )


class EntryFilterTests(unittest.TestCase):
    def test_only_current_markdown_entries_count(self):
        self.assertTrue(svc.is_entry("data/zh_cn/worldview/剧情时间线.md"))
        self.assertFalse(svc.is_entry("zh_cn/worldview/剧情时间线.md"))
        self.assertFalse(svc.is_entry("data/en_us/worldview/a.md"))
        self.assertFalse(svc.is_entry("data/zh_cn/worldview/a.txt"))


class VersionScopeTests(unittest.TestCase):
    def test_pure_moves_are_excluded_and_changes_kept(self):
        # Synthetic `git diff -M --name-status -z` output: NUL-separated tokens.
        raw = "\0".join([
            "A", "data/zh_cn/a.md",
            "M", "data/zh_cn/b.md",
            "R100", "zh_cn/c.md", "data/zh_cn/c.md",
            "R087", "zh_cn/d.md", "data/zh_cn/d.md",
            "D", "zh_cn/e.md",
        ]) + "\0"
        with mock.patch.object(svc, "git", return_value=raw):
            scope, deleted = svc.version_scope("base", "rev")
        self.assertEqual(scope, [
            ("data/zh_cn/a.md", "A"),
            ("data/zh_cn/b.md", "M"),
            ("data/zh_cn/d.md", "R-changed"),
        ])
        self.assertEqual(deleted, 1)


if __name__ == "__main__":
    unittest.main()
