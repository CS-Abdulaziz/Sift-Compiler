import scanner
from parsers import parser_abdulaziz
from parse_tree import format_parse_tree

TEST_PROGRAM_PATH = "tests/parse_minimal.txt"

with open(TEST_PROGRAM_PATH, encoding="utf-8") as file:
    source_code = file.read()

tokens = scanner.scan_sift_file(source_code)[0]
trace, tree, error = parser_abdulaziz.parse_driver(tokens)

print('\n'.join(parser_abdulaziz.format_trace(trace)))
print()
if error is None:
    print("Parsing successful")
    print('\n'.join(format_parse_tree(tree)))
else:
    print(error)