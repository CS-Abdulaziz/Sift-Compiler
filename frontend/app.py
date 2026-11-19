"""Sift Phase 1 — compact Streamlit scanner interface.

All three outputs are visible on the same page for evidence screenshots.
The complete token stream stays available by scrolling and CSV export.

Repository layout:
    Sift-Compiler/src/scanner.py
    Sift-Compiler/frontend/app.py  <-- this file
    Sift-Compiler/frontend/examples/*.sift

Run from the repository root:
    python -m streamlit run frontend/app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st


# Use the team's scanner from src/ without changing any team source code.
APP_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = APP_DIR.parent
SCANNER_DIR = PROJECT_ROOT / "src"
if not (SCANNER_DIR / "scanner.py").exists():
    st.error("Cannot find src/scanner.py. Place frontend/ next to src/ in the repository.")
    st.stop()
if str(SCANNER_DIR) not in sys.path:
    sys.path.insert(0, str(SCANNER_DIR))
from scanner import scan_sift_file  # noqa: E402


st.set_page_config(
    page_title="Sift | Phase 1 Scanner",
    page_icon="🔎",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Compact page layout, designed for a single screenshot with editor + all outputs.
st.markdown(
    """
    <style>
      .block-container {
          max-width: 1850px;
          padding: 3.5rem 1.4rem 1.1rem !important;
      }
      h1, h2, h3 { letter-spacing: -0.02em; }
      h3 { padding-bottom: 0.1rem !important; }
      div[data-testid="stMetric"] { padding-top: 0.08rem; padding-bottom: 0.05rem; }
      div[data-testid="stMetricLabel"] p { font-size: 0.83rem; }
      div[data-testid="stMetricValue"] { font-size: 1.65rem; }
      textarea {
          font-family: Consolas, 'Cascadia Code', 'Courier New', monospace !important;
          font-size: 0.84rem !important;
          line-height: 1.48 !important;
      }
      .sift-topline { font-size: 1.12rem; font-weight: 800; letter-spacing: -.01em; line-height: 1.6; }
      .sift-muted { color: #7A8190; font-size: .79rem; }
      .sift-section { font-size: .98rem; font-weight: 750; margin: .55rem 0 .35rem; }
      div[data-testid="stVerticalBlock"] { gap: .55rem; }
      [data-testid="stDataFrame"] { margin-bottom: .1rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

EXAMPLE_DIR = APP_DIR / "examples"
EXAMPLES = {
    "01 · Passing students": "valid_passed.sift",
    "02 · Study hours": "valid_hours.sift",
    "03 · Score statistics": "valid_statistics.sift",
    "04 · Lexical errors A": "invalid_symbols_numbers.sift",
    "05 · Lexical errors B": "invalid_quote_identifier.sift",
}


def load_example(filename: str) -> str:
    return (EXAMPLE_DIR / filename).read_text(encoding="utf-8")


def build_symbol_table(tokens: list[tuple[str, int, str]]) -> list[dict[str, object]]:
    """A symbol's first occurrence only, excluding the reserved keywords."""
    first_seen: dict[str, int] = {}
    for kind, line_number, lexeme in tokens:
        if kind == "IDENTIFIER":
            first_seen.setdefault(lexeme.lower(), int(line_number))
    return [{"Identifier": name, "First line": line} for name, line in first_seen.items()]


def dataframe_height(row_count: int, *, minimum: int, maximum: int) -> int:
    """Fit short tables to their rows rather than showing distracting empty rows."""
    return max(minimum, min(maximum, 39 + row_count * 35))


if "source_code" not in st.session_state:
    st.session_state.source_code = load_example(EXAMPLES["01 · Passing students"])

st.markdown(
    '<div class="sift-topline">SIFT <span class="sift-muted">/ PHASE 01 · LEXICAL ANALYZER</span></div>',
    unsafe_allow_html=True,
)

# Slightly narrower source panel gives enough room to show all results at once.
editor_col, results_col = st.columns([0.88, 1.72], gap="large")

with editor_col:
    st.markdown('<div class="sift-section">Source code</div>', unsafe_allow_html=True)
    choice_col, load_col = st.columns([2.7, 1.0], gap="small")
    with choice_col:
        chosen = st.selectbox(
            "Test program",
            list(EXAMPLES),
            label_visibility="collapsed",
        )
    with load_col:
        load_pressed = st.button("Load", use_container_width=True)

    if load_pressed:
        st.session_state.source_code = load_example(EXAMPLES[chosen])
        st.session_state.pop("scan_result", None)
        st.session_state.pop("scanned_source", None)
        st.session_state.pop("scan_error", None)

    st.text_area(
        "Sift source",
        key="source_code",
        height=385,
        label_visibility="collapsed",
    )
    run_pressed = st.button("▶  Run Scanner", type="primary", use_container_width=True)
    st.caption("Scanner only · checks tokens, identifiers, and lexical errors")

if run_pressed:
    source = st.session_state.source_code
    if not source.strip():
        st.session_state.pop("scan_result", None)
        st.session_state["scan_error"] = "Enter a Sift program before running the scanner."
    else:
        try:
            tokens, errors, token_count = scan_sift_file(source)
            st.session_state["scan_result"] = {
                "tokens": tokens,
                "errors": errors,
                "total": token_count,
                "symbols": build_symbol_table(tokens),
            }
            st.session_state["scanned_source"] = source
            st.session_state.pop("scan_error", None)
        except Exception as exc:
            st.session_state.pop("scan_result", None)
            st.session_state["scan_error"] = f"Scanner error ({type(exc).__name__}): {exc}"

with results_col:
    st.markdown('<div class="sift-section">Scanner results</div>', unsafe_allow_html=True)
    if "scan_error" in st.session_state:
        st.error(st.session_state["scan_error"])

    if "scan_result" not in st.session_state:
        st.info("Select an example and click **Run Scanner** to display all results here.")
    else:
        result = st.session_state["scan_result"]
        if st.session_state.source_code != st.session_state.get("scanned_source"):
            st.warning("Source changed after the last scan. Click Run Scanner to update results.")

        metric_tokens, metric_names, metric_errors = st.columns(3, gap="small")
        metric_tokens.metric("Total tokens", result["total"])
        metric_names.metric("Identifiers", len(result["symbols"]))
        metric_errors.metric("Lexical errors", len(result["errors"]))

        # Both columns are simultaneously visible. No tabs or extra screenshots.
        tokens_col, detail_col = st.columns([1.13, 1.0], gap="medium")

        with tokens_col:
            st.markdown('<div class="sift-section">Tokens</div>', unsafe_allow_html=True)
            token_rows = [
                {"Type": kind, "Line": int(line), "Lexeme": lexeme}
                for kind, line, lexeme in result["tokens"]
            ]
            token_df = pd.DataFrame(token_rows, columns=["Type", "Line", "Lexeme"])
            st.dataframe(
                token_df,
                height=dataframe_height(len(token_rows), minimum=190, maximum=415),
                hide_index=True,
                use_container_width=True,
            )
            st.caption(f"{len(token_rows)} tokens · scroll to view the complete list")
            st.download_button(
                "Download all tokens (CSV)",
                data=token_df.to_csv(index=False).encode("utf-8-sig"),
                file_name="sift_tokens.csv",
                mime="text/csv",
                use_container_width=True,
            )

        with detail_col:
            st.markdown('<div class="sift-section">Symbol table</div>', unsafe_allow_html=True)
            symbol_df = pd.DataFrame(
                result["symbols"], columns=["Identifier", "First line"]
            )
            st.dataframe(
                symbol_df,
                height=dataframe_height(len(symbol_df), minimum=110, maximum=215),
                hide_index=True,
                use_container_width=True,
            )

            st.markdown('<div class="sift-section">Problems</div>', unsafe_allow_html=True)
            error_rows = [
                {"Line": int(line), "Message": message}
                for message, line in result["errors"]
            ]
            if error_rows:
                st.dataframe(
                    pd.DataFrame(error_rows, columns=["Line", "Message"]),
                    height=dataframe_height(len(error_rows), minimum=120, maximum=215),
                    hide_index=True,
                    use_container_width=True,
                )
            else:
                st.markdown("✅ No lexical errors found.")

st.markdown(
    '<div class="sift-muted" style="margin-top:.8rem;">'
    'Sift · Phase 1 Scanner Interface</div>',
    unsafe_allow_html=True,
)
