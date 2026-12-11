"""
Phase 3 — type rules and their error messages (section 5.2 of the project).
Owner: Member 3. Called by checker.py.
Every function returns a list of (message, line).
"""

NUMBER = 'number'
TEXT = 'text'
TABLE = 'table'
TABLE_KIND = 'table'

AGGREGATE_FUNCTIONS = ('mean', 'sum', 'min', 'max')
COUNT_FUNCTION = 'count'
EQUALITY_OPERATORS = ('==', '!=')
TEXT_JOIN_OPERATOR = '+'
LEFT_SIDE = 'the left side'
RIGHT_SIDE = 'the right side'

# Grammar rule numbers from data/grammar.txt.
# Rules 25 and 28 are expr -> term and term -> factor.
PASS_THROUGH_RULES = (25, 28)
BINARY_RULES = (23, 24, 26, 27)
NUMBER_LITERAL_RULE = 29
TEXT_LITERAL_RULE = 30
NAME_RULE = 31
AGGREGATE_RULE = 32
COUNT_RULE = 33
BRACKETS_RULE = 34

TYPE_WITH_ARTICLE = {NUMBER: 'a number', TEXT: 'text', TABLE: 'a table'}


def type_of(expr_node, table, symtab):
    """Return (type, errors); table is the keep table, else None."""
    rule = expr_node.rule
    children = expr_node.children

    if rule in PASS_THROUGH_RULES:
        return type_of(children[0], table, symtab)
    if rule == BRACKETS_RULE:
        return type_of(children[1], table, symtab)
    if rule in BINARY_RULES:
        return type_of_binary(expr_node, table, symtab)
    if rule == NUMBER_LITERAL_RULE:
        return NUMBER, []
    if rule == TEXT_LITERAL_RULE:
        return TEXT, []
    if rule == NAME_RULE:
        return type_of_name(children[0].lexeme, table, symtab), []
    if rule == AGGREGATE_RULE:
        return type_of_column_call(expr_node, symtab)
    if rule == COUNT_RULE:
        return type_of_table_call(expr_node, symtab)
    return None, []


def check_condition(cond_node, table, symtab):
    """Rule 7: compare two numbers, or two texts with == or !=."""
    left_node, relop_node, right_node = cond_node.children
    left_type, errors = type_of(left_node, table, symtab)
    right_type, right_errors = type_of(right_node, table, symtab)
    errors = errors + right_errors

    # A side that already failed (or an unknown name) is not checked again.
    if left_type is None or right_type is None:
        return errors

    operator = relop_node.lexeme
    line = relop_node.line
    left_text = describe_operand(left_node, LEFT_SIDE)
    right_text = describe_operand(right_node, RIGHT_SIDE)

    if left_type == TABLE:
        message = f'{left_text} is a table, so it cannot be compared.'
    elif right_type == TABLE:
        message = f'{right_text} is a table, so it cannot be compared.'
    elif left_type != right_type:
        message = (
            f'{left_text} is {TYPE_WITH_ARTICLE[left_type]} and '
            f'{right_text} is {TYPE_WITH_ARTICLE[right_type]}, '
            f'so they cannot be compared.'
        )
    elif left_type == TEXT and operator not in EQUALITY_OPERATORS:
        message = (
            f'{operator} can only compare numbers, but {left_text} is text. '
            f'Use == or != for text.'
        )
    else:
        return errors
    return errors + [(message, line)]


def check_assign(name, new_type, symtab, line):
    """Rule 2: x = e2 must keep the type x was made with."""
    entry = known_entry(name, symtab)
    if entry is None or new_type is None:
        return []
    if entry.kind == TABLE_KIND:
        return [(f'{name} is a table, so it cannot be changed with =.', line)]
    if entry.type != new_type:
        message = (
            f'{name} is {TYPE_WITH_ARTICLE[entry.type]}, '
            f'so it cannot be given a {new_type} value.'
        )
        return [(message, line)]
    return []


def check_aggregate(func, table, column, symtab, line):
    """Rule 5: mean, sum, min and max need a number column."""
    column_type = symtab.column_type(table, column)
    if column_type is None or column_type == NUMBER:
        return []
    message = f'{func} needs a number column, but {column} is {column_type}.'
    return [(message, line)]


