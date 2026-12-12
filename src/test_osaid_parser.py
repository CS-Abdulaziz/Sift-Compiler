"""Run Osaid Jameel's five individual parser cases and save full evidence.

Usage: python src/test_osaid_parser.py [file_or_directory ...] [--output DIR]
"""

import argparse
import json
import sys
from pathlib import Path

from parsers.parser_osaid import format_trace, parse_driver, trace_rows, tree_text
from scanner import scan_sift_file

ROOT = Path(__file__).resolve().parents[1]


def run_case(path):
    source = path.read_text(encoding='utf-8-sig')
    expected = source.splitlines()[0].removeprefix('# expect:').strip()
    tokens, lexical_errors, _ = scan_sift_file(source)
    if lexical_errors:
        return {'file': path.name, 'passed': False, 'error': str(lexical_errors)}, ''
    trace, tree, error = parse_driver(tokens)
    kind, _, fragment = expected.partition(' | ')
    passed = (error is None) if kind == 'accept' else (error is not None and fragment in error)
    summary = {'file': path.name, 'expected': expected, 'passed': passed,
               'accepted': error is None, 'steps': len(trace) - 1, 'error': error}
    text = f'File: {path.name}\nParser: Osaid Jameel\n\n{source}\n\n{format_trace(trace)}\n\n'
    text += ('Parsing successful\n\n' + tree_text(tree)) if tree is not None else error
    text += '\n\n' + ('PASS' if passed else 'FAIL') + '\n'
    return summary, text


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('paths', nargs='*', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    files = []
    for target in args.paths or [ROOT / 'tests' / 'parser' / 'osaid']:
        files.extend(sorted(target.glob('*.sift')) if target.is_dir() else [target])
    if not files:
        parser.error('No .sift test files found.')
    if args.output:
        args.output.mkdir(parents=True, exist_ok=True)
    results = []
    for path in files:
        summary, text = run_case(path)
        results.append(summary)
        print(text)
        if args.output:
            (args.output / f'{path.stem}.txt').write_text(text, encoding='utf-8')
    passed = sum(row['passed'] for row in results)
    print(f'Summary: {passed}/{len(results)} passed')
    if args.output:
        (args.output / 'summary.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
    return 0 if passed == len(results) else 1


if __name__ == '__main__':
    raise SystemExit(main())
