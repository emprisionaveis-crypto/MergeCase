from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest

from mergecase.gitops import git, oid, preview, scan
from mergecase.__main__ import main


class Integration(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="merge case ")
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        self.run_git("init", "-q", "--template=")
        self.base = self.commit({"start": "hello"})

    def run_git(self, *args, **kw):
        return git(self.repo, *args, **kw)

    def commit(self, paths, parent=None):
        entries = []
        for name, content in paths.items():
            blob = self.run_git("hash-object", "-w", "--stdin", data=content.encode()).strip()
            entries.append(b"100644 blob " + blob + b"\t" + name.encode() + b"\0")
        tree = oid(self.run_git("mktree", "-z", data=b"".join(entries)))
        return oid(self.run_git("commit-tree", tree, "-m", "Test", *(["-p", parent] if parent else [])))

    def cli(self, *args):
        output = io.StringIO()
        with redirect_stdout(output):
            status = main([*args, "--repo", str(self.repo), "--json"])
        report = json.loads(output.getvalue())
        self.assertEqual(report["exit"], status)
        return report

    def split(self):
        return (self.commit({"start": "hello", "Doc.md": "A"}, self.base),
                self.commit({"start": "hello", "doc.md": "B"}, self.base))

    def test_clean_inputs_fail_together(self):
        a, b = self.split()
        for tip in (a, b):
            self.assertFalse(scan(self.repo, tip)["findings"])
        report = self.cli("preview", a, b)
        self.assertEqual(report["exit"], 1)
        self.assertEqual(report["findings"][0]["origin"], "combined")

    def test_pristine_source(self):
        a, b = self.split()
        self.run_git("update-ref", "HEAD", a)
        self.run_git("read-tree", a)
        (self.repo / "scratch.txt").write_text("unsaved")
        self.run_git("add", "scratch.txt")
        (self.repo / "scratch.txt").write_text("dirty")
        def state():
            return {p.relative_to(self.repo): p.read_bytes()
                    for p in self.repo.rglob("*") if p.is_file()}
        before = state()
        self.assertTrue(preview(self.repo, a, b)["findings"])
        self.assertEqual(state(), before)

    def test_inherited_and_strict(self):
        a = self.commit({"old?": "A", "start": "hello"}, self.base)
        b = self.commit({"new": "B", "start": "hello"}, self.base)
        report = self.cli("preview", a, b)
        self.assertEqual(report["exit"], 0)
        self.assertEqual(report["findings"][0]["origin"], "target")
        self.assertEqual(self.cli("preview", a, b, "--strict")["exit"], 1)
        self.assertEqual(self.cli("preview", b, a)["findings"][0]["origin"], "topic")

    def test_real_conflict_is_distinct(self):
        a = self.commit({"start": "left"}, self.base)
        b = self.commit({"start": "right"}, self.base)
        self.assertEqual(self.cli("preview", a, b)["exit"], 3)

    def test_delete_is_not_union(self):
        a = self.commit({"start": "hello", "START": "new"}, self.base)
        b = self.commit({}, self.base)
        self.assertFalse(preview(self.repo, a, b)["findings"])

    def test_no_changes(self):
        self.assertEqual(self.cli("preview", self.base, self.base)["exit"], 0)

    def test_bad_rev(self):
        self.assertEqual(self.cli("scan", "definitely_not_here")["exit"], 2)

    def test_subdirectory_scan(self):
        a = self.commit({"start": "hello", "test.": "A"}, self.base)
        subdir = self.repo / "other"
        subdir.mkdir()
        self.assertEqual(scan(subdir, a)["findings"][0]["code"], "TAIL")

    def test_nul_split(self):
        a = self.commit({"a\nb": "hello"}, self.base)
        findings = self.cli("scan", a)["findings"]
        self.assertEqual(findings[0]["paths"][0]["path"], "a\nb")

    def test_no_common_history(self):
        a = self.commit({"a": "hello"})
        self.assertEqual(self.cli("preview", a, self.base)["exit"], 2)
