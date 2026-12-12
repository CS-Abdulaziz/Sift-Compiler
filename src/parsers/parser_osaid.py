"""Osaid Jameel's table-driven SLR parser, using the team's shared tables.

The driver maintains a state/symbol stack and a parallel node stack. It returns
the same (trace, tree, syntax_error) contract as the team's approved driver.
"""

from parse_tree import Node
from parser_support import load_tables
from parsers.parser_common import map_tokens_to_terminal


DISPLAY = {
    'ID': 'a name', 'NUMLIT': 'a number', 'STRLIT': 'a text value',
    'ASSIGN': '=', 'RELOP': 'a comparison (==, !=, <, >, <=, >=)',
    'NUMBER_T': 'number', 'TEXT_T': 'text', '$': 'end of input',
}


def display_terminal(terminal):
    return DISPLAY.get(terminal, terminal.lower() if terminal.isalpha() else terminal)


def parse_driver(scanner_tokens):
    actions, gotos, rules = load_tables()
    stream = map_tokens_to_terminal(scanner_tokens)
    stack, nodes = [0], []
    cursor = 0
    trace = [('step', 'stack', 'input', 'action')]

    while True:
        terminal, line, lexeme = stream[cursor]
        choices = actions[stack[-1]]
        instruction = choices.get(terminal)
        row = (len(trace) - 1, stack.copy(), stream[cursor:])

        if instruction is None:
            trace.append((*row, 'error'))
            expected = ', '.join(display_terminal(t) for t in choices)
            message = f'Line {line}: I expected {expected}, but found {lexeme}.'
            return trace, None, message

        operation, value = instruction
        if operation == 'acc':
            trace.append((*row, 'accept'))
            return trace, nodes[-1], None

        if operation == 's':
            trace.append((*row, f'shift {value}'))
            stack.extend((terminal, value))
            nodes.append(Node(terminal, lexeme=lexeme, line=line))
            cursor += 1
            continue

        if operation != 'r':
            raise ValueError(f'Unknown parsing action: {operation}')

        lhs, rhs = rules[value]
        trace.append((*row, f'reduce r{value}: {lhs} -> {" ".join(rhs) or "ε"}'))
        count = len(rhs)
        # An epsilon production removes zero items, not the entire stack.
        children = nodes[-count:] if count else []
        if count:
            del nodes[-count:]
            del stack[-2 * count:]
        target = gotos[(stack[-1], lhs)]
        stack.extend((lhs, target))
        first_line = next((child.line for child in children if child.line is not None), line)
        nodes.append(Node(lhs, rule=value, children=children, line=first_line))


def trace_rows(trace):
    return [
        {'Step': step, 'Stack': ' '.join(map(str, stack)),
         'Input': ' '.join(token[0] for token in remaining), 'Action': action}
        for step, stack, remaining, action in trace[1:]
    ]


def tree_text(root):
    """Include lexemes and production numbers in the indented tree."""
    if root is None:
        return ''
    lines = []
    pending = [(root, 0)]
    while pending:
        node, depth = pending.pop()
        label = f'{node.symbol}: {node.lexeme}' if node.lexeme is not None else f'{node.symbol} [r{node.rule}]'
        if node.lexeme is None and not node.children:
            label += ' -> ε'
        lines.append('  ' * depth + label)
        pending.extend((child, depth + 1) for child in reversed(node.children))
    return '\n'.join(lines)


def format_trace(trace):
    rows = trace_rows(trace)
    header = 'Step\tStack\tInput\tAction'
    return '\n'.join([header] + ['\t'.join(str(row[key]) for key in ('Step', 'Stack', 'Input', 'Action')) for row in rows])
