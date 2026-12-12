
"""Check names and scopes, and use the team's type rules."""

from scopes import SymbolTable
import type_rules


def check_program(tree):
    symtab = SymbolTable()
    errors = []

    def add_error(message, line):
        errors.append((message, line))

    def require_table(token):
        name = token.lexeme
        entry = symtab.lookup(name)

        if entry is None:
            add_error(f'{name} was not loaded. Load it first.', token.line)
            return False

        if entry.kind != 'table':
            add_error(f'{name} is not a table.', token.line)
            return False

        return True

    def check_column(table, token):
        if symtab.column_type(table, token.lexeme) is None:
            add_error(
                f'{table} has no column called {token.lexeme}.',
                token.line
            )
            return False
        return True

    def check_expression(node, table=None):
        # Variable or column
        if node.rule == 31:
            token = node.children[0]
            name = token.lexeme

            if table and symtab.column_type(table, name) is not None:
                return

            if symtab.lookup(name) is None:
                if table:
                    add_error(
                        f'{name} is not a column of {table}.',
                        token.line
                    )
                else:
                    add_error(
                        f'{name} was never made. Make it first with let.',
                        token.line
                    )
            return

        # mean(sales.amount)
        if node.rule == 32:
            table_token = node.children[2]
            col_token = node.children[4]

            if require_table(table_token):
                check_column(table_token.lexeme, col_token)
            return

        # count(sales)
        if node.rule == 33:
            argument = node.children[2]

            if symtab.lookup(argument.lexeme) is None:
                add_error(
                    f'{argument.lexeme} was not loaded. Load it first.',
                    argument.line
                )
            return

        for child in node.children:
            check_expression(child, table)

    def check_value(expr, table=None):
        check_expression(expr, table)

        value_type, type_errors = type_rules.type_of(
            expr, table, symtab
        )
        errors.extend(type_errors)
        return value_type

    def check_condition(cond, table=None):
        check_expression(cond.children[0], table)
        check_expression(cond.children[2], table)

        errors.extend(
            type_rules.check_condition(cond, table, symtab)
        )

    def collect_columns(node, columns):
        if node.rule == 13:
            collect_columns(node.children[0], columns)
            collect_columns(node.children[2], columns)

        elif node.rule == 14:
            collect_columns(node.children[0], columns)

        elif node.rule == 15:
            name_token, type_node = node.children
            name = name_token.lexeme

            if name in columns:
                add_error(
                    f'{name} was already made on line {columns[name][1]}.',
                    name_token.line
                )
            else:
                columns[name] = (
                    type_node.children[0].lexeme,
                    name_token.line
                )

    def visit_stmts(node):
        if node.rule == 2:
            visit_stmts(node.children[0])
            visit_stmt(node.children[1])

    def visit_stmt(node):
        c = node.children
        rule = node.rule

        # LOAD
        if rule == 4:
            name_token = c[1]
            columns = {}
            collect_columns(c[6], columns)

            message = symtab.declare(
                name_token.lexeme, 'table', 'table', name_token.line
            )

            if message:
                add_error(message, name_token.line)
            else:
                symtab.add_table(
                    name_token.lexeme,
                    {name: value[0] for name, value in columns.items()},
                    name_token.line
                )

        # LET
        elif rule == 5:
            name_token = c[1]
            value_type = check_value(c[3])

            message = symtab.declare(
                name_token.lexeme,
                'variable',
                value_type,
                name_token.line
            )

            if message:
                add_error(message, name_token.line)

        # Assignment
        elif rule == 6:
            name_token = c[0]
            entry = symtab.lookup(name_token.lexeme)

            if entry is None:
                add_error(
                    f'{name_token.lexeme} was never made. Make it first with let.',
                    name_token.line
                )

            value_type = check_value(c[2])

            if entry is not None:
                errors.extend(
                    type_rules.check_assign(
                        name_token.lexeme,
                        value_type,
                        symtab,
                        name_token.line
                    )
                )

        # KEEP
        elif rule == 7:
            if require_table(c[1]):
                check_condition(c[3], c[1].lexeme)

        # SORT
        elif rule == 8:
            if require_table(c[1]):
                check_column(c[1].lexeme, c[3])

        # SHOW
        elif rule == 9:
            check_value(c[1])

        # PLOT
        elif rule == 10:
            if require_table(c[2]):
                table = c[2].lexeme
                y_ok = check_column(table, c[3])
                x_ok = check_column(table, c[5])

                if y_ok and x_ok:
                    errors.extend(
                        type_rules.check_plot(
                            table,
                            c[3].lexeme,
                            c[5].lexeme,
                            symtab,
                            c[3].line
                        )
                    )

        # IF and IF OTHERWISE
        elif rule in (11, 12):
            check_condition(c[1])

            symtab.enter_block()
            visit_stmts(c[3])
            symtab.exit_block()

            if rule == 12:
                symtab.enter_block()
                visit_stmts(c[5])
                symtab.exit_block()

    visit_stmts(tree.children[2])
    return symtab, errors
