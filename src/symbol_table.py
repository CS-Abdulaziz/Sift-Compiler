"""Symbol table for the Sift scanner (Phase 1).

The symbol table lists every identifier in a program once, with the line
where it FIRST appears. It is built from the scanner's token list, so:

  * only IDENTIFIER tokens are used, so keywords never appear;
  * names are lowercase (Sift is case-insensitive, and the scanner already
    stores identifiers in lowercase);
  * built-in function names (mean, sum, min, max, count) are ordinary
    identifiers, so they do appear;
  * a bad lexeme (for example an overlong identifier) produces no token,
    so it never enters the table.

Each row is a dict with the keys "Identifier" and "First line", which are
also the column names used by the GUI (frontend/app.py).
"""

IDENTIFIER_COLUMN = "Identifier"
LINE_COLUMN = "First line"


def build_symbol_table(tokens):
    """Return one row per identifier, in order of first appearance.

    ``tokens`` is the list returned by scanner.scan_sift_file, where each
    token is (type, line, lexeme).
    """
    first_seen = {}
    for kind, line_number, lexeme in tokens:
        if kind == "IDENTIFIER":
            first_seen.setdefault(lexeme.lower(), int(line_number))
    return [{IDENTIFIER_COLUMN: name, LINE_COLUMN: line} for name, line in first_seen.items()]


def format_symbol_table(rows):
    """Return the rows as a two-column text table for the command line."""
    if not rows:
        return "(no identifiers)"
    width = max(len(IDENTIFIER_COLUMN), *(len(row[IDENTIFIER_COLUMN]) for row in rows))
    lines = [
        f"{IDENTIFIER_COLUMN:<{width}}  {LINE_COLUMN}",
        f"{'-' * width}  {'-' * len(LINE_COLUMN)}",
    ]
    for row in rows:
        lines.append(f"{row[IDENTIFIER_COLUMN]:<{width}}  {row[LINE_COLUMN]}")
    return "\n".join(lines)
