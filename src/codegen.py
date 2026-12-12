import keyword
import re

INDENT = '    '
RESERVED_NAMES = {'pd', 'show', 'plot', 'str', 'len'}


def py(name: str) -> str:
    if keyword.iskeyword(name) or keyword.issoftkeyword(name) or name in RESERVED_NAMES:
        return name + '_'
    return name


AGGREGATES = {'mean', 'sum', 'min', 'max'}


class CodeGenerator:
    def __init__(self):
        self.tables = {}
        self.variables = {}
        self.lines = []

    def generate(self, tree) -> str:
        stmts_node = tree.children[2]
        self.emit_block(stmts_node, depth=0)
        return '\n'.join(self.lines)

    def statements_of(self, stmts_node) -> list:
        statements = []
        node = stmts_node
        while node.rule == 2:
            statements.append(node.children[1])
            node = node.children[0]
        statements.reverse()
        return statements

    def emit_block(self, stmts_node, depth):
        statements = self.statements_of(stmts_node)
        if not statements:
            self.emit('pass', depth)
            return
        for stmt in statements:
            self.emit_statement(stmt, depth)

    def emit(self, text, depth):
        self.lines.append(INDENT * depth + text)

    def emit_statement(self, stmt, depth):
        c = stmt.children
        rule = stmt.rule

        if rule == 4:
            table, file_name = py(c[1].lexeme), c[3].lexeme
            columns = self.columns_of(c[6])
            self.tables[table] = columns
            self.variables[table] = 'table'
            names = ', '.join(f'"{name}"' for name in columns)
            self.emit(f'{table} = pd.read_csv({file_name}, usecols=[{names}])', depth)

        elif rule == 5:
            name = py(c[1].lexeme)
            code, type_ = self.expression(c[3])
            self.variables[name] = type_
            self.emit(f'{name} = {code}', depth)

        elif rule == 6:
            name = py(c[0].lexeme)
            code, _ = self.expression(c[2])
            self.emit(f'{name} = {code}', depth)

        elif rule == 7:
            table = py(c[1].lexeme)
            condition = self.condition(c[3], table)
            self.emit(f'{table} = {table}[{condition}]', depth)

        elif rule == 8:
            table, column = py(c[1].lexeme), c[3].lexeme
            ascending = 'True' if c[4].children[0].symbol == 'ASC' else 'False'
            self.emit(f'{table} = {table}.sort_values("{column}", ascending={ascending})', depth)

        elif rule == 9:
            code, _ = self.expression(c[1])
            self.emit(f'show({code})', depth)

        elif rule == 10:
            kind = c[1].children[0].lexeme
            table, y, x = py(c[2].lexeme), c[3].lexeme, c[5].lexeme
            self.emit(f'plot("{kind}", {table}, "{y}", "{x}")', depth)

        elif rule == 11:
            self.emit(f'if {self.condition(c[1])}:', depth)
            self.emit_block(c[3], depth + 1)

        elif rule == 12:
            self.emit(f'if {self.condition(c[1])}:', depth)
            self.emit_block(c[3], depth + 1)
            self.emit('else:', depth)
            self.emit_block(c[5], depth + 1)

        else:
            raise ValueError(f"codegen: unexpected statement rule {rule} (line {stmt.line})")

    def columns_of(self, cols_node) -> dict:
        columns = []
        node = cols_node
        while node.rule == 13:
            columns.append(node.children[2])
            node = node.children[0]
        columns.append(node.children[0])
        columns.reverse()

        result = {}
        for col in columns:
            name = col.children[0].lexeme
            type_token = col.children[1].children[0].symbol
            result[name] = 'number' if type_token == 'NUMBER_T' else 'text'
        return result

    def condition(self, cond_node, table=None) -> str:
        left, _ = self.expression(cond_node.children[0], table)
        right, _ = self.expression(cond_node.children[2], table)
        return f'{left} {cond_node.children[1].lexeme} {right}'

    def expression(self, node, table=None):
        c = node.children
        rule = node.rule

        if rule == 23:
            left, left_type = self.expression(c[0], table)
            right, right_type = self.expression(c[2], table)
            if 'text' in (left_type, right_type):
                return f'str({left}) + str({right})', 'text'
            return f'{left} + {right}', 'number'

        if rule in (24, 26, 27):
            left, _ = self.expression(c[0], table)
            right, _ = self.expression(c[2], table)
            return f'{left} {c[1].lexeme} {right}', 'number'

        if rule in (25, 28):
            return self.expression(c[0], table)

        if rule == 29:
            return c[0].lexeme, 'number'

        if rule == 30:
            return c[0].lexeme, 'text'

        if rule == 31:
            return self.name(c[0].lexeme, table)

        if rule == 32:
            function, tab, column = c[0].lexeme, py(c[2].lexeme), c[4].lexeme
            if function in AGGREGATES:
                return f'{tab}["{column}"].{function}()', 'number'
            if function == 'count':
                return f'{tab}["{column}"].count()', 'number'
            raise ValueError(f"codegen: unknown function {function} (line {node.line})")

        if rule == 33:
            function, argument = c[0].lexeme, py(c[2].lexeme)
            if function == 'count':
                return f'len({argument})', 'number'
            raise ValueError(f"codegen: unknown function {function} (line {node.line})")

        if rule == 34:
            inner, type_ = self.expression(c[1], table)
            return f'({inner})', type_

        raise ValueError(f"codegen: unexpected expression rule {rule} (line {node.line})")

    def name(self, identifier, table):
        if table is not None and identifier in self.tables.get(table, {}):
            return f'{table}["{identifier}"]', self.tables[table][identifier]
        return py(identifier), self.variables.get(py(identifier), 'number')


def generate_python(tree, symtab=None) -> str:
    return CodeGenerator().generate(tree)


_LOAD_LINE = re.compile(r'pd\.read_csv\("([^"]*)", usecols=\[([^\]]*)\]\)')


def explain_runtime_error(error, python_code: str) -> str:
    loads = [(file_name, re.findall(r'"([^"]*)"', columns)) for file_name, columns in _LOAD_LINE.findall(python_code)]

    if isinstance(error, FileNotFoundError):
        missing = getattr(error, 'filename', None) or str(error)
        return f'{missing} was not found. Upload it with the CSV uploader.'

    message = str(error)
    if isinstance(error, ValueError) and 'Usecols do not match columns' in message:
        missing_columns = re.findall(r"'([^']*)'", message)
        for file_name, columns in loads:
            if missing_columns and missing_columns[0] in columns:
                return f'{file_name} has no column called {missing_columns[0]}'
        return f'A CSV file is missing the column(s): {", ".join(missing_columns)}'

    if isinstance(error, ZeroDivisionError):
        return 'Division by zero while running the program.'

    return f'Error while running the program: {message}'