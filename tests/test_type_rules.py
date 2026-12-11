"""Tests for src/type_rules.py, using trees from my parser and a fake table.

Run from the repo root: python -m unittest tests.test_type_rules -v
"""
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))

import type_rules  # noqa: E402
from parsers import parser_omar  # noqa: E402
from scopes import Entry  # noqa: E402

SEMANTIC_DIR = REPO_ROOT / "tests" / "semantic"
EXPECT_PREFIX = "# expect:"
NO_ERRORS = "no errors"
MESSAGE_SEPARATOR = " | "
# Name and scope messages belong to checker.py, which is not finished yet.
CHECKER_MARK = "[checker] "

EMPTY_STATEMENTS_RULE = 3
LOAD_RULE = 4
LET_RULE = 5
ASSIGN_RULE = 6
KEEP_RULE = 7
SHOW_RULE = 9
PLOT_RULE = 10
IF_RULE = 11
IF_OTHERWISE_RULE = 12
COLUMNS_LIST_RULE = 13
TYPE_KEYWORDS = {"NUMBER_T": "number", "TEXT_T": "text"}

PARSER_TABLES = parser_omar.load_parser_tables()


class FakeSymbolTable:
    """One flat scope plus each table's columns, like scopes.SymbolTable."""

    def __init__(self):
        self.entries = {}
        self.columns = {}

    def declare(self, name, kind, type_, line):
        # Keep the first entry; the real table reports duplicates.
        if name not in self.entries:
            self.entries[name] = Entry(name, kind, type_, "global", line)

    def add_table(self, table, columns, line):
        self.declare(table, "table", "table", line)
        self.columns[table] = dict(columns)

    def lookup(self, name):
        return self.entries.get(name)

    def column_type(self, table, column):
        table_columns = self.columns.get(table, {})
        return table_columns.get(column)


def parse_tree(source):
    """Parse a valid program with my driver and return its tree."""
    result = parser_omar.parse_source(source, PARSER_TABLES)
    if not result.accepted:
        message = f"test program does not parse: {result.error_message}"
        raise AssertionError(message)
    return result.tree


def statements_of(stmts_node):
    """Return the stmt nodes of a stmts node, in source order."""
    # stmts -> stmts stmt is left-recursive, so the last stmt is on top.
    statements = []
    while stmts_node.rule != EMPTY_STATEMENTS_RULE:
        statements.append(stmts_node.children[1])
        stmts_node = stmts_node.children[0]
    statements.reverse()
    return statements


def load_columns(cols_node):
    """Return {column: type} from the cols node of a load statement."""
    pairs = []
    while True:
        col_node = cols_node.children[-1]
        column_name = col_node.children[0].lexeme
        type_symbol = col_node.children[1].children[0].symbol
        pairs.append((column_name, TYPE_KEYWORDS[type_symbol]))
        if cols_node.rule != COLUMNS_LIST_RULE:
            break
        cols_node = cols_node.children[0]
    pairs.reverse()
    return dict(pairs)


def check_statements(stmts_node, symtab):
    """Call the type rules for every statement, as checker.py will."""
    errors = []
    for stmt in statements_of(stmts_node):
        errors += check_statement(stmt, symtab)
    return errors


def check_statement(stmt, symtab):
    """Return the type-rule errors of one statement."""
    parts = stmt.children
    if stmt.rule == LOAD_RULE:
        columns = load_columns(parts[6])
        symtab.add_table(parts[1].lexeme, columns, parts[1].line)
        return []
    if stmt.rule == LET_RULE:
        value_type, errors = type_rules.type_of(parts[3], None, symtab)
        symtab.declare(parts[1].lexeme, "variable", value_type, parts[1].line)
        return errors
    if stmt.rule == ASSIGN_RULE:
        name, line = parts[0].lexeme, parts[0].line
        value_type, errors = type_rules.type_of(parts[2], None, symtab)
        return errors + type_rules.check_assign(name, value_type, symtab, line)
    if stmt.rule == KEEP_RULE:
        table = parts[1].lexeme
        return type_rules.check_condition(parts[3], table, symtab)
    if stmt.rule == SHOW_RULE:
        _, errors = type_rules.type_of(parts[1], None, symtab)
        return errors
    if stmt.rule == PLOT_RULE:
        table, y, x = parts[2].lexeme, parts[3].lexeme, parts[5].lexeme
        return type_rules.check_plot(table, y, x, symtab, parts[0].line)
    if stmt.rule in (IF_RULE, IF_OTHERWISE_RULE):
        return check_if(stmt, symtab)
    return []


def check_if(stmt, symtab):
    """Return the errors of an if statement: its condition and its bodies."""
    parts = stmt.children
    errors = type_rules.check_condition(parts[1], None, symtab)
    bodies = [parts[3]]
    if stmt.rule == IF_OTHERWISE_RULE:
        bodies.append(parts[5])
    for body in bodies:
        errors += check_statements(body, symtab)
    return errors


