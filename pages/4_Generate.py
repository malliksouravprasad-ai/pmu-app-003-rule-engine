"""Page 4 — Run rules and generate outputs."""
import sys
import os

_APP_DIR  = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_PMU_ROOT = os.path.dirname(os.path.dirname(_APP_DIR))
for _p in [_PMU_ROOT, _APP_DIR]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

import pandas as pd
import streamlit as st
from engine import (
    init_state, reset_state, has_data, has_rules, has_results,
    get_df, get_job, set_job, get_results, set_results, set_calc_df,
    run_all_rules, split_valid_invalid,
    save_validated, save_exception_report, register_outputs,
)
from shared import generate_id

st.set_page_config(page_title="Generate — Rule Engine", page_icon="📥", layout="wide")
init_state()

with st.sidebar:
    st.markdown("## ⚙️ Rule Engine")
    st.caption("APP-003 · OSEPA PMU Tool Suite")
    st.markdown("---")
    job = get_job()
    total_rules = len([r for r in job.rules if r.enabled])
    st.info(f"**{total_rules}** rule(s) defined")
    if has_results():
        res = get_results()
        val_results, _, _ = res
        passed = sum(1 for r in val_results if r.status == "PASS")
        failed = sum(1 for r in val_results if r.status in ("FAIL","WARN"))
        if failed: st.error(f"{failed} rule(s) failed")
        else: st.success("All rules passed")
    if st.button("🗑 Start Over", use_container_width=True):
        reset_state(); st.rerun()

st.markdown("# 📥 Generate Output")
st.caption("Step 4 of 4 — Run all rules and download your outputs")
st.markdown("---")

if not has_data():
    st.warning("Please upload a file first.")
    st.stop()

df  = get_df()
job = get_job()
project_code = job.project_code or "PMU"

artifact_id = job.artifact_id or generate_id(project_code, "RUL")
job.artifact_id = artifact_id
set_job(job)

# ── Rules summary ─────────────────────────────────────────────────────────────
val_rules  = [r for r in job.rules if r.rule_type not in ("arithmetic","conditional","percentage","score")]
calc_rules = [r for r in job.rules if r.rule_type in ("arithmetic","conditional","percentage","score")]

c1, c2, c3 = st.columns(3)
c1.metric("Validation Rules", len(val_rules))
c2.metric("Calculation Rules", len(calc_rules))
c3.metric("Dataset Rows", f"{len(df):,}")

if not (val_rules or calc_rules):
    st.warning("No rules defined. Go to **Validation Rules** or **Calculation Rules** pages.")
    st.stop()

# ── Run rules ─────────────────────────────────────────────────────────────────
if st.button("▶ Run All Rules", type="primary", use_container_width=True):
    with st.spinner("Running rules…"):
        result_df, val_results, all_exceptions, calc_log = run_all_rules(df, job.rules)
    set_results((val_results, all_exceptions, calc_log))
    set_calc_df(result_df)
    st.success("Rules executed.")
    st.rerun()

if not has_results():
    st.info("Click **Run All Rules** to execute all validation and calculation rules.")
    st.stop()

val_results, all_exceptions, calc_log = get_results()
result_df = st.session_state.get("re_calc_df", df)

# ── Results overview ──────────────────────────────────────────────────────────
st.markdown("### Results Overview")

valid_count   = (result_df.get("_Validation_Status", pd.Series()) == "Valid").sum() if "_Validation_Status" in result_df.columns else len(result_df)
invalid_count = (result_df.get("_Validation_Status", pd.Series()) == "Invalid").sum() if "_Validation_Status" in result_df.columns else 0
warn_count    = (result_df.get("_Validation_Status", pd.Series()) == "Warning").sum() if "_Validation_Status" in result_df.columns else 0

m1, m2, m3, m4 = st.columns(4)
m1.metric("Total Rows",   len(df))
m2.metric("Valid Rows",   valid_count,   delta=f"{round(valid_count/len(df)*100,1)}%" if len(df) > 0 else None)
m3.metric("Invalid Rows", invalid_count, delta=f"-{invalid_count}" if invalid_count > 0 else None,
          delta_color="inverse")
m4.metric("Warnings",     warn_count)

# Validation rule results table
if val_results:
    st.markdown("#### Validation Rule Results")
    res_df = pd.DataFrame([{
        "Rule": r.rule_name, "Type": r.rule_type.replace("_"," ").title(),
        "Severity": r.severity, "Passed": r.passed, "Failed": r.failed,
        "Fail %": r.fail_pct, "Status": r.status,
    } for r in val_results])

    def _color_status(v):
        if v == "PASS": return "background-color: #C6EFCE; color: #276221; font-weight: bold"
        if v == "WARN": return "background-color: #FFEB9C; color: #9C6500; font-weight: bold"
        if v == "FAIL": return "background-color: #FFC7CE; color: #9C0006; font-weight: bold"
        return ""

    st.dataframe(
        res_df.style.map(_color_status, subset=["Status"]),
        use_container_width=True, hide_index=True,
    )

# Exception preview
if all_exceptions:
    with st.expander(f"Exception Preview (first 20 of {len(all_exceptions):,} issues)", expanded=False):
        exc_df = pd.DataFrame(all_exceptions[:20])
        col_order = [c for c in ["Row #","Rule","Severity","Column","Value","Message"] if c in exc_df.columns]
        st.dataframe(exc_df[col_order], use_container_width=True, hide_index=True)

# Calc log
if calc_log:
    with st.expander(f"Calculated Columns ({len(calc_log)})", expanded=False):
        for entry in calc_log:
            st.markdown(f"- **{entry['Rule']}** · `{entry['Type']}` · {entry['Description']}")

st.markdown("---")

# ── Generate outputs ──────────────────────────────────────────────────────────
b1, b2 = st.columns(2)
with b1:
    if st.button("📊 Generate validated.xlsx", use_container_width=True, type="primary"):
        with st.spinner("Building workbook…"):
            path, buf = save_validated(result_df, val_results, calc_log, project_code, artifact_id)
        st.download_button("⬇ Download validated.xlsx", buf,
            file_name=os.path.basename(str(path)),
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True)

with b2:
    if st.button("📋 Generate exception_report.xlsx", use_container_width=True, type="primary"):
        with st.spinner("Building exception report…"):
            path, buf = save_exception_report(val_results, all_exceptions, project_code, artifact_id)
        st.download_button("⬇ Download exception_report.xlsx", buf,
            file_name=os.path.basename(str(path)),
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True)

st.markdown("---")
if st.button("📦 Generate All Outputs", use_container_width=True):
    with st.spinner("Generating all outputs…"):
        val_path, val_buf = save_validated(result_df, val_results, calc_log, project_code, artifact_id)
        exc_path, exc_buf = save_exception_report(val_results, all_exceptions, project_code, artifact_id)
        register_outputs(artifact_id, project_code, val_path, exc_path)

    st.success(f"All outputs generated! Artifact ID: **{artifact_id}**")
    d1, d2 = st.columns(2)
    with d1:
        st.download_button("⬇ validated.xlsx", val_buf,
            file_name=os.path.basename(str(val_path)),
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True, type="primary")
    with d2:
        st.download_button("⬇ exception_report.xlsx", exc_buf,
            file_name=os.path.basename(str(exc_path)),
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True, type="primary")
