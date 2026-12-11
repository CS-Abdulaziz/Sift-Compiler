"""SLR(1) shift-reduce parser driver for Sift (Phase 2, my own part).

It follows the shared ACTION and GOTO tables, records a trace row for every
step, and returns either the parse tree or one syntax error message.
"""
from dataclasses import dataclass, field

import scanner
from parse_tree import Node
from parsers import parser_common


SHIFT = 's'
REDUCE = 'r'
ACCEPT = 'acc'
END_MARKER = '$'
START_STATE = 0
INPUT_PREVIEW_LENGTH = 8
EPSILON = 'ε'
TREE_INDENT = '  '
COLUMN_GAP = '  '
LEXICAL_STOP_MESSAGE = 'Lexical errors found, so parsing did not start.'

# Names used in error messages; other terminals are shown in lowercase.
TERMINAL_NAMES = {
    'ID': 'a name',
    'NUMLIT': 'a number',
    'STRLIT': 'a text',
    'RELOP': 'a comparison',
    'ASSIGN': '=',
    'NUMBER_T': 'number',
    'TEXT_T': 'text',
    END_MARKER: 'end of input',
}

TRACE_HEADERS = ('Step', 'Stack', 'Input', 'Action')


@dataclass
class ParserTables:
    """The shared ACTION table, GOTO table and grammar rules."""
    action: dict
    goto: dict
    rules: dict


@dataclass
class ParseResult:
    """The trace of one parse, and either a tree or an error."""
    accepted: bool
    trace_rows: list
    tree: Node | None = None
    error_message: str | None = None
    lexical_errors: list = field(default_factory=list)


def load_parser_tables():
    """Load the shared tables and grammar rules."""
    action_table, goto_table = parser_common.load_parser_data()
    rules = parser_common.load_grammar_rules()
    return ParserTables(action_table, goto_table, rules)


def parse_source(source, tables):
    """Scan the Sift source text, then parse it."""
    scanner_tokens, lexical_errors, _ = scanner.scan_sift_file(source)

    # The parser would only see a broken token list, so stop here.
    if lexical_errors:
        return ParseResult(
            False,
            [],
            error_message=LEXICAL_STOP_MESSAGE,
            lexical_errors=lexical_errors,
        )

    parser_tokens = parser_common.map_tokens_to_terminal(scanner_tokens)
    return parse_tokens(parser_tokens, tables)


def parse_tokens(parser_tokens, tables):
    """Run the shift-reduce loop on (terminal, line, lexeme) tokens."""
    state_stack = [START_STATE]
    node_stack = []
    trace_rows = []
    token_index = 0
    step = 1

    while True:
        current_token = parser_tokens[token_index]
        state_actions = tables.action[state_stack[-1]]
        action_entry = state_actions.get(current_token[0])
        remaining_tokens = parser_tokens[token_index:]

        if action_entry is None:
            row = build_trace_row(
                step, state_stack, node_stack, remaining_tokens, 'error'
            )
            trace_rows.append(row)
            message = build_expected_message(state_actions, current_token)
            return ParseResult(False, trace_rows, error_message=message)

        action_text = describe_action(action_entry, tables.rules)
        row = build_trace_row(
            step, state_stack, node_stack, remaining_tokens, action_text
        )
        trace_rows.append(row)

        action_kind, action_target = action_entry
        if action_kind == ACCEPT:
            return ParseResult(True, trace_rows, tree=node_stack[-1])
        if action_kind == SHIFT:
            apply_shift(state_stack, node_stack, current_token, action_target)
            token_index += 1
        elif action_kind == REDUCE:
            apply_reduce(state_stack, node_stack, action_target, tables)
        step += 1


def apply_shift(state_stack, node_stack, current_token, next_state):
    """Push the next state and a leaf node for the token."""
    terminal, line, lexeme = current_token
    state_stack.append(next_state)
    node_stack.append(Node(terminal, lexeme=lexeme, line=line))


