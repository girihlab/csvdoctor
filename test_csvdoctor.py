import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from csvdoctor import decode, detect_delimiter, diagnose, main, normalize, read_rows


class Tests(unittest.TestCase):
    def test_delimiter(self):
        self.assertEqual(detect_delimiter("a;b;c\n1,5;2;3\n4,5;5;6\n"), ";")
        self.assertEqual(detect_delimiter("a\tb\n1\t2\n"), "\t")
        self.assertEqual(detect_delimiter('a,b\n"x;y",2\n'), ",")
        self.assertEqual(detect_delimiter("single\nvalue\n"), ",")

    def test_decimal_commas_lose_a_tie(self):
        self.assertEqual(detect_delimiter("1,5;2,5\n3,5;4,5\n"), ";")
        self.assertEqual(detect_delimiter("1,5\t12\n12\t1,5\n"), "\t")
        self.assertEqual(detect_delimiter("1,2\n3,4\n"), ",")

    def test_decode(self):
        self.assertEqual(decode("ў".encode("utf-8-sig")), ("ў", "utf-8-sig"))
        self.assertEqual(decode("ў".encode("utf-16")), ("ў", "utf-16"))
        with self.assertRaises(UnicodeDecodeError):
            decode("Салом".encode("cp1251"))

    def test_diagnose(self):
        rows = read_rows("id,name,Name,\n1,a,b,c\n1,a,b,c\n\n2,x\n3, y,z,w\n", ",")
        self.assertEqual(diagnose(rows), [
            (1, "column 4 has no name"), (1, "column name 'name' appears 2 times"), (3, "duplicate of row 2"),
            (4, "blank row"), (5, "2 columns, header has 4"), (6, "extra spaces around 1 value(s)"),
        ])
        self.assertEqual(diagnose([]), [(None, "file has no data")])
        self.assertEqual(diagnose([["a", "b"], ["1", "2"]]), [])

    def test_normalize_keeps_quoted_newlines(self):
        self.assertEqual(normalize([["a", " b "], [], ["x\ny", "1,2"]]), 'a,b\n"x\ny","1,2"\n')

    def test_cli_never_overwrites(self):
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            src, dst = Path(d, "in.csv"), Path(d, "out.csv")
            src.write_text("a;b\n1;2\n\n", encoding="utf-8")
            self.assertEqual(main([str(src), "--fix", str(dst)]), 1)
            self.assertEqual(dst.read_text(encoding="utf-8"), "a,b\n1,2\n")
            self.assertEqual(main([str(dst)]), 0)
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                main([str(src), "--fix", str(src)])


if __name__ == "__main__":
    unittest.main()
