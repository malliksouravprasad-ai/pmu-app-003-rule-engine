"""Page 2 — Define validation rules."""
import sys
import os

_APP_DIR  = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_PMU_ROOT = os.path.dirname(os.path.dirname(_APP_DIR))
for _p in [_PMU_ROOT, _APP_DIR]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

import streamlit as st
from engine import (
    init_state, reset_state, has_data,
    get_df, get_job, add_rule, remove_rule,
    Rule, SEVERITY_LEVELS, COMPARE_OPS, TYPE_OPTIONS, PATTERN_PRESETS,
)

st.set_page_config(page_title="Validation Rules — Rule Engine", page_icon="✅", layout="wide")
init_state()

with st.sidebar:
    st.markdown("## ⚙️ Rule Engine")
    st.caption("APP-003 · OSEPA PMU Tool Suite")
    st.markdown("---")
    job = get_job()
    val_rules = [r for r in job.rules if r.rule_type not in ("arithmetic","conditional","percentage","score")]
    st.info(f"**{len(val_rules)}** validation rule(s)")
    if st.button("🗑 Start Over", use_container_width=True):
        reset_state(); st.rerun()

st.markdown("# ✅ Validation Rules")
st.caption("Step 2 of 4 — Define field and cross-field validation rules")
st.markdown("---")

if not has_data():
    st.warning("Please upload a file first.")
    st.stop()

df   = get_df()
cols = list(df.columns)
num_cols = list(df.select_dtypes(include="number").columns)

SEVER_LABELS = {"error": "Error (excludes row from valid set)", "warning": "Warning (flags but keeps row)", "info": "Info only"}

# ── Section 1: Field Validation ───────────────────────────────────────────────
st.markdown("## Field Validation")

tab1, tab2, tab3, tab4 = st.tabs(["📌 Required", "🔢 Type Check", "📏 Range Check", "🔤 Pattern Check"])

with tab1:
    st.caption("Flag rows where selected columns are blank or null.")
    c1, c2 = st.columns([3, 1])
    req_cols     = c1.multiselect("Columns that must not be blank", options=cols, key="req_cols")
    req_name     = c1.text_input("Rule name", value="Required Fields Check", key="req_name")
    req_severity = c2.selectbox("Severity", options=SEVERITY_LEVELS,
                                format_func=lambda x: x.title(), key="req_sev")
    if st.button("Add Required Rule", key="add_req", use_container_width=True):
        if not req_cols: st.error("Select at least one column.")
        else:
            add_rule(Rule(name=req_name, rule_type="required", severity=req_severity,
                          params={"columns": req_cols}))
            st.success("Rule added."); st.rerun()

with tab2:
    st.caption("Ensure column values can be parsed as the expected data type.")
    c1, c2 = st.columns([3, 1])
    tc_col   = c1.selectbox("Column", options=[""] + cols, key="tc_col")
    tc_type  = c1.selectbox("Expected type", options=TYPE_OPTIONS,
                             format_func=lambda x: {
                                 "numeric": "Numeric (any number)",
                                 "positive_numeric": "Positive Numeric (>= 0)",
                                 "integer": "Integer (whole number)",
                                 "date": "Date",
                                 "text": "Text (any string)",
                             }.get(x, x), key="tc_type")
    tc_name  = c1.text_input("Rule name", value=f"Type Check", key="tc_name")
    tc_sev   = c2.selectbox("Severity", options=SEVERITY_LEVELS, key="tc_sev")
    if st.button("Add Type Check Rule", key="add_tc", use_container_width=True):
        if not tc_col: st.error("Select a column.")
        else:
            add_rule(Rule(name=tc_name or f"{tc_col} Type Check", rule_type="type_check",
                          severity=tc_sev, params={"column": tc_col, "expected_type": tc_type}))
            st.success("Rule added."); st.rerun()

with tab3:
    st.caption("Flag numeric values outside an acceptable min/max range.")
    c1, c2 = st.columns([3, 1])
    rc_col    = c1.selectbox("Column", options=[""] + cols, key="rc_col")
    rc_min    = c1.text_input("Minimum value (leave blank = no minimum)", key="rc_min")
    rc_max    = c1.text_input("Maximum value (leave blank = no maximum)", key="rc_max")
    rc_name   = c1.text_input("Rule name", value="Range Check", key="rc_name")
    rc_sev    = c2.selectbox("Severity", options=SEVERITY_LEVELS, key="rc_sev")
    if st.button("Add Range Check Rule", key="add_rc", use_container_width=True):
        if not rc_col: st.error("Select a column.")
        else:
            params = {"column": rc_col}
            if rc_min.strip(): params["min_val"] = float(rc_min)
            if rc_max.strip(): params["max_val"] = float(rc_max)
            add_rule(Rule(name=rc_name or f"{rc_col} Range Check", rule_type="range_check",
                          severity=rc_sev, params=params))
            st.success("Rule added."); st.rerun()

with tab4:
    st.caption("Validate text values against a predefined or custom pattern.")
    c1, c2 = st.columns([3, 1])
    pc_col    = c1.selectbox("Column", options=[""] + cols, key="pc_col")
    pc_preset = c1.selectbox("Pattern", options=list(PATTERN_PRESETS.keys()),
                              format_func=lambda x: PATTERN_PRESETS[x][1], key="pc_preset")
    pc_custom = ""
    if pc_preset == "custom":
        pc_custom = c1.text_input("Custom regex pattern", placeholder="e.g. ^[A-Z]{2}\\d{4}$", key="pc_custom")
    pc_name   = c1.text_input("Rule name", value="Pattern Check", key="pc_name")
    pc_sev    = c2.selectbox("Severity", options=SEVERITY_LEVELS, key="pc_sev")
    if st.button("Add Pattern Check Rule", key="add_pc", use_container_width=True):
        if not pc_col: st.error("Select a column.")
        else:
            add_rule(Rule(name=pc_name or f"{pc_col} Pattern Check", rule_type="pattern_check",
                          severity=pc_sev, params={"column": pc_col, "pattern_preset": pc_preset,
                                                   "custom_regex": pc_custom}))
            st.success("Rule added."); st.rerun()

