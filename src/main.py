import scanner as sc

FILE_PATH = r"tests/edge_cases.txt"

with open(FILE_PATH, 'r', encoding="utf-8") as file:
    source_code = file.read()
    tokens, errors, tokens_len = sc.scan_sift_file(source_code)

print("-" * 34)
print(f"The total number of tokens are: {tokens_len}")
print("-" * 34)

for token in tokens:
    print(f"<{token[0]}, {token[1]}, {token[2]}>")

print("-" * 100)

if len(errors) > 0:
    print(f"The number of the errors are: {len(errors)}")
    for error in errors:
        print(f"Line {error[1]}: {error[0]}")
else:
    print("No lexical errors found")


