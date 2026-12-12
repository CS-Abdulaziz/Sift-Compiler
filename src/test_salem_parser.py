

import sys
from pathlib import Path
from scanner import scan_sift_file
from parsers.parser_salem import parse_tokens


def main():
    if len(sys.argv) > 1:
        source = Path(sys.argv[1]).read_text(encoding="utf-8")
    else:
        source = "analysis A end"  # Required minimal program.

    tokens, lexical_errors, _ = scan_sift_file(source)
    if lexical_errors:
        print("Lexical errors; parsing not started:")
        for message, line in lexical_errors:
            print(f"Line {line}: {message}")
        return

    result = parse_tokens(tokens)
    print(f"{'Step':<6} {'Stack':<43} {'Input':<32} Action")
    print("-" * 105)
    for row in result["trace"]:
        print(f"{row['step']:<6} {row['stack']:<43} "
              f"{row['input']:<32} {row['action']}")

    if result["success"]:
        print("\nParsing successful")
        print("\nParse tree:")
        print(result["tree_text"])
    else:
        print("\n" + result["error"])


if __name__ == "__main__":
    main()
