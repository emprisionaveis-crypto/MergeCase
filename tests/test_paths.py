import unittest
from mergecase.paths import analyze, classify


def names(*paths):
    return analyze(p.encode() for p in paths)


def codes(*paths):
    return [f.code for f in names(*paths)]


class PathPolicy(unittest.TestCase):
    def test_common_folder(self):
        self.assertEqual(codes("app/a", "app/b", ".gitignore", "auxiliary.md", "lpt12.txt"), [])

    def test_dirs_even_if_children_differ(self):
        self.assertEqual(codes("Img/a", "img/b", "Img/c"), ["DIR_ALIAS"])

    def test_implicit_directory_against_file(self):
        self.assertEqual(codes("Icon", "icon/data"), ["FILE_DIR"])

    def test_full_unicode(self):
        self.assertEqual(codes("ação", "AC\u0327A\u0303O"), ["FILE_ALIAS"])

    def test_extension_and_superscripts(self):
        self.assertEqual(codes("foo/cOm².txt", "bar/NUL.tar.gz", "lpt9", "x/com0"), ["DEVICE"] * 3)

    def test_windows_chars(self):
        for char in '<>:"\\|?*\n\t':
            with self.subTest(char=char):
                self.assertEqual(codes("has" + char), ["CHAR"])

    def test_legacy_trimming(self):
        self.assertEqual(codes("name", "name. "), ["FILE_ALIAS", "TAIL"])

    def test_non_utf8(self):
        self.assertEqual(analyze([b"src/bad\xff"])[0].code, "ENCODING")

    def test_no_double_count(self):
        self.assertEqual(codes("aux/x", "aux/y", "aux/z"), ["DEVICE"])

    def test_public_incident_patterns(self):
        # Reconstructed paths, references in CASES.md. No third-party code.
        tests = [("src/providers/claude/aux/ClaudeInlineEditService.ts", "DEVICE"),
                 ("tests/assets/real/python-docs/3/_static/classic.css?v=234b1a7c.css", "CHAR"),
                 ("sources/||", "CHAR"), ("docs/resources/screenshots/pic.png:Zone.Identifier", "CHAR")]
        for path, code in tests:
            with self.subTest(path=path):
                self.assertEqual(codes(path), [code])

    def test_order_does_not_matter(self):
        self.assertEqual(names("A", "a", "AUX"), names("AUX", "a", "A"))

    def test_new_participant(self):
        old = names("FOO", "Foo")
        self.assertEqual(classify(names("FOO", "Foo", "foo"), old, [])[0]["origin"], "combined")

    def test_reduced_group_is_inherited(self):
        old = names("FOO", "Foo", "foo")
        self.assertEqual(classify(names("FOO", "Foo"), old, [])[0]["origin"], "target")

    def test_both(self):
        rows = names("a|.txt")
        self.assertEqual(classify(rows, rows, rows)[0]["origin"], "both")