def check_program(source):
    """Return a program's type-rule errors as 'Line N: message' strings."""
    program = parse_tree(source)
    errors = check_statements(program.children[2], FakeSymbolTable())
    lines = []
    for message, line in errors:
        lines.append(f"Line {line}: {message}")
    return lines


def read_expectation(source):
    """Split the '# expect:' line into (own messages, checker messages)."""
    first_line = source.splitlines()[0]
    expected_text = first_line[len(EXPECT_PREFIX):].strip()
    if expected_text == NO_ERRORS:
        return [], []

    own_messages = []
    checker_messages = []
    for message in expected_text.split(MESSAGE_SEPARATOR):
        if message.startswith(CHECKER_MARK):
            checker_messages.append(message[len(CHECKER_MARK):])
        else:
            own_messages.append(message)
    return own_messages, checker_messages


def build_symbol_table():
    """Table sales, plus variables total (number) and name (text)."""
    symtab = FakeSymbolTable()
    symtab.add_table("sales", {"city": "text", "amount": "number"}, 1)
    symtab.declare("total", "variable", "number", 1)
    symtab.declare("name", "variable", "text", 1)
    return symtab


def expression(text):
    """Return the expr node of 'show <text>' (on line 2)."""
    program = parse_tree(f"analysis T\nshow {text}\nend")
    show_stmt = statements_of(program.children[2])[0]
    return show_stmt.children[1]


def condition(text):
    """Return the cond node of 'if <text> then' (on line 2)."""
    program = parse_tree(f"analysis T\nif {text} then\ndone\nend")
    if_stmt = statements_of(program.children[2])[0]
    return if_stmt.children[1]


