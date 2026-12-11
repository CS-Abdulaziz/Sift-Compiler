"""
Parse tree node shared by the parser (Phase 2) and the checker / code generator (Phase 3).
"""

class Node:
    def __init__(self, symbol, rule=None, children=None, lexeme=None, line=None):
        self.symbol = symbol                                        # grammar symbol: 'stmt', 'expr', 'ID', 'NUMLIT', ...
        self.rule = rule                                            # production used (non-terminals only), e.g. 4 = load
        self.children = children if children is not None else []   # in RHS order; [] for terminals and for ε (rule 3)
        self.lexeme = lexeme                                        # terminals only: 'students', '60', '"students.csv"'
        self.line = line                                            # terminals: token line; non-terminals: line of first token

    def __repr__(self):
        return (f"Node(symbol={self.symbol!r}, rule={self.rule!r}, "
                f"children={len(self.children)}, lexeme={self.lexeme!r}, line={self.line!r})")

def format_parse_tree(root: Node, depth=0) -> list:

    indent = '  ' * depth                      
    label = root.symbol

    lines = [indent + label]
    for child in root.children:
        lines.extend(format_parse_tree(child, depth + 1))
    return lines
    