# Sift Compiler

A compiler front end for Sift, a small language for CSV data analysis. The window
runs the scanner, SLR parser, type/scope checker, Python generator and analysis.

## Start the window

Install Python 3.12 or later. Run these commands from the repository root:

```powershell
python -m pip install -r frontend/requirements.txt
python -m streamlit run frontend/app.py
```

On Windows, if Python is installed through the `py` launcher, use `py` instead
of `python`. If the command says "Python was not found" or opens Microsoft Store,
install Python and reopen the terminal before continuing. The project does not
depend on another member's local Python environment or machine paths.

Choose **Phase 3 · Grades (students.csv)** and press **Run**. The bundled CSV
option is enabled by default; uploads with matching names take priority. Expected
results are `Passed: 5 of 8`, average `78.4`, `Room to improve.`, five students
sorted by score and a bar chart.

The four tabs show tokens, the parse trace/tree, problems and generated Python.
Run stops at the first stage containing errors. **Parse only** stops after the
parser and does not need CSV data.

## Individual parser

The parser selector chooses between the existing Abdulaziz implementation and
Osaid Jameel's individual implementation. A parser driver is the stack-based
loop that reads ACTION/GOTO and performs shift, reduce, accept or error steps.

Select **Osaid Jameel · individual driver** and press **Parse only** to inspect
his trace and tree. Run his five expectation checks with:

```powershell
python src/test_osaid_parser.py --output parser_results
```

## Tests

```powershell
python -m unittest discover -s tests -v
```

Member 4 validation: five individual parser expectations passed. The unit suite
ran 67 tests, with 66 passing and one legacy skip. This includes 12 pipeline
integration checks. Six browser workflows were checked, including actual CSV
upload, stage stopping and displaying diagnostics.

The required Phase 3 cases are in `tests/semantic/`; the three CSV datasets are
in `data/`. Member 4's Phase 2 cases are in `tests/parser/osaid/`.

## Member 4 handoff

See [the interface and pipeline handoff](docs/member4_handoff.md) for the file
list, module contracts and test instructions. The team scanner, checker, type
rules, code generator, shared grammar/table and existing parsers are reused.

OpenAI Codex assisted in preparing the Member 4 interface, pipeline, individual
parser, tests and documentation. The handoff records that assistance explicitly.