class TestSemanticPrograms(unittest.TestCase):
    """tests/semantic/*.sift against their '# expect:' lines."""

    def test_has_five_programs(self):
        self.assertEqual(len(sorted(SEMANTIC_DIR.glob("*.sift"))), 5)

    def test_type_rule_messages(self):
        for path in sorted(SEMANTIC_DIR.glob("*.sift")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(file=path.name):
                own_messages, _ = read_expectation(source)
                self.assertEqual(check_program(source), own_messages)

    def test_checker_messages_not_checked_yet(self):
        pending = []
        for path in sorted(SEMANTIC_DIR.glob("*.sift")):
            source = path.read_text(encoding="utf-8")
            _, checker_messages = read_expectation(source)
            for message in checker_messages:
                pending.append(f"{path.name}: {message}")
        reason = (
            f"not checked yet (checker.py is a stub): "
            f"{len(pending)} messages: " + "; ".join(pending)
        )
        self.skipTest(reason)


class TestValueTypes(unittest.TestCase):
    """Rules 1, 3, 4, 5 and 6: the type of a value."""

    def setUp(self):
        self.symtab = build_symbol_table()

    def type_of(self, text, table=None):
        return type_rules.type_of(expression(text), table, self.symtab)

    def assert_type_error(self, text, message):
        self.assertEqual(self.type_of(text), (None, [(message, 2)]))

    def test_rule_1_literals(self):
        self.assertEqual(self.type_of("60"), ("number", []))
        self.assertEqual(self.type_of('"hi"'), ("text", []))

    def test_rule_3_numbers(self):
        result = self.type_of("(total - 1) * 2 / total + 3")
        self.assertEqual(result, ("number", []))

    def test_rule_4_plus_joins_text(self):
        self.assertEqual(self.type_of('"Total: " + total'), ("text", []))
        self.assertEqual(self.type_of('total + " items"'), ("text", []))

    def test_rule_4_minus_on_text(self):
        self.assert_type_error(
            "name - 1",
            "- needs numbers on both sides, but name is text.",
        )
        self.assert_type_error(
            '2 * "x"',
            '* needs numbers on both sides, but "x" is text.',
        )
        self.assert_type_error(
            "(name + 1) / 2",
            "/ needs numbers on both sides, but the left side is text.",
        )

    def test_table_in_arithmetic(self):
        self.assert_type_error(
            "sales + 1",
            "+ needs numbers or text, but sales is a table.",
        )

    def test_rule_5_aggregates(self):
        for func in ("mean", "sum", "min", "max"):
            with self.subTest(func=func):
                result = self.type_of(f"{func}(sales.amount)")
                self.assertEqual(result, ("number", []))
        self.assert_type_error(
            "mean(sales.city)",
            "mean needs a number column, but city is text.",
        )

    def test_rule_5_whole_table_or_variable(self):
        self.assert_type_error(
            "sum(sales)",
            "sum needs one column of a table, not the whole table sales.",
        )
        self.assert_type_error(
            "max(total)",
            "max needs one column of a table, but total is a number.",
        )

    def test_rule_6_count(self):
        self.assertEqual(self.type_of("count(sales)"), ("number", []))
        self.assert_type_error(
            "count(total)",
            "count needs a table, but total is a number.",
        )
        self.assert_type_error(
            "count(sales.city)",
            "count needs a table, not a column such as sales.city.",
        )

    def test_unknown_function(self):
        message = (
            "avg is not a function. Use mean, sum, min or max with a column, "
            "or count with a table."
        )
        self.assert_type_error("avg(sales.amount)", message)
        self.assert_type_error("avg(sales)", message)

    def test_unknown_names_give_no_message(self):
        # Name checks belong to checker.py, so type_rules stays silent here.
        unknown_cases = (
            "totl",
            "totl + 1",
            "mean(sales.price)",
            "mean(shop.amount)",
            "count(shop)",
        )
        for text in unknown_cases:
            with self.subTest(text=text):
                self.assertEqual(self.type_of(text), (None, []))

    def test_unknown_type_entry_gives_no_message(self):
        self.symtab.declare("broken", "variable", None, 1)
        self.assertEqual(self.type_of("broken - 1"), (None, []))

    def test_no_cascade(self):
        _, errors = self.type_of("(name - 1) * 2 + 3")
        message = "- needs numbers on both sides, but name is text."
        self.assertEqual(errors, [(message, 2)])

    def test_column_names_inside_keep(self):
        result = self.type_of("amount * 2", table="sales")
        self.assertEqual(result, ("number", []))
        self.assertEqual(self.type_of("amount"), (None, []))


class TestConditions(unittest.TestCase):
    """Rule 7: comparisons in keep and if."""

    def setUp(self):
        self.symtab = build_symbol_table()

    def check(self, text, table=None):
        cond_node = condition(text)
        return type_rules.check_condition(cond_node, table, self.symtab)

    def test_valid(self):
        valid_cases = ("total > 3", "total + 1 <= 10", 'name == "A"',
                       'name != "B"')
        for text in valid_cases:
            with self.subTest(text=text):
                self.assertEqual(self.check(text), [])
        self.assertEqual(self.check('city == "Riyadh"', table="sales"), [])

    def test_number_and_text(self):
        message = (
            'amount is a number and "big" is text, '
            'so they cannot be compared.'
        )
        errors = self.check('amount == "big"', table="sales")
        self.assertEqual(errors, [(message, 2)])

        message = (
            "name is text and the right side is a number, "
            "so they cannot be compared."
        )
        self.assertEqual(self.check("name > total + 1"), [(message, 2)])

    def test_order_on_text(self):
        message = (
            "< can only compare numbers, but name is text. "
            "Use == or != for text."
        )
        self.assertEqual(self.check('name < "M"'), [(message, 2)])

    def test_table_in_condition(self):
        message = "sales is a table, so it cannot be compared."
        self.assertEqual(self.check("sales == 1"), [(message, 2)])

    def test_errors_inside_sides(self):
        message = "- needs numbers on both sides, but name is text."
        self.assertEqual(self.check("name - 1 > 0"), [(message, 2)])

    def test_unknown_name(self):
        self.assertEqual(self.check("price > 100", table="sales"), [])


class TestAssignAggregatePlot(unittest.TestCase):
    """Rules 2, 5 and 8 through their own functions."""

    def setUp(self):
        self.symtab = build_symbol_table()

    def assign(self, name, new_type):
        return type_rules.check_assign(name, new_type, self.symtab, 7)

    def aggregate(self, func, column):
        return type_rules.check_aggregate(
            func, "sales", column, self.symtab, 3
        )

    def plot(self, table, y, x):
        return type_rules.check_plot(table, y, x, self.symtab, 9)

    def test_rule_2_assign(self):
        self.assertEqual(self.assign("total", "number"), [])
        message = "total is a number, so it cannot be given a text value."
        self.assertEqual(self.assign("total", "text"), [(message, 7)])
        message = "name is text, so it cannot be given a number value."
        self.assertEqual(self.assign("name", "number"), [(message, 7)])
        message = "sales is a table, so it cannot be changed with =."
        self.assertEqual(self.assign("sales", "number"), [(message, 7)])

    def test_rule_2_unknown(self):
        self.assertEqual(self.assign("totl", "number"), [])
        self.assertEqual(self.assign("total", None), [])

    def test_rule_5_check_aggregate(self):
        self.assertEqual(self.aggregate("sum", "amount"), [])
        message = "mean needs a number column, but city is text."
        self.assertEqual(self.aggregate("mean", "city"), [(message, 3)])
        self.assertEqual(self.aggregate("mean", "date"), [])

    def test_rule_8_plot(self):
        self.assertEqual(self.plot("sales", "amount", "city"), [])
        self.assertEqual(self.plot("sales", "amount", "amount"), [])
        message = "plot needs a number column for y, but city is text."
        self.assertEqual(self.plot("sales", "city", "amount"), [(message, 9)])
        self.assertEqual(self.plot("sales", "date", "city"), [])
        self.assertEqual(self.plot("shop", "amount", "city"), [])


if __name__ == "__main__":
    unittest.main()
