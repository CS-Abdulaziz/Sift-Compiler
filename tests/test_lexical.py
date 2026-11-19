"""Tests for the Sift scanner's lexical errors and symbol table (Phase 1).

Run from the repo root:
    python -m unittest discover -s tests -v

Uses only the standard library (unittest).
"""

import os
import re
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))

import lexical_errors as le  # noqa: E402
import scanner  # noqa: E402
from symbol_table import build_symbol_table, format_symbol_table  # noqa: E402

LEXICAL_DIR = REPO_ROOT / "tests" / "lexical"
EXPECTED_FILE = LEXICAL_DIR / "expected.txt"


def scan_file(path):
    """Read a file the same way src/main.py and the GUI do, then scan it."""
    return scanner.scan_sift_file(Path(path).read_text(encoding="utf-8"))


def parse_expected(path):
    """Parse tests/lexical/expected.txt into {file name: expectations}."""
    expected = {}
    current = None
    error_re = re.compile(r"^\s*error\s+line\s+(\d+):\s+(\w+)\s+(.*?)\s*$")
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        section = re.fullmatch(r"\[(.+)\]", line)
        if section:
            current = {"tokens": None, "errors": None, "error_list": [], "symbols": []}
            expected[section.group(1)] = current
            continue
        if line.startswith("tokens ="):
            current["tokens"] = int(line.split("=")[1])
        elif line.startswith("errors ="):
            current["errors"] = int(line.split("=")[1])
        elif line.startswith("error"):
            m = error_re.match(raw)
            current["error_list"].append((int(m.group(1)), m.group(2), m.group(3)))
        elif line.startswith("symbols:"):
            for pair in line[len("symbols:"):].split(","):
                name, first_line = pair.strip().split("=")
                current["symbols"].append((name, int(first_line)))
    return expected


class TestLexicalPrograms(unittest.TestCase):
    """tests/lexical/t0*.sift against tests/lexical/expected.txt."""

    @classmethod
    def setUpClass(cls):
        cls.expected = parse_expected(EXPECTED_FILE)
        cls.files = sorted(LEXICAL_DIR.glob("t0*.sift"))

    def test_every_program_has_expectations(self):
        self.assertEqual(len(self.files), 8)
        self.assertEqual(sorted(p.name for p in self.files), sorted(self.expected))

    def test_programs(self):
        for path in self.files:
            exp = self.expected[path.name]
            with self.subTest(file=path.name):
                tokens, errors, count = scan_file(path)

                self.assertEqual(count, exp["tokens"], "token count")
                self.assertEqual(count, len(tokens))
                self.assertEqual(len(errors), exp["errors"], "error count")

                got_errors = [(line, le.error_kind(message)) for message, line in errors]
                want_errors = [(line, kind) for line, kind, _ in exp["error_list"]]
                self.assertEqual(got_errors, want_errors, "error lines and kinds")
                for (message, _), (_, _, lexeme) in zip(errors, exp["error_list"]):
                    self.assertIn(f"'{lexeme}'", message, "message quotes the bad lexeme")

                got_symbols = [(r["Identifier"], r["First line"]) for r in build_symbol_table(tokens)]
                self.assertEqual(got_symbols, exp["symbols"], "symbol table")


class TestTeamPrograms(unittest.TestCase):
    """The 5 team test programs must keep their reported counts."""

    EXPECTED = {
        "valid_passed.sift": (70, 0),
        "valid_hours.sift": (49, 0),
        "valid_statistics.sift": (78, 0),
        "invalid_symbols_numbers.sift": (8, 3),
        "invalid_quote_identifier.sift": (7, 2),
    }

    def test_counts(self):
        for name, (want_tokens, want_errors) in self.EXPECTED.items():
            with self.subTest(file=name):
                tokens, errors, count = scan_file(REPO_ROOT / "tests" / name)
                self.assertEqual((count, len(errors)), (want_tokens, want_errors))

    def test_gui_examples_are_the_same_programs(self):
        for name in self.EXPECTED:
            with self.subTest(file=name):
                gui_copy = REPO_ROOT / "frontend" / "examples" / name
                self.assertEqual(gui_copy.read_bytes(), (REPO_ROOT / "tests" / name).read_bytes())