def apply_reduce(state_stack, node_stack, rule_number, tables):
    """Replace the rule's right side by its left side and GOTO state."""
    left_side, right_side = tables.rules[rule_number]

    # An ε rule pops nothing, so the cut point is the end of the stack.
    cut_point = len(node_stack) - len(right_side)
    children = node_stack[cut_point:]
    del node_stack[cut_point:]
    del state_stack[cut_point + 1:]

    new_node = Node(
        left_side,
        rule=rule_number,
        children=children,
        line=first_line_of(children),
    )
    node_stack.append(new_node)
    state_stack.append(tables.goto[(state_stack[-1], left_side)])


def first_line_of(nodes):
    """Return the first known line among the nodes, or None."""
    for node in nodes:
        if node.line is not None:
            return node.line
    return None


def build_trace_row(step, state_stack, node_stack, remaining_tokens,
                    action_text):
    """Return one trace row as (step, stack, input, action) strings."""
    # The stack is shown as states and symbols in turn: 0 ANALYSIS 2 ID 4
    stack_parts = [str(state_stack[0])]
    for node, state in zip(node_stack, state_stack[1:]):
        stack_parts.append(node.symbol)
        stack_parts.append(str(state))

    input_parts = []
    for token in remaining_tokens[:INPUT_PREVIEW_LENGTH]:
        input_parts.append(token[0])
    if len(remaining_tokens) > INPUT_PREVIEW_LENGTH:
        input_parts.append('...')

    stack_text = ' '.join(stack_parts)
    input_text = ' '.join(input_parts)
    return (str(step), stack_text, input_text, action_text)


def describe_action(action_entry, rules):
    """Return a short text for one ACTION entry, e.g. 'shift 4'."""
    action_kind, action_target = action_entry
    if action_kind == ACCEPT:
        return 'accept'
    if action_kind == SHIFT:
        return f'shift {action_target}'

    left_side, right_side = rules[action_target]
    if right_side:
        right_text = ' '.join(right_side)
    else:
        right_text = EPSILON
    return f'reduce {action_target}: {left_side} → {right_text}'


def build_expected_message(state_actions, current_token):
    """Return 'Line N: I expected X, but found Y.' for a syntax error."""
    _, line, lexeme = current_token

    # List each readable name once, even if two terminals share it.
    expected_names = []
    for terminal in state_actions:
        name = describe_terminal(terminal)
        if name not in expected_names:
            expected_names.append(name)

    if len(expected_names) == 1:
        expected_text = expected_names[0]
    else:
        first_names = ', '.join(expected_names[:-1])
        expected_text = f'{first_names} or {expected_names[-1]}'
    return f'Line {line}: I expected {expected_text}, but found {lexeme}.'


def describe_terminal(terminal):
    return TERMINAL_NAMES.get(terminal, terminal.lower())


def format_trace(trace_rows):
    """Return the trace rows as an aligned text table."""
    all_rows = [TRACE_HEADERS] + trace_rows
    widths = column_widths(all_rows)

    lines = []
    for row in all_rows:
        padded_cells = []
        for cell, width in zip(row, widths):
            padded_cells.append(cell.ljust(width))
        lines.append(COLUMN_GAP.join(padded_cells).rstrip())

    dashes = []
    for width in widths:
        dashes.append('-' * width)
    lines.insert(1, COLUMN_GAP.join(dashes))
    return '\n'.join(lines)


def column_widths(rows):
    """Return the width of the widest cell in each column."""
    widths = [0] * len(TRACE_HEADERS)
    for row in rows:
        for column, cell in enumerate(row):
            widths[column] = max(widths[column], len(cell))
    return widths


def format_tree(node):
    """Return the parse tree as indented text, one node per line."""
    return '\n'.join(collect_tree_lines(node, 0))


def collect_tree_lines(node, depth):
    """Return the text lines for a node and all its children."""
    indent = TREE_INDENT * depth
    if node.rule is None:
        return [f'{indent}{node.symbol}  {node.lexeme}']
    if not node.children:
        return [f'{indent}{node.symbol}  ({EPSILON})']

    lines = [f'{indent}{node.symbol}']
    for child in node.children:
        lines.extend(collect_tree_lines(child, depth + 1))
    return lines
