# Member 4: Osaid Jameel

This change extends the scanner-only Streamlit interface through Phase 3 and adds
Osaid's individual SLR driver. The team scanner, shared grammar/table, checker,
type rules, code generator and Node implementation are reused without source edits.

## Run

Use Python 3.12 or later. From the repository root:

```powershell
python -m pip install -r frontend/requirements.txt
python -m streamlit run frontend/app.py
```

The default parser is Abdulaziz's approved team driver. Select
`Osaid Jameel · individual driver` for Osaid's Phase 2 evidence, then press
`Parse only`. Full `Run` stops at the first stage containing errors.

The optional bundled CSV checkbox supplies students.csv, sales.csv and weather.csv.
Uploaded files with matching names take priority. Uncheck the option to test a
run using only uploaded files.

## Tests

```powershell
python src/test_osaid_parser.py --output parser_results
python -m unittest discover -s tests -v
```

Individual parser expectations: 5/5 passed.
Unit discovery: 67 tests, 66 passed, 1 legacy skip. The 12 added integration
checks include both chart kinds, exact Grades results, sorted rows, stage stopping,
missing CSV/column messages and division by zero.

Six browser workflows were also verified: the official program, individual
parser selection, missing CSV handling, actual CSV upload, lexical errors and
four semantic diagnostics. Full evidence is provided in the separate handoff bundle.

## Files

- `frontend/app.py`: editor, examples, CSV uploader, parser selection, four tabs and results.
- `frontend/requirements.txt`: Streamlit, pandas and matplotlib.
- `src/pipeline.py`: staged compilation and captured runtime output.
- `src/parser_support.py`: configure absolute paths for the shared table loader.
- `src/parsers/parser_osaid.py`: individual stack-based shift-reduce driver.
- `src/test_osaid_parser.py`: expectation-checking CLI runner and full text exports.
- `tests/parser/osaid/`: three accepted programs and two syntax-error programs.
- `tests/test_pipeline.py`: integration checks for Member 4's work.

`run_program(source, csv_files)` preserves the result keys in the team plan.
Optional keyword arguments select a parser or stop after scanning/parsing.
The runtime captures text, the first ten table rows, and PNG chart bytes.

## Source and assistance

Baseline: CS-Abdulaziz/Sift-Compiler commit
`c50d315e892b49f7f150be3e7c57788088865e64`.

OpenAI Codex assisted in preparing the Member 4 interface, pipeline, individual
parser, tests, documentation and evidence. The prepared implementation and its
reasoning should be reviewed by Osaid before submission.
