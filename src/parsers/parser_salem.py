
"""Salem's SLR parser using the shared grammar and parsing table."""

from parsers import parser_common
from parse_tree import Node


def tree_to_text(node, level=0):
    """Display the parse tree with indentation."""
    if node.lexeme is not None:
        label = f"{node.symbol}: {node.lexeme}"
    else:
        label = f"{node.symbol} [r{node.rule}]"
        if not node.children:
            label += " -> ε"

    lines = ["  " * level + label]

    for child in node.children:
        lines.append(tree_to_text(child, level + 1))

    return "\n".join(lines)


def parse_tokens(scanner_tokens):
    action_table, goto_table = parser_common.load_parser_data()
    rules = parser_common.load_grammar_rules()
    tokens = parser_common.map_tokens_to_terminal(scanner_tokens)

    stack = [0]
    nodes = []
    trace = []
    pos = 0

    while True:
        state = stack[-1]
        terminal, line, lexeme = tokens[pos]
        action = action_table[state].get(terminal)

        row = {
            "step": len(trace) + 1,
            "stack": " ".join(map(str, stack)),
            "input": " ".join(t[0] for t in tokens[pos:]),
            "action": ""
        }

        # Syntax error
        if action is None:
            expected = list(action_table[state])
            names = {
                "ID": "a name",
                "NUMLIT": "a number",
                "STRLIT": "a text value",
                "$": "end of input"
            }

            expected_text = ", ".join(
                names.get(t, t.lower() if t.isalpha() else t)
                for t in expected
            ) or "a valid token"

            found = "end of input" if terminal == "$" else lexeme

            row["action"] = "error"
            trace.append(row)

            message = f"Line {line}: I expected {expected_text}, but found {found}."

            return {
                "success": False,
                "trace": trace,
                "tree": None,
                "tree_text": "",
                "error": message
            }

        kind, value = action

        # Shift
        if kind == "s":
            row["action"] = f"s{value}"
            trace.append(row)

            stack.extend([terminal, value])
            nodes.append(Node(symbol=terminal, lexeme=lexeme, line=line))
            pos += 1

        # Reduce
        elif kind == "r":
            left, right = rules[value]
            count = len(right)

            row["action"] = f"r{value}: {left} -> {' '.join(right) if right else 'ε'}"
            trace.append(row)

            if count == 0:
                children = []
            else:
                children = nodes[-count:]
                del nodes[-count:]
                del stack[-2 * count:]

            next_state = goto_table[(stack[-1], left)]
            stack.extend([left, next_state])

            nodes.append(
                Node(
                    symbol=left,
                    rule=value,
                    children=children,
                    line=children[0].line if children else line
                )
            )

        # Accept
        elif kind == "acc":
            row["action"] = "accept"
            trace.append(row)

            root = nodes[-1]

            return {
                "success": True,
                "trace": trace,
                "tree": root,
                "tree_text": tree_to_text(root),
                "error": None
            }

        else:
            raise ValueError(f"Unknown parser action: {kind}")
