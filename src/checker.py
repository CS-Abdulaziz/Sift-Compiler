"""
Phase 3 — walks the parse tree, checks names and scopes, and calls the type rules.
Owner: Salem. Called by pipeline.py.
"""
from scopes import SymbolTable
import type_rules


def check_program(tree):
    """Return (symtab, errors); errors is a list of (message, line)."""
    symtab = SymbolTable()
    errors = []
    # TODO (Salem): walk the tree by rule number, fill symtab, collect errors
    return symtab, errors
