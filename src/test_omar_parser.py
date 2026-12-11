"""Run my parser driver on .sift test files and check their "# expect:" line.

With no arguments it runs tests/parser/omar; files or folders can be given.
"""
import sys
from pathlib import Path

from parsers import parser_omar

DEFAULT_TEST_DIR = Path('tests/parser/omar')
TEST_FILE_PATTERN = '*.sift'
EXPECT_PREFIX = '# expect:'
EXPECT_ACCEPT = 'accept'
EXPECT_ERROR = 'error'
SEPARATOR = '=' * 100


def collect_test_files(arguments):
    """Turn the command-line arguments into a list of .sift files."""
    targets = [Path(argument) for argument in arguments]
    if not targets:
        targets = [DEFAULT_TEST_DIR]

    test_files = []
    for target in targets:
        if target.is_dir():
            test_files.extend(sorted(target.glob(TEST_FILE_PATTERN)))
        else:
            test_files.append(target)
    return test_files


def read_expected_result(source):
    """Return ('accept', None), ('error', message) or None if missing."""
    if not source.strip():
        return None
    first_line = source.splitlines()[0].strip()
    if not first_line.startswith(EXPECT_PREFIX):
        return None

    expected_text = first_line[len(EXPECT_PREFIX):].strip()
    if expected_text == EXPECT_ACCEPT:
        return (EXPECT_ACCEPT, None)
    if expected_text.startswith(EXPECT_ERROR + ' '):
        return (EXPECT_ERROR, expected_text[len(EXPECT_ERROR) + 1:])
    return None


def result_matches(expected_result, parse_result):
    """Return True when the parse result is what the file expects."""
    expected_kind, expected_message = expected_result
    if expected_kind == EXPECT_ACCEPT:
        return parse_result.accepted
    if parse_result.accepted:
        return False
    return parse_result.error_message == expected_message


def print_parse_result(parse_result):
    """Print the trace, then the tree or the error."""
    if parse_result.trace_rows:
        print(parser_omar.format_trace(parse_result.trace_rows))
        print()

    if parse_result.accepted:
        print('Parsing successful')
        print()
        print(parser_omar.format_tree(parse_result.tree))
        return

    print(parse_result.error_message)
    for message, line in parse_result.lexical_errors:
        print(f'  Line {line}: {message}')


def describe_failure(expected_result):
    """Return the FAIL line for a file that did not give its result."""
    expected_kind, expected_message = expected_result
    if expected_message is None:
        return f'FAIL: expected {expected_kind}'
    return f'FAIL: expected {expected_kind} {expected_message}'


def run_one_file(test_file, tables):
    """Parse one file, print it all, and return True if it passed."""
    source = test_file.read_text(encoding='utf-8')
    expected_result = read_expected_result(source)

    print(SEPARATOR)
    print(f'File: {test_file.as_posix()}')
    print(SEPARATOR)
    parse_result = parser_omar.parse_source(source, tables)
    print_parse_result(parse_result)
    print()

    if expected_result is None:
        print(f'FAIL: the first line must start with "{EXPECT_PREFIX}"')
        return False
    passed = result_matches(expected_result, parse_result)
    if passed:
        print('PASS')
    else:
        print(describe_failure(expected_result))
    return passed


def main():
    """Run every requested test file and print a short summary."""
    # The trace and tree use → and ε, which some Windows consoles cannot print.
    sys.stdout.reconfigure(encoding='utf-8')

    test_files = collect_test_files(sys.argv[1:])
    tables = parser_omar.load_parser_tables()
    results = []
    for test_file in test_files:
        results.append((test_file, run_one_file(test_file, tables)))

    print(SEPARATOR)
    passed_count = 0
    for _, passed in results:
        if passed:
            passed_count += 1
    print(f'Summary: {passed_count}/{len(results)} passed')
    for test_file, passed in results:
        status = 'PASS' if passed else 'FAIL'
        print(f'  {status}  {test_file.as_posix()}')
    return 0 if passed_count == len(results) else 1


if __name__ == '__main__':
    sys.exit(main())
