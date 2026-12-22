"""Keep the two languages consistent with the Git results and the JSON interface."""
import io
import json
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from mergecase.__main__ import main
from mergecase.gitops import git, oid
from mergecase.messages import display
from mergecase.paths import analyze, classify


def run_cli(*args):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        try:
            code = main(list(args))
        except SystemExit as exc:
            code = exc.code
    return code, out.getvalue(), err.getvalue()


class Messages(unittest.TestCase):
    def test_help_uses_installed_name_and_example(self):
        code, help_text, _ = run_cli("preview", "--help")
        self.assertEqual(code, 0)
        self.assertIn("mergecase preview main HEAD", help_text)
        self.assertNotIn("__main__.py", help_text)

    def test_local_help(self):
        code, out, _ = run_cli("--lang", "pt-BR", "preview", "--help")
        self.assertEqual(code, 0)
        self.assertIn("DESTINO", out)
        self.assertIn("ORIGEM", out)
        self.assertIn("mergecase preview main HEAD --lang pt-BR", out)

    def test_demo_english(self):
        code, out, err = run_cli("demo")
        self.assertEqual((code, err), (1, ""))
        self.assertIn("Only in the merge", out)
        self.assertIn("Setup.md", out)

    def test_demo_portuguese(self):
        code, out, err = run_cli("demo", "--lang", "pt-BR")
        self.assertEqual((code, err), (1, ""))
        self.assertIn("Só no merge", out)
        self.assertIn("código 1", out)
        self.assertIn("Setup.md", out)

    def test_demo_json_keeps_machine_fields(self):
        a = json.loads(run_cli("demo", "--json")[1])
        b = json.loads(run_cli("demo", "--lang", "pt-BR", "--json")[1])
        self.assertEqual(a["findings"][0]["code"], "FILE_ALIAS")
        self.assertEqual(b["findings"][0]["origin"], "combined")
        self.assertNotEqual(a["findings"][0].pop("hint"), b["findings"][0].pop("hint"))
        self.assertEqual(a, b)

    def test_invalid_repository_goes_to_stderr(self):
        with TemporaryDirectory() as tmp:
            code, out, err = run_cli("scan", "--repo", tmp, "--lang", "pt-BR")
            self.assertEqual((code, out), (2, ""))
            self.assertIn("--repo", err)

    def test_different_unicode_forms(self):
        findings = classify(analyze(["café".encode(), "cafe\u0301".encode()]))
        self.assertIn("Unicode", findings[0]["hint"])
        out = io.StringIO()
        with redirect_stdout(out):
            display({"mode": "scan", "findings": findings, "blocking": 1})
        self.assertIn(r"\xe9", out.getvalue())
        self.assertIn(r"\u0301", out.getvalue())

    def test_inherited_finding_does_not_fail_by_default(self):
        with TemporaryDirectory() as tmp:
            git(tmp, "init", "--bare", "-q", "--template=")
            blob = git(tmp, "hash-object", "-w", "--stdin", data=b"doc").strip()
            tree = oid(git(tmp, "mktree", "-z", data=b"100644 blob " + blob + b"\tNUL.txt\0"))
            rev = oid(git(tmp, "commit-tree", tree, "-m", "Reserved name"))
            args = ("preview", rev, rev, "--lang", "pt-BR", "--repo", tmp)
            code, out, _ = run_cli(*args)
            self.assertEqual(code, 0)
            self.assertIn("Nenhum problema novo", out)
            self.assertIn("duas branches", out)
            self.assertEqual(run_cli(*args, "--strict")[0], 1)

    def test_rename_suggested_in_demo(self):
        with TemporaryDirectory() as tmp:
            repo = Path(tmp)
            git(repo, "init", "--bare", "-q", "--template=")
            base = oid(git(repo, "commit-tree", oid(git(repo, "mktree")), "-m", "Base"))
            blob = git(repo, "hash-object", "-w", "--stdin", data=b"test").strip()

            def branch(name):
                data = b"100644 blob " + blob + b"\t" + name + b"\0"
                tree = oid(git(repo, "mktree", "-z", data=data))
                return oid(git(repo, "commit-tree", tree, "-p", base, "-m", "Add file"))

            dest = branch(b"Guide.md")
            for name, expected in [(b"guide.md", 1), (b"Setup.md", 0)]:
                with self.subTest(name=name):
                    commands = ("preview", dest, branch(name), "--repo", tmp)
                    code, out, _ = run_cli(*commands, "--lang", "pt-BR")
                    self.assertEqual(code, expected)
                    self.assertEqual("Só no merge" in out, expected == 1)