class TestMessageFunctions(unittest.TestCase):

    def test_constants(self):
        self.assertEqual(le.MAX_IDENTIFIER_LENGTH, 16)
        self.assertEqual(le.MAX_INTEGER_DIGITS, 10)
        self.assertEqual(
            set(le.ERROR_KINDS),
            {"unknown_symbol", "unclosed_text", "malformed_number", "identifier_too_long"},
        )

    def test_unknown_symbol(self):
        self.assertEqual(le.unknown_symbol("$", 3), ("Unknown symbol '$'", 3))
        self.assertEqual(le.unknown_symbol("\u0633", 1), ("Unknown symbol '\u0633'", 1))

    def test_unknown_symbol_not_printable_uses_code_point(self):
        self.assertEqual(le.unknown_symbol("\ufeff", 1), ("Unknown symbol U+FEFF", 1))
        self.assertEqual(le.unknown_symbol("\x07", 2), ("Unknown symbol U+0007", 2))

    def test_unclosed_text(self):
        self.assertEqual(
            le.unclosed_text('"never closed', 6),
            ("Unclosed text '\"never closed': add a closing \" on the same line", 6),
        )

    def test_unclosed_text_is_rstripped(self):
        message, _ = le.unclosed_text('"abc   \t', 1)
        self.assertEqual(message, "Unclosed text '\"abc': add a closing \" on the same line")

    def test_malformed_number_letters_or_underscore(self):
        for lexeme in ("12abc", "12_a", "1.5x"):
            with self.subTest(lexeme=lexeme):
                self.assertEqual(
                    le.malformed_number(lexeme, 9),
                    (f"Malformed number '{lexeme}': a number cannot contain letters or _", 9),
                )

    def test_malformed_number_two_decimal_points(self):
        self.assertEqual(
            le.malformed_number("3.4.5", 8),
            ("Malformed number '3.4.5': a number can have only one decimal point", 8),
        )

    def test_malformed_number_trailing_point(self):
        self.assertEqual(
            le.malformed_number("3.", 10),
            ("Malformed number '3.': a decimal point must be followed by digits", 10),
        )

    def test_malformed_number_too_many_digits(self):
        self.assertEqual(
            le.malformed_number("12345678901", 7),
            ("Malformed number '12345678901': "
             "a number can have at most 10 digits before the decimal point", 7),
        )
        message, _ = le.malformed_number("12345678901.5", 1)
        self.assertTrue(message.endswith("at most 10 digits before the decimal point"))

    def test_malformed_number_reason_order(self):
        # letters beat dots, two dots beat a trailing dot, a trailing dot beats length.
        self.assertIn("letters or _", le.malformed_number("3.4.5.score", 1)[0])
        self.assertIn("only one decimal point", le.malformed_number("3.4.", 1)[0])
        self.assertIn("followed by digits", le.malformed_number("12345678901.", 1)[0])

    def test_identifier_too_long(self):
        name = "this_name_is_way_too_long"
        self.assertEqual(
            le.identifier_too_long(name, 5),
            (f"Identifier too long '{name}': 25 characters, the limit is 16", 5),
        )

    def test_error_kind(self):
        self.assertEqual(le.error_kind(le.unknown_symbol("$", 1)[0]), "unknown_symbol")
        self.assertEqual(le.error_kind(le.unclosed_text('"a', 1)[0]), "unclosed_text")
        self.assertEqual(le.error_kind(le.malformed_number("3.", 1)[0]), "malformed_number")
        self.assertEqual(le.error_kind(le.identifier_too_long("a" * 17, 1)[0]), "identifier_too_long")
        self.assertIsNone(le.error_kind("something else"))


class TestScannerUsesMessages(unittest.TestCase):
    """The scanner reports each error through lexical_errors, with the right line."""

    def test_each_error_message(self):
        cases = [
            ("show $", le.unknown_symbol("$", 1)),
            ('show "abc', le.unclosed_text('"abc', 1)),
            ("let x = 12abc", le.malformed_number("12abc", 1)),
            ("let x = 3.4.5", le.malformed_number("3.4.5", 1)),
            ("let x = 3.", le.malformed_number("3.", 1)),
            ("let x = 12345678901", le.malformed_number("12345678901", 1)),
            ("let abcdefghijklmnopq = 1", le.identifier_too_long("abcdefghijklmnopq", 1)),
        ]
        for source, want in cases:
            with self.subTest(source=source):
                _, errors, _ = scanner.scan_sift_file(source)
                self.assertEqual(errors, [want])

    def test_identifier_length_limit(self):
        tokens, errors, _ = scanner.scan_sift_file("let abcdefghijklmnop = 1")
        self.assertEqual(errors, [])
        self.assertIn(("IDENTIFIER", 1, "abcdefghijklmnop"), tokens)

    def test_public_api_shapes(self):
        result = scanner.scan_sift_file('analysis A\nshow "x" $\nend')
        self.assertEqual(len(result), 3)
        tokens, errors, count = result
        self.assertEqual(count, len(tokens))
        for token in tokens:
            self.assertEqual(len(token), 3)
            self.assertIsInstance(token[0], str)
            self.assertIsInstance(token[1], int)
            self.assertIsInstance(token[2], str)
        for error in errors:
            self.assertEqual(len(error), 2)
            self.assertIsInstance(error[0], str)
            self.assertIsInstance(error[1], int)


