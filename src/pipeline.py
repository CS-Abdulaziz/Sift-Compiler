"""Member 4: coordinate the compiler stages and capture runtime output.

CSV contents are supplied by the window. Generated reads use those contents,
so one run does not change the working directory or pandas' global functions.
"""

from io import BytesIO, StringIO
from pathlib import PurePosixPath
from types import SimpleNamespace

import pandas as pd

from checker import check_program
from codegen import explain_runtime_error, generate_python
from parser_support import load_tables
from scanner import scan_sift_file
from symbol_table import build_symbol_table


class CsvInputError(ValueError):
    """A message that can be displayed directly to the analyst."""


def _runtime(csv_files, outputs):
    def read_csv(filename, usecols=None):
        name = str(filename)
        basename = PurePosixPath(name.replace('\\', '/')).name
        key = name if name in csv_files else basename
        if key not in csv_files:
            raise FileNotFoundError(2, 'CSV file not uploaded', name)
        content = csv_files[key]
        if isinstance(content, pd.DataFrame):
            frame = content.copy()
        else:
            if hasattr(content, 'getvalue'):
                content = content.getvalue()
            if isinstance(content, str):
                stream = StringIO(content)
            elif isinstance(content, (bytes, bytearray)):
                stream = BytesIO(content)
            else:
                raise CsvInputError(f'{name} must contain CSV text or bytes.')
            try:
                frame = pd.read_csv(stream)
            except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeError) as exc:
                raise CsvInputError(f'{name} could not be read as a UTF-8 CSV file: {exc}') from exc
        if usecols is not None:
            missing = [column for column in usecols if column not in frame.columns]
            if missing:
                raise CsvInputError(f'{name} has no column called {missing[0]}.')
            frame = frame.loc[:, list(usecols)].copy()
        return frame

    def show(value):
        if isinstance(value, pd.DataFrame):
            outputs.append({'kind': 'table', 'value': value.head(10).copy(), 'rows': len(value)})
        else:
            outputs.append({'kind': 'text', 'value': str(value)})

    def plot(kind, table, y, x):
        from matplotlib.backends.backend_agg import FigureCanvasAgg
        from matplotlib.figure import Figure

        figure = Figure(figsize=(7.2, 3.7), layout='constrained')
        FigureCanvasAgg(figure)
        axes = figure.subplots()
        if kind == 'bar':
            axes.bar(table[x].astype(str), table[y], color='#268a83')
        elif kind == 'line':
            axes.plot(table[x].astype(str), table[y], marker='o', color='#268a83')
        else:
            raise ValueError(f'Unknown plot kind: {kind}')
        axes.set(xlabel=x, ylabel=y, title=f'{y} by {x}')
        axes.spines[['top', 'right']].set_visible(False)
        axes.grid(axis='y', alpha=0.18)
        buffer = BytesIO()
        figure.savefig(buffer, format='png', dpi=150)
        outputs.append({'kind': 'chart', 'value': buffer.getvalue(), 'title': f'{kind}: {y} by {x}'})
        figure.clear()

    return {'pd': SimpleNamespace(read_csv=read_csv), 'show': show, 'plot': plot,
            '__builtins__': {'str': str, 'len': len}}


def run_program(source: str, csv_files: dict, *, parser_name='abdulaziz', stop_after='run') -> dict:
    """Run Sift using uploaded CSV contents; stop_after can also be scan or parse.

The approved team parser is the default. The window can select Osaid's driver
for his individual trace and screenshot evidence.
"""
    if stop_after not in {'scan', 'parse', 'run'}:
        raise ValueError('stop_after must be scan, parse or run')
    if parser_name not in {'abdulaziz', 'osaid'}:
        raise ValueError('parser_name must be abdulaziz or osaid')
    result = {
        'tokens': [], 'lexical_errors': [], 'token_count': 0, 'scanner_symbols': [],
        'trace': [], 'tree': None, 'syntax_error': None,
        'semantic_errors': [], 'symbols': [], 'python_code': '',
        'outputs': [], 'runtime_error': None, 'stopped_at': None,
        'completed': [], 'parser_name': parser_name,
    }
    tokens, errors, count = scan_sift_file(source)
    result.update(tokens=tokens, lexical_errors=errors, token_count=count,
                  scanner_symbols=build_symbol_table(tokens))
    if errors:
        result['stopped_at'] = 'scanner'
        return result
    result['completed'].append('scanner')
    if stop_after == 'scan':
        return result

    load_tables()
    if parser_name == 'osaid':
        from parsers.parser_osaid import parse_driver
    else:
        from parsers.parser_abdulaziz import parse_driver
    trace, tree, error = parse_driver(tokens)
    result.update(trace=trace, tree=tree, syntax_error=error)
    if error:
        result['stopped_at'] = 'parser'
        return result
    result['completed'].append('parser')
    if stop_after == 'parse':
        return result

    symtab, errors = check_program(tree)
    result['symbols'] = [vars(entry).copy() for entry in symtab.entries]
    result['semantic_errors'] = errors
    if errors:
        result['stopped_at'] = 'checker'
        return result
    result['completed'].append('checker')

    try:
        result['python_code'] = generate_python(tree, symtab)
        result['completed'].append('codegen')
    except Exception as exc:
        result['stopped_at'] = 'codegen'
        result['runtime_error'] = f'Code generation failed: {exc}'
        return result
    try:
        namespace = _runtime(csv_files, result['outputs'])
        exec(compile(result['python_code'], '<sift-generated>', 'exec'), namespace)
        result['completed'].append('run')
    except Exception as exc:
        result['stopped_at'] = 'run'
        result['runtime_error'] = str(exc) if isinstance(exc, CsvInputError) else explain_runtime_error(exc, result['python_code'])
    return result
