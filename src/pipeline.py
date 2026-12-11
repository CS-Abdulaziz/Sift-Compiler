"""
Phase 3 — runs scanner -> parser -> checker -> codegen -> exec, stopping at the first phase with errors.
Owner: Member 4. Called by the window.
"""


def run_program(source: str, csv_files: dict) -> dict:
    """csv_files: {file_name: file_content}. Returns the result dict below."""
    result = {
        'tokens': [], 'lexical_errors': [],
        'trace': [], 'tree': None, 'syntax_error': None,
        'semantic_errors': [], 'python_code': '',
        'outputs': [], 'runtime_error': None,
        'stopped_at': None,     # 'scanner' | 'parser' | 'checker' | 'run' | None
    }
    # TODO (Member 4)
    return result
