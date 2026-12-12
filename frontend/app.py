"""Sift compiler window, extended through Phase 3 by Osaid Jameel.

Run from the repository root: python -m streamlit run frontend/app.py
"""

import hashlib
import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from pipeline import run_program
from parsers.parser_osaid import trace_rows, tree_text

st.set_page_config(page_title='Sift Compiler', page_icon='🔎', layout='wide', initial_sidebar_state='collapsed')
st.markdown('''<style>
.block-container {max-width:1800px;padding:4.2rem 1.8rem 1rem;}
textarea {font-family:Consolas,monospace !important;font-size:.83rem !important;line-height:1.5 !important;}
textarea:disabled {color:#303f43 !important;-webkit-text-fill-color:#303f43 !important;opacity:1 !important;}
.sift-label {font-size:.74rem;letter-spacing:.15em;color:#56716d;font-weight:700;}
.sift-title {font-size:2rem;font-weight:800;letter-spacing:-.05em;line-height:1.15;margin:.3rem 0;}
.sift-sub {font-size:.87rem;color:#687574;margin-bottom:1.4rem;}
div[data-testid="stMetricValue"] {font-size:1.5rem;}
div[data-testid="stVerticalBlock"] {gap:.6rem;}
div[data-testid="stCode"] pre {font-size:.78rem;}
</style>''', unsafe_allow_html=True)

EXAMPLES = {
    'Phase 3 · Grades (students.csv)': 'tests/semantic/ok_grades.sift',
    'Phase 3 · Weather line chart': 'tests/semantic/ok_weather_line.sift',
    'Phase 3 · Blocks and sorting': 'tests/semantic/ok_blocks.sift',
    'Phase 3 · Type and column errors': 'tests/semantic/err_oops.sift',
    'Phase 3 · Scope and type errors': 'tests/semantic/err_scope_and_types.sift',
    'Phase 2 · Minimal program': 'tests/parser/osaid/ok_minimal.sift',
    'Phase 2 · Grades sample': 'tests/parser/osaid/ok_grades.sift',
    'Phase 2 · Nested and empty blocks': 'tests/parser/osaid/ok_blocks.sift',
    'Phase 2 · Missing where': 'tests/parser/osaid/err_missing_where.sift',
    'Phase 2 · Missing end': 'tests/parser/osaid/err_missing_end.sift',
    'Phase 1 · Lexical errors': 'tests/invalid_symbols_numbers.sift',
}
PARSERS = {'Abdulaziz · team driver': 'abdulaziz', 'Osaid Jameel · individual driver': 'osaid'}


def load_example():
    st.session_state.source = (ROOT / EXAMPLES[st.session_state.example]).read_text(encoding='utf-8-sig')
    st.session_state.pop('result', None)


def signature(source, files, parser):
    digest = hashlib.sha256(source.encode('utf-8') + parser.encode('utf-8'))
    for name, value in sorted(files.items()):
        digest.update(name.encode('utf-8'))
        digest.update(value)
    return digest.hexdigest()


def problem_rows(result):
    rows = []
    for phase, key in [('Scanner', 'lexical_errors'), ('Checker', 'semantic_errors')]:
        rows.extend({'Phase': phase, 'Line': line, 'Message': message} for message, line in result[key])
    if result['syntax_error']:
        rows.append({'Phase': 'Parser', 'Line': None, 'Message': result['syntax_error']})
    if result['runtime_error']:
        rows.append({'Phase': 'Runtime', 'Line': None, 'Message': result['runtime_error']})
    return rows


st.markdown('<div class="sift-label">A SIMPLE LANGUAGE FOR DATA SCIENTISTS</div>', unsafe_allow_html=True)
st.markdown('<div class="sift-title">Sift Compiler</div>', unsafe_allow_html=True)
st.markdown('<div class="sift-sub">Write an analysis. Inspect each stage. Explore the results.</div>', unsafe_allow_html=True)

editor, workspace = st.columns([.88, 1.72], gap='large')
with editor:
    st.selectbox('Test program', list(EXAMPLES), key='example', on_change=load_example)
    if 'source' not in st.session_state:
        load_example()
    st.text_area('Source code', key='source', height=465)
    st.selectbox('Parser', list(PARSERS), key='parser_choice')
    uploads = st.file_uploader('Upload CSV files', type=['csv'], accept_multiple_files=True)
    use_samples = st.checkbox('Use bundled sample CSV files', value=True,
                              help='students.csv, sales.csv and weather.csv; uploaded files with the same name take priority.')
    csv_files = {}
    if use_samples:
        csv_files = {name: (ROOT / 'data' / name).read_bytes() for name in ('students.csv', 'sales.csv', 'weather.csv')}
    csv_files.update({file.name: file.getvalue() for file in uploads})
    st.caption('Available CSV files: ' + (', '.join(sorted(csv_files)) or 'none'))
    run_col, parse_col = st.columns(2)
    run_clicked = run_col.button('Run', type='primary', use_container_width=True)
    parse_clicked = parse_col.button('Parse only', use_container_width=True)

