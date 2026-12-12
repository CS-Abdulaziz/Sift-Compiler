"""Resolve the team's shared grammar/table paths from this source directory."""

from functools import lru_cache
from pathlib import Path

from parsers import parser_common


@lru_cache(maxsize=1)
def load_tables():
    root = Path(__file__).resolve().parents[1]
    # Configure the existing loader without editing the shared source file.
    parser_common.SLR_TABLE_PATH = str(root / 'data' / 'slr_table.csv')
    parser_common.GRAMMAR_PATH = str(root / 'data' / 'grammar.txt')
    action, goto = parser_common.load_parser_data()
    return action, goto, parser_common.load_grammar_rules()