class TestLineHandling(unittest.TestCase):

    def test_bom_file(self):
        fd, name = tempfile.mkstemp(suffix=".sift")
        os.close(fd)
        try:
            Path(name).write_text("analysis A\nlet x = 1\nend\n", encoding="utf-8-sig")
            self.assertTrue(Path(name).read_bytes().startswith(b"\xef\xbb\xbf"))
            tokens, errors, count = scan_file(name)
        finally:
            os.remove(name)
        self.assertEqual(errors, [])
        self.assertEqual(count, 7)
        self.assertEqual(tokens[0], ("KEYWORD", 1, "analysis"))

    def test_bom_only_stripped_at_start(self):
        _, errors, _ = scanner.scan_sift_file("show x \ufeff")
        self.assertEqual(errors, [le.unknown_symbol("\ufeff", 1)])

    def test_crlf_input(self):
        lf = scanner.scan_sift_file("analysis A\nlet x = 1\nend\n")
        crlf = scanner.scan_sift_file("analysis A\r\nlet x = 1\r\nend\r\n")
        cr = scanner.scan_sift_file("analysis A\rlet x = 1\rend\r")
        self.assertEqual(crlf, lf)
        self.assertEqual(cr, lf)
        self.assertEqual([t[1] for t in lf[0]], [1, 1, 2, 2, 2, 2, 3])

    def test_u2028_inside_text_keeps_line_numbers(self):
        tokens, errors, _ = scanner.scan_sift_file('show "a\u2028b"\nshow z')
        self.assertEqual(errors, [])
        self.assertEqual(
            tokens,
            [("KEYWORD", 1, "show"), ("TEXT", 1, '"a\u2028b"'),
             ("KEYWORD", 2, "show"), ("IDENTIFIER", 2, "z")],
        )

    def test_unclosed_text_does_not_affect_next_lines(self):
        tokens, errors, _ = scanner.scan_sift_file('show "abc\nlet y = 2')
        self.assertEqual(errors, [le.unclosed_text('"abc', 1)])
        self.assertEqual([t for t in tokens if t[1] == 2],
                         [("KEYWORD", 2, "let"), ("IDENTIFIER", 2, "y"),
                          ("OPERATOR", 2, "="), ("NUMBER", 2, "2")])


class TestSymbolTable(unittest.TestCase):

    def test_first_line_no_duplicates_lowercase(self):
        tokens, _, _ = scanner.scan_sift_file("let x = 1\nlet X = x + 1\nshow Total\nshow TOTAL")
        self.assertEqual(build_symbol_table(tokens),
                         [{"Identifier": "x", "First line": 1},
                          {"Identifier": "total", "First line": 3}])

    def test_keywords_excluded_functions_included(self):
        tokens, _, _ = scanner.scan_sift_file("let a = mean(t.c) + count(t)")
        names = [r["Identifier"] for r in build_symbol_table(tokens)]
        self.assertEqual(names, ["a", "mean", "t", "c", "count"])
        self.assertNotIn("let", names)

    def test_bad_lexemes_not_in_table(self):
        tokens, errors, _ = scanner.scan_sift_file("let abcdefghijklmnopqrstu = 12abc")
        self.assertEqual(len(errors), 2)
        self.assertEqual(build_symbol_table(tokens), [])

    def test_empty(self):
        self.assertEqual(build_symbol_table([]), [])
        self.assertEqual(format_symbol_table([]), "(no identifiers)")

    def test_format(self):
        rows = [{"Identifier": "oops", "First line": 2},
                {"Identifier": "a_very_long_name", "First line": 14}]
        self.assertEqual(
            format_symbol_table(rows),
            "Identifier        First line\n"
            "----------------  ----------\n"
            "oops              2\n"
            "a_very_long_name  14",
        )


if __name__ == "__main__":
    unittest.main()