parser_name = PARSERS[st.session_state.parser_choice]
current_signature = signature(st.session_state.source, csv_files, parser_name)
if run_clicked or parse_clicked:
    try:
        st.session_state.result = run_program(st.session_state.source, csv_files,
                                             parser_name=parser_name, stop_after='parse' if parse_clicked else 'run')
        st.session_state.result_signature = current_signature
        st.session_state.mode = 'parse' if parse_clicked else 'run'
        st.session_state.pop('interface_error', None)
    except Exception as exc:
        st.session_state.pop('result', None)
        st.session_state.interface_error = f'Compiler setup error: {exc}'

with workspace:
    if 'interface_error' in st.session_state:
        st.error(st.session_state.interface_error)
    result = st.session_state.get('result')
    if result is None:
        st.info('Choose a test program and press Run. Use Parse only for the Phase 2 trace and tree.')
        st.markdown('**The compiler stages**')
        st.write('Scanner → Parser → Checker → Python → Results')
        st.caption('A problem stops the next stage. Each completed stage stays available for inspection.')
    else:
        if current_signature != st.session_state.get('result_signature'):
            st.warning('The source, CSV files or parser changed. Run again to update these results.')
        problems = problem_rows(result)
        one, two, three = st.columns(3)
        one.metric('Tokens', result['token_count'])
        two.metric('Parse steps', max(0, len(result['trace']) - 1))
        three.metric('Problems', len(problems))
        if result['stopped_at']:
            st.error(f'Stopped at {result["stopped_at"]}. Open Problems for details.')
        elif st.session_state.mode == 'parse':
            st.success('Parsing successful')
        else:
            st.success('Program completed successfully')
        st.caption('Completed: ' + ' → '.join(result['completed']) + '   ·   Parser: ' + result['parser_name'])

        tokens_tab, parse_tab, problems_tab, python_tab = st.tabs(['Tokens', 'Parse', 'Problems', 'Python code'])
        with tokens_tab:
            token_df = pd.DataFrame(result['tokens'], columns=['Type', 'Line', 'Lexeme'])
            st.dataframe(token_df, hide_index=True, use_container_width=True, height=300)
            st.download_button('Download tokens', token_df.to_csv(index=False), 'sift_tokens.csv', 'text/csv')
            with st.expander('Scanner symbol table'):
                st.dataframe(pd.DataFrame(result['scanner_symbols'], columns=['Identifier', 'First line']), hide_index=True)
        with parse_tab:
            if result['trace']:
                st.markdown('**Shift–reduce trace**')
                trace_df = pd.DataFrame(trace_rows(result['trace']))
                st.dataframe(trace_df, hide_index=True, height=250, use_container_width=True,
                             column_config={'Step': st.column_config.NumberColumn(width='small'),
                                            'Stack': st.column_config.TextColumn(width='medium'),
                                            'Input': st.column_config.TextColumn(width='medium'),
                                            'Action': st.column_config.TextColumn(width='large')})
                st.download_button('Download full trace', trace_df.to_csv(index=False), 'sift_trace.csv', 'text/csv')
                if result['tree'] is not None:
                    st.markdown('**Parse tree**')
                    formatted_tree = tree_text(result['tree'])
                    st.text_area('Indented parse tree', formatted_tree, height=210, disabled=True, label_visibility='collapsed')
                    st.download_button('Download tree', formatted_tree, 'sift_tree.txt')
                elif result['syntax_error']:
                    st.error(result['syntax_error'])
            else:
                st.info('Parsing did not run because the scanner found an error.')
        with problems_tab:
            if problems:
                for row in problems:
                    prefix = f'Line {row["Line"]}: ' if row['Line'] is not None else ''
                    st.error(f'{row["Phase"]}: {prefix}{row["Message"]}')
                st.download_button('Download problems', json.dumps(problems, indent=2), 'sift_problems.json', 'application/json')
            else:
                st.success('No problems found in the completed stages.')
            if result['symbols']:
                with st.expander('Types and scopes'):
                    st.dataframe(pd.DataFrame(result['symbols']), hide_index=True, use_container_width=True)
        with python_tab:
            if result['python_code']:
                st.code(result['python_code'], language='python')
                st.download_button('Download Python', result['python_code'], 'sift_generated.py', 'text/x-python')
            else:
                st.info('Python is generated after the scanner, parser and checker succeed.')

        if result['outputs']:
            st.markdown('**Results**')
            texts = [out['value'] for out in result['outputs'] if out['kind'] == 'text']
            if texts:
                st.code('\n'.join(texts), language=None)
            tables = [out for out in result['outputs'] if out['kind'] == 'table']
            charts = [out for out in result['outputs'] if out['kind'] == 'chart']
            table_col, chart_col = st.columns([1, 1.2]) if tables and charts else (st.container(), st.container())
            with table_col:
                for out in tables:
                    st.dataframe(out['value'], hide_index=True, use_container_width=True)
                    st.caption(f'{out["rows"]} rows total · showing up to 10')
            with chart_col:
                for out in charts:
                    st.image(out['value'], caption=out['title'], use_container_width=True)

st.caption('Sift · Phases 1–3 · Interface and pipeline: Osaid Jameel')
