import os
import tempfile
import unittest

from wj5666619.common import export_history


class ExportHistoryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self._root = os.environ.get("WJ5666619_ROOT")
        os.environ["WJ5666619_ROOT"] = self.tmp

    def tearDown(self):
        if self._root is None:
            os.environ.pop("WJ5666619_ROOT", None)
        else:
            os.environ["WJ5666619_ROOT"] = self._root

    def _touch(self, name):
        p = os.path.join(self.tmp, name)
        with open(p, "w", encoding="utf-8") as f:
            f.write("x")
        return p

    def test_record_and_load(self):
        p = self._touch("a.png")
        export_history.record("PNG", "作品 A", p)
        rows = export_history.load()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["path"], p)
        self.assertEqual(rows[0]["kind"], "PNG")

    def test_duplicate_path_pinned_to_top(self):
        p1 = self._touch("a.png")
        p2 = self._touch("b.png")
        export_history.record("PNG", "A", p1)
        export_history.record("PNG", "B", p2)
        export_history.record("PNG", "A", p1)
        rows = export_history.load()
        self.assertEqual(rows[0]["path"], p1)
        self.assertEqual(len(rows), 2)

    def test_missing_file_not_recorded(self):
        export_history.record("PNG", "缺失", os.path.join(self.tmp, "nope.png"))
        self.assertEqual(export_history.load(), [])

    def test_clear(self):
        p = self._touch("a.png")
        export_history.record("PNG", "A", p)
        export_history.clear()
        self.assertEqual(export_history.load(), [])


if __name__ == "__main__":
    unittest.main()
