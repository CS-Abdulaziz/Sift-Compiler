"""Lexical error messages for the Sift scanner (Phase 1).

The scanner (src/scanner.py) decides *when* an error happens; this module
decides *what the error says*. Every function here is pure: it only builds
and returns an error tuple, it never prints, raises or changes state.

Every function returns an error in the scanner's public format:

    (message, line)

so callers (src/main.py, frontend/app.py) can keep unpacking errors as
``for message, line in errors``.

The four lexical errors of Sift:

    unknown_symbol       a character that starts no token, e.g. $ @ ; !
    unclosed_text        a text literal with no closing " on its line
    malformed_number     e.g. 12abc, 3.4.5, 3., or more than 10 integer digits
    identifier_too_long  an identifier longer than 16 characters
"""

MAX_IDENTIFIER_LENGTH = 16
MAX_INTEGER_DIGITS = 10

ERROR_KINDS = {
    "unknown_symbol": "a character that cannot start any Sift token",
    "unclosed_text": "a text literal without a closing double quote on the same line",
    "malformed_number": "a number with letters, extra decimal points, a trailing point, or too many digits",
    "identifier_too_long": f"an identifier longer than {MAX_IDENTIFIER_LENGTH} characters",
}

# The first words of each message, used to recover the kind from a message.
_MESSAGE_PREFIXES = {
    "Unknown symbol": "unknown_symbol",
    "Unclosed text": "unclosed_text",
    "Malformed number": "malformed_number",
    "Identifier too long": "identifier_too_long",
}


def unknown_symbol(ch, line):
    """A character that cannot start any token, e.g. "Unknown symbol '$'".

    Invisible characters (such as a byte-order mark) are shown by their
    Unicode code point instead, e.g. "Unknown symbol U+FEFF".
    """
    if ch.isprintable():
        shown = f"'{ch}'"
    else:
        shown = f"U+{ord(ch):04X}"
    return (f"Unknown symbol {shown}", line)


def unclosed_text(fragment, line):
    """Text that starts with " but never closes on its line.

    ``fragment`` is the rest of the line from the opening quote; trailing
    spaces are removed so the message shows only what was typed.
    """
    fragment = fragment.rstrip()
    return (f"Unclosed text '{fragment}': add a closing \" on the same line", line)


def malformed_number(lexeme, line):
    """A number-like lexeme that breaks the Number rule D+ (ε | . D+).

    The reason is chosen in a fixed order, so each lexeme gets exactly one:
      1. it contains a letter or _          (12abc, 12_a, 1.5x)
      2. it has more than one decimal point (3.4.5)
      3. it ends with a decimal point       (3.)
      4. its integer part is too long       (12345678901)
    """
    integer_part = lexeme.split(".")[0]
    if any(c.isalpha() or c == "_" for c in lexeme):
        reason = "a number cannot contain letters or _"
    elif lexeme.count(".") > 1:
        reason = "a number can have only one decimal point"
    elif lexeme.endswith("."):
        reason = "a decimal point must be followed by digits"
    elif len(integer_part) > MAX_INTEGER_DIGITS:
        reason = f"a number can have at most {MAX_INTEGER_DIGITS} digits before the decimal point"
    else:
        # Not reachable from the scanner; kept so the function always returns a message.
        reason = "this is not a valid number"
    return (f"Malformed number '{lexeme}': {reason}", line)


def identifier_too_long(lexeme, line):
    """An identifier longer than MAX_IDENTIFIER_LENGTH characters."""
    return (
        f"Identifier too long '{lexeme}': {len(lexeme)} characters, "
        f"the limit is {MAX_IDENTIFIER_LENGTH}",
        line,
    )


def error_kind(message):
    """Return the ERROR_KINDS key for a message made by this module, or None."""
    for prefix, kind in _MESSAGE_PREFIXES.items():
        if message.startswith(prefix):
            return kind
    return None
