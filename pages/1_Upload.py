"""Page 1 — Upload data file."""
import sys
import os

_APP_DIR  = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_PMU_ROOT = os.path.dirname(os.path.dirname(_APP_DIR))
for _p in [_PMU_ROOT, _APP_DIR]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

import pandas as pd
import streamlit as st
from engine import init_state, reset_state, set_df, set_job, get_job, RuleJob

st.set_page_config(page_title="Upload — Rule Engine", page_icon="📤", layout="wide")
init_state()

with st.sidebar:
    st.markdown("## ⚙️ Rule Engine")
    st.caption("APP-003 · OSEPA PMU Tool Suite")
    st.markdown("---")
    job = get_job()
    if job.filename:
        st.success(f"**{job.filename}**")
        st.caption(f"{len(job.rules)} rule(s) defined")
    if st.button("🗑 Start Over", use_container_width=True):
        reset_state(); st.rerun()

st.markdown("# 📤 Upload File")
st.caption("Step 1 of 4 — Load the dataset to validate and calculate")
st.markdown("---")

col_left, col_right = st.columns([2, 1])
with col_left:
    uploaded = st.file_uploader("Upload data file", type=["csv", "xlsx"])
with col_right:
    job = get_job()
    project_code = st.text_input("Project Code", value=job.project_code or "PMU")

if uploaded is None:
    job = get_job()
    if job.filename:
        st.info(f"**{job.filename}** already loaded — navigate to **Validation Rules** in the sidebar to continue.")
    else:
        st.info("Upload a CSV or XLSX file to begin.")
    st.stop()

try:
    df = pd.read_csv(uploaded) if uploaded.name.endswith(".csv") else pd.read_excel(uploaded)
except Exception as e:
    st.error(f"Could not read file: {e}")
    st.stop()

# Auto-save immediately after loading
job = RuleJob(
    project_code=project_code.strip().upper() or "PMU",
    filename=uploaded.name,
    rules=get_job().rules,
)
set_df(df)
set_job(job)

st.success(f"Loaded **{len(df):,} rows** × **{len(df.columns)} columns** from `{uploaded.name}`")

with st.expander("Preview first 10 rows", expanded=True):
    st.dataframe(df.head(10), use_container_width=True)

st.markdown("### Column Summary")
summary_rows = []
for col in df.columns:
    null_pct = round(df[col].isna().mean() * 100, 1)
    unique   = df[col].dropna().nunique()
    sample   = str(df[col].dropna().iloc[0]) if df[col].dropna().shape[0] > 0 else "—"
    summary_rows.append({
        "Column": col,
        "Dtype":  str(df[col].dtype),
        "Null %": null_pct,
        "Unique": unique,
        "Sample": sample[:40],
    })
st.dataframe(pd.DataFrame(summary_rows), use_container_width=True, hide_index=True)

st.markdown("---")
st.success("File loaded. Navigate to **Validation Rules** in the sidebar to continue.")