st.markdown("---")

# ── Section 2: Cross-Field Validation ────────────────────────────────────────
st.markdown("## Cross-Field Validation")

tab5, tab6, tab7 = st.tabs(["⚖️ Compare Columns", "🔗 Dependency Check", "∑ Consistency Check"])

with tab5:
    st.caption("Validate that Column A [op] Column B for every row (e.g. Total >= Boys + Girls).")
    c1, c2 = st.columns([3, 1])
    cmp_a    = c1.selectbox("Column A", options=[""] + cols, key="cmp_a")
    cmp_op   = c1.selectbox("Operator", options=list(COMPARE_OPS.keys()),
                             format_func=lambda x: COMPARE_OPS[x], key="cmp_op")
    cmp_b    = c1.selectbox("Column B", options=[""] + cols, key="cmp_b")
    cmp_name = c1.text_input("Rule name", value="Column Comparison", key="cmp_name")
    cmp_msg  = c1.text_input("Failure message", placeholder="e.g. Total must be >= sum of parts",key="cmp_msg")
    cmp_sev  = c2.selectbox("Severity", options=SEVERITY_LEVELS, key="cmp_sev")
    if st.button("Add Compare Rule", key="add_cmp", use_container_width=True):
        if not cmp_a or not cmp_b: st.error("Select both columns.")
        else:
            add_rule(Rule(name=cmp_name, rule_type="compare_columns", severity=cmp_sev,
                          params={"col_a": cmp_a, "col_b": cmp_b, "op": cmp_op,
                                  "message": cmp_msg or f"{cmp_a} {COMPARE_OPS[cmp_op]} {cmp_b}"}))
            st.success("Rule added."); st.rerun()

with tab6:
    st.caption("IF Column A has a value THEN Column B must not be blank.")
    c1, c2 = st.columns([3, 1])
    dep_if_col  = c1.selectbox("IF column", options=[""] + cols, key="dep_if")
    dep_if_op   = c1.selectbox("Condition", options=["is_not_blank", "is_blank", "equals", "not_equals"],
                                format_func=lambda x: {
                                    "is_not_blank": "is not blank",
                                    "is_blank": "is blank",
                                    "equals": "equals value",
                                    "not_equals": "does not equal value",
                                }.get(x, x), key="dep_if_op")
    dep_if_val  = ""
    if dep_if_op in ("equals", "not_equals"):
        dep_if_val = c1.text_input("Value to compare", key="dep_if_val")
    dep_then    = c1.selectbox("THEN column must not be blank", options=[""] + cols, key="dep_then")
    dep_name    = c1.text_input("Rule name", value="Dependency Check", key="dep_name")
    dep_sev     = c2.selectbox("Severity", options=SEVERITY_LEVELS, key="dep_sev")
    if st.button("Add Dependency Rule", key="add_dep", use_container_width=True):
        if not dep_if_col or not dep_then: st.error("Select both columns.")
        else:
            add_rule(Rule(name=dep_name, rule_type="dependency_check", severity=dep_sev,
                          params={"if_col": dep_if_col, "if_op": dep_if_op,
                                  "if_val": dep_if_val, "then_col": dep_then}))
            st.success("Rule added."); st.rerun()

with tab7:
    st.caption("Ensure columns sum to the expected total (e.g. Boys + Girls = Total).")
    c1, c2 = st.columns([3, 1])
    cs_addends  = c1.multiselect("Addend columns (will be summed)", options=cols, key="cs_add")
    cs_total    = c1.selectbox("Must equal (sum column)", options=[""] + cols, key="cs_total")
    cs_tol      = c1.number_input("Tolerance (allowed difference)", value=0, min_value=0, key="cs_tol")
    cs_name     = c1.text_input("Rule name", value="Consistency Check", key="cs_name")
    cs_sev      = c2.selectbox("Severity", options=SEVERITY_LEVELS, key="cs_sev")
    if st.button("Add Consistency Rule", key="add_cs", use_container_width=True):
        if len(cs_addends) < 2 or not cs_total: st.error("Select at least 2 addend columns and a total column.")
        else:
            add_rule(Rule(name=cs_name, rule_type="consistency_check", severity=cs_sev,
                          params={"addend_cols": cs_addends, "sum_col": cs_total, "tolerance": cs_tol}))
            st.success("Rule added."); st.rerun()

# ── Rule list ─────────────────────────────────────────────────────────────────
st.markdown("---")
job = get_job()
val_rules = [r for r in job.rules if r.rule_type not in ("arithmetic","conditional","percentage","score")]
if val_rules:
    st.markdown(f"### Validation Rules Defined ({len(val_rules)})")
    for r in val_rules:
        c1, c2 = st.columns([5, 1])
        c1.markdown(f"- **{r.name}** · `{r.rule_type}` · {r.severity}")
        if c2.button("🗑", key=f"del_{r.rule_id}"):
            remove_rule(r.rule_id); st.rerun()
else:
    st.info("No validation rules defined yet.")
