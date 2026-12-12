
"""Symbol table with global, block and column scopes."""


class Entry:
    def __init__(self, name, kind, type_, scope, line):
        self.name = name
        self.kind = kind
        self.type = type_
        self.scope = scope
        self.line = line


class SymbolTable:
    def __init__(self):
        self.scopes = [{}]
        self.columns = {}
        self.entries = []

    def enter_block(self):
        self.scopes.append({})

    def exit_block(self):
        if len(self.scopes) > 1:
            self.scopes.pop()

    def declare(self, name, kind, type_, line):
        current = self.scopes[0] if kind == 'table' else self.scopes[-1]

        if name in current:
            return f'{name} was already made on line {current[name].line}.'

        scope = 'global' if current is self.scopes[0] else 'block'
        entry = Entry(name, kind, type_, scope, line)

        current[name] = entry
        self.entries.append(entry)
        return None

    def lookup(self, name):
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return None

    def add_table(self, table, columns, line):
        self.columns[table] = {}

        for name, type_ in columns.items():
            entry = Entry(name, 'column', type_, table, line)
            self.columns[table][name] = entry
            self.entries.append(entry)

    def column_type(self, table, column):
        entry = self.columns.get(table, {}).get(column)
        return entry.type if entry else None