def check_plot(table, y, x, symtab, line):
    """Rule 8: plot needs a number column for y; x can be any column."""
    y_type = symtab.column_type(table, y)
    if y_type is None or y_type == NUMBER:
        return []
    message = f'plot needs a number column for y, but {y} is {y_type}.'
    return [(message, line)]


def type_of_name(name, table, symtab):
    """Return the name's type, or None when it cannot be found."""
    # Inside keep t where ..., a name is looked up in t's columns first.
    if table is not None:
        column_type = symtab.column_type(table, name)
        if column_type is not None:
            return column_type
    entry = known_entry(name, symtab)
    if entry is None:
        return None
    return entry.type


def known_entry(name, symtab):
    """Return the name's Entry, or None if it is missing or untyped."""
    entry = symtab.lookup(name)
    if entry is None or entry.type is None:
        return None
    return entry


def type_of_binary(expr_node, table, symtab):
    """Rules 3 and 4 for + - * /. Returns (type, errors)."""
    left_node, operator_node, right_node = expr_node.children
    left_type, errors = type_of(left_node, table, symtab)
    right_type, right_errors = type_of(right_node, table, symtab)
    errors = errors + right_errors
    if left_type is None or right_type is None:
        return None, errors

    operator = operator_node.symbol
    line = operator_node.line
    sides = [
        (left_node, left_type, LEFT_SIDE),
        (right_node, right_type, RIGHT_SIDE),
    ]
    for side_node, side_type, side_name in sides:
        side_text = describe_operand(side_node, side_name)
        if side_type == TABLE:
            message = (
                f'{operator} needs numbers or text, '
                f'but {side_text} is a table.'
            )
            return None, errors + [(message, line)]
        if side_type == TEXT and operator != TEXT_JOIN_OPERATOR:
            message = (
                f'{operator} needs numbers on both sides, '
                f'but {side_text} is text.'
            )
            return None, errors + [(message, line)]

    if TEXT in (left_type, right_type):
        return TEXT, errors
    return NUMBER, errors


def type_of_column_call(call_node, symtab):
    """Rules 5 and 6 for f(t.c). Returns (type, errors)."""
    func_node, _, table_node, _, column_node, _ = call_node.children
    func = func_node.lexeme
    line = func_node.line
    table = table_node.lexeme
    column = column_node.lexeme

    if func == COUNT_FUNCTION:
        message = (
            f'count needs a table, not a column such as {table}.{column}.'
        )
        return None, [(message, line)]
    if func not in AGGREGATE_FUNCTIONS:
        return None, [(unknown_function_message(func), line)]

    errors = check_aggregate(func, table, column, symtab, line)
    if errors or symtab.column_type(table, column) is None:
        return None, errors
    return NUMBER, []


def type_of_table_call(call_node, symtab):
    """Rules 5 and 6 for f(t). Returns (type, errors)."""
    func_node, _, argument_node, _ = call_node.children
    func = func_node.lexeme
    line = func_node.line
    argument = argument_node.lexeme

    if func not in AGGREGATE_FUNCTIONS and func != COUNT_FUNCTION:
        return None, [(unknown_function_message(func), line)]

    entry = known_entry(argument, symtab)
    if entry is None:
        return None, []

    if func in AGGREGATE_FUNCTIONS:
        if entry.kind == TABLE_KIND:
            message = (
                f'{func} needs one column of a table, '
                f'not the whole table {argument}.'
            )
        else:
            message = (
                f'{func} needs one column of a table, '
                f'but {argument} is {TYPE_WITH_ARTICLE[entry.type]}.'
            )
        return None, [(message, line)]

    if entry.kind != TABLE_KIND:
        message = (
            f'count needs a table, '
            f'but {argument} is {TYPE_WITH_ARTICLE[entry.type]}.'
        )
        return None, [(message, line)]
    return NUMBER, []


def unknown_function_message(func):
    """Return the message for a name used like a function."""
    return (
        f'{func} is not a function. Use mean, sum, min or max with a column, '
        f'or count with a table.'
    )


def describe_operand(node, side_name):
    """Return the operand's own text if it is one token, else side_name."""
    # Follow single-child chains (expr -> term -> factor -> ID) to one token.
    while len(node.children) == 1:
        node = node.children[0]
    if node.rule is None:
        return node.lexeme
    return side_name
