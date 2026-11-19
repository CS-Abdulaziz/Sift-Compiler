import sys
from pathlib import Path

import scanner as sc
from symbol_table import build_symbol_table, format_symbol_table

# Print Arabic and other non-ASCII lexemes safely, even when output is redirected to a file.
sys.stdout.reconfigure(encoding="utf-8")

# Usage: python src/main.py [file]   (a relative path is resolved from the repo root)
REPO_ROOT = Path(__file__).resolve().parent.parent
FILE_PATH = REPO_ROOT / (sys.argv[1] if len(sys.argv) > 1 else "tests/edge_cases.txt")

with open(FILE_PATH, 'r', encoding="utf-8") as file:
    source_code = file.read()
    tokens, errors, tokens_len = sc.scan_sift_file(source_code)

shown_path = FILE_PATH.relative_to(REPO_ROOT) if FILE_PATH.is_relative_to(REPO_ROOT) else FILE_PATH
print(f"File: {shown_path.as_posix()}")
print("-" * 34)
print(f"The total number of tokens are: {tokens_len}")
print("-" * 34)

for token in tokens:
    print(f"<{token[0]}, {token[1]}, {token[2]}>")

print("-" * 100)

print("Symbol table")
print(format_symbol_table(build_symbol_table(tokens)))

print("-" * 100)

if len(errors) > 0:
    print(f"The number of the errors are: {len(errors)}")
    for error in errors:
        print(f"Line {error[1]}: {error[0]}")
else:
    print("No lexical errors found")
