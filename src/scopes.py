"""
Phase 3 — scoped symbol table (global, block and column scopes).
Owner: Salem. Signatures follow section 11.3 of the plan; do not rename them.
"""


class Entry:
    def __init__(self, name, kind, type_, scope, line):
        self.name = name        # identifier
        self.kind = kind        # 'table' | 'column' | 'variable'
        self.type = type_       # 'number' | 'text' | 'table'
        self.scope = scope      # 'global' | 'block' | table name (column scope)
        self.line = line        # line where it was made


class SymbolTable:
    def __init__(self):
        pass  # TODO (Salem)

    def enter_block(self) -> None:
        pass  # TODO (Salem)

    def exit_block(self) -> None:
        pass  # TODO (Salem)

    def declare(self, name, kind, type_, line):
        """Return an error message (str) or None."""
        return None  # TODO (Salem)

    def lookup(self, name):
        """Return the Entry (block first, then global) or None."""
        return None  # TODO (Salem)

    def add_table(self, table, columns: dict, line) -> None:
        """columns: {column_name: 'number' | 'text'} from the with (...) list."""
        pass  # TODO (Salem)

    def column_type(self, table, column):
        """Return 'number' | 'text', or None if the table has no such column."""
        return None  # TODO (Salem)
