import re

import lexical_errors as le

KEYWORDS = {'analysis', 'end', 'load', 'from', 'with', 'let', 'keep', 'where', 'sort', 'by', 'asc', 'desc', 'show', 'plot', 'bar', 'line', 'if', 'then', 'otherwise', 'done', 'number', 'text'}

TOKEN_CLASSES = {

    'IDENTIFIER': r"[A-Za-z][A-Za-z0-9_]*",
    'NUMBER' : r"[0-9]+(\.[0-9]+)?",
    'TEXT' : r'"[^\n"]*"',
    'OPERATOR' : r"==|!=|<=|>=|[=+\-*/<>]",
    'DELIMITER' : r"[(),\.]",
    'COMMENT' : r"[#][^\n]*"
}

PATTERNS = [(cls_name, re.compile(ptrn_str)) for cls_name, ptrn_str in TOKEN_CLASSES.items()]


def scan_one_line(line : str, line_num):

    "This function takes one line from the source code as input, then returns a list of tokens in that line."

    tokens, pos = [], 0
    errors = []

    while pos < len(line):

        if line[pos].isspace():
            pos += 1
            continue

        best_match = None
        for ptrn_name, ptrn_obj in PATTERNS:
            matching = ptrn_obj.match(line, pos)

            if matching and (best_match is None or len(matching.group()) > len(best_match[1].group())):
                best_match = (ptrn_name, matching)
        

        # The errors will be in the form: (message, line_num)
        if best_match is None:
            if line[pos] == '"':
                error = le.unclosed_text(line[pos: ], line_num)
                errors.append(error)
                pos += len(line[pos:])
            else:
                error = le.unknown_symbol(line[pos], line_num)
                errors.append(error)
                pos += 1
            continue

        if best_match[0] == 'COMMENT':
            pos += len(best_match[1].group())
            break

        # Identifiers longer than MAX_IDENTIFIER_LENGTH are a lexical error
        lexeme = best_match[1].group()
        if best_match[0] == 'IDENTIFIER' and len(lexeme) > le.MAX_IDENTIFIER_LENGTH:
            error = le.identifier_too_long(lexeme, line_num)
            errors.append(error)
            pos += len(lexeme)
            continue

        if best_match[0] == 'NUMBER':
            end = best_match[1].end()
            int_part = lexeme.split('.')[0]
            stuck_char = end < len(line) and ((line[end].isascii() and line[end].isalpha()) or line[end] in '_.')

            if stuck_char or len(int_part) > le.MAX_INTEGER_DIGITS:
                while end < len(line) and ((line[end].isascii() and line[end].isalnum()) or line[end] in '_.'):
                    end += 1
                error = le.malformed_number(line[pos:end], line_num)
                errors.append(error)
                pos = end
                continue

        pos += len(lexeme)

        if best_match[0] == 'IDENTIFIER':
            if lexeme.lower() in KEYWORDS:
                token = ('KEYWORD', line_num, lexeme.lower())
            else:
                token = ('IDENTIFIER', line_num, lexeme.lower())
        else:
            token = (best_match[0], line_num, lexeme)

        tokens.append(token)
    return tokens, errors

def scan_sift_file(file_codebase: str):

    all_tokens = []
    all_errors = []

    # A UTF-8 byte-order mark is not part of the program; drop it so it is not an unknown symbol.
    if file_codebase.startswith('\ufeff'):
        file_codebase = file_codebase[1:]

    # Split only on real line breaks (splitlines() also splits on U+2028, form feed, etc.).
    for line_num, line in enumerate(re.split(r'\r\n|\r|\n', file_codebase), start= 1):
        tokens, errors = scan_one_line(line, line_num)
        all_tokens.extend(tokens)
        all_errors.extend(errors)

    return all_tokens, all_errors, len(all_tokens)




