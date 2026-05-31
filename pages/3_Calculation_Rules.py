"""Page 3 — Define calculation rules."""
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
    Rule, ARITH_OPS, COMPARE_OPS,
)

st.set_page_config(page_title="Calculation Rules — Rule Engine", page_icon="🧮", layout="wide")
init_state()

with st.sidebar:
    st.markdown("## ⚙️ Rule Engine")
    st.caption("APP-003 · OSEPA PMU Tool Suite")
    st.markdown("---")
    job = get_job()
    calc_rules = [r for r in job.rules if r.rule_type in ("arithmetic","conditional","percentage","score")]
    st.info(f"**{len(calc_rules)}** calculation rule(s)")
    if st.button("🗑 Start Over", use_container_width=True):
        reset_state(); st.rerun()

st.markdown("# 🧮 Calculation Rules")
st.caption("Step 3 of 4 — Add new calculated columns to the dataset")
st.markdown("---")

if not has_data():
    st.warning("Please upload a file first.")
    st.stop()

df   = get_df()
cols = list(df.columns)
num_cols = list(df.select_dtypes(include="number").columns)

st.info("Calculation rules run **before** validation rules. New columns they create can be used in validation.")

tab1, tab2, tab3, tab4 = st.tabs(["➕ Arithmetic", "❓ Conditional", "📊 Percentage", "🏆 Score"])

# ── Arithmetic ────────────────────────────────────────────────────────────────
with tab1:
    st.caption("Create a new column by combining two numeric columns.")
    c1, c2 = st.columns(2)
    with c1:
        ar_col_a  = st.selectbox("Column A", options=[""] + cols, key="ar_a")
        ar_op     = st.selectbox("Operation", options=list(ARITH_OPS.keys()),
                                  format_func=lambda x: ARITH_OPS[x], key="ar_op")
        ar_col_b  = st.selectbox("Column B", options=[""] + cols, key="ar_b")
    with c2:
        ar_new    = st.text_input("New column name", placeholder="e.g. Net Enrolled", key="ar_new")
        ar_name   = st.text_input("Rule name", value="Arithmetic Calculation", key="ar_name")
    if st.button("Add Arithmetic Rule", key="add_ar", use_container_width=True):
        if not ar_col_a or not ar_col_b: st.error("Select both columns.")
        elif not ar_new.strip(): st.error("New column name is required.")
        else:
            add_rule(Rule(name=ar_name, rule_type="arithmetic", severity="info",
                          params={"new_col": ar_new.strip(), "col_a": ar_col_a,
                                  "col_b": ar_col_b, "op": ar_op}))
            st.success("Rule added."); st.rerun()

# ── Conditional ───────────────────────────────────────────────────────────────
with tab2:
    st.caption("IF a condition is met THEN assign one value, ELSE assign another.")
    c1, c2 = st.columns(2)
    with c1:
        cd_col    = st.selectbox("Condition column", options=[""] + cols, key="cd_col")
        cd_op     = st.selectbox("Condition operator", options=list(COMPARE_OPS.keys()),
                                  format_func=lambda x: COMPARE_OPS[x], key="cd_op")
        cd_val    = st.text_input("Condition value", key="cd_val")
    with c2:
        cd_then   = st.text_input("THEN value (or column name)", placeholder='e.g. "High" or column name', key="cd_then")
        cd_then_col = st.checkbox("THEN is a column reference", value=False, key="cd_then_col")
        cd_else   = st.text_input("ELSE value (or column name)", placeholder='e.g. "Low" or column name', key="cd_else")
        cd_else_col = st.checkbox("ELSE is a column reference", value=False, key="cd_else_col")
        cd_new    = st.text_input("New column name", placeholder="e.g. Performance Band", key="cd_new")
        cd_name   = st.text_input("Rule name", value="Conditional Assignment", key="cd_name")
    if st.button("Add Conditional Rule", key="add_cd", use_container_width=True):
        if not cd_col: st.error("Select a condition column.")
        elif not cd_new.strip(): st.error("New column name is required.")
        else:
            add_rule(Rule(name=cd_name, rule_type="conditional", severity="info",
                          params={"new_col": cd_new.strip(), "condition_col": cd_col,
                                  "condition_op": cd_op, "condition_val": cd_val,
                                  "then_value": cd_then, "else_value": cd_else,
                                  "then_is_column": cd_then_col, "else_is_column": cd_else_col}))
            st.success("Rule added."); st.rerun()

# ── Percentage ────────────────────────────────────────────────────────────────
with tab3:
    st.caption("Calculate (Numerator ÷ Denominator) × 100 as a new column.")
    c1, c2 = st.columns(2)
    with c1:
        pct_num  = st.selectbox("Numerator column", options=[""] + cols, key="pct_num")
        pct_den  = st.selectbox("Denominator column", options=[""] + cols, key="pct_den")
    with c2:
        pct_new  = st.text_input("New column name", placeholder="e.g. Attendance %", key="pct_new")
        pct_dec  = st.number_input("Decimal places", value=1, min_value=0, key="pct_dec")
        pct_name = st.text_input("Rule name", value="Percentage Calculation", key="pct_name")
    if st.button("Add Percentage Rule", key="add_pct", use_container_width=True):
        if not pct_num or not pct_den: st.error("Select both columns.")
        elif not pct_new.strip(): st.error("New column name is required.")
        else:
            add_rule(Rule(name=pct_name, rule_type="percentage", severity="info",
                          params={"new_col": pct_new.strip(), "numerator_col": pct_num,
                                  "denominator_col": pct_den, "round_decimals": int(pct_dec)}))
            st.success("Rule added."); st.rerun()

# ── Score ─────────────────────────────────────────────────────────────────────
with tab4:
    st.caption("Assign weighted points based on conditions — creates a composite score column.")
    sc_new    = st.text_input("New score column name", placeholder="e.g. School Score", key="sc_new")
    sc_name   = st.text_input("Rule name", value="Score Calculation", key="sc_name")
    sc_max    = st.number_input("Maximum possible score (for % column, 0 = skip)", value=100, min_value=0, key="sc_max")

    st.markdown("**Define scoring criteria:**")
    sc_n = st.number_input("Number of criteria", min_value=1, max_value=8, value=2, key="sc_n")
    criteria = []
    for i in range(int(sc_n)):
        c1, c2, c3, c4 = st.columns([2, 2, 2, 1])
        sc_col = c1.selectbox(f"Column {i+1}", options=[""] + cols, key=f"sc_col_{i}")
        sc_op  = c2.selectbox(f"Operator {i+1}", options=list(COMPARE_OPS.keys()),
                               format_func=lambda x: COMPARE_OPS[x], key=f"sc_op_{i}")
        sc_val = c3.text_input(f"Value {i+1}", key=f"sc_val_{i}")
        sc_pts = c4.number_input(f"Points {i+1}", value=10, key=f"sc_pts_{i}")
        if sc_col:
            criteria.append({"column": sc_col, "op": sc_op, "val": sc_val, "points": sc_pts})

    if st.button("Add Score Rule", key="add_sc", use_container_width=True):
        if not sc_new.strip(): st.error("New column name is required.")
        elif not criteria: st.error("Define at least one criterion.")
        else:
            add_rule(Rule(name=sc_name, rule_type="score", severity="info",
                          params={"new_col": sc_new.strip(), "criteria": criteria,
                                  "max_score": sc_max if sc_max > 0 else None}))
            st.success("Rule added."); st.rerun()

# ── Rule list ─────────────────────────────────────────────────────────────────
st.markdown("---")
job = get_job()
calc_rules = [r for r in job.rules if r.rule_type in ("arithmetic","conditional","percentage","score")]
if calc_rules:
    st.markdown(f"### Calculation Rules Defined ({len(calc_rules)})")
    for r in calc_rules:
        c1, c2 = st.columns([5, 1])
        new_col = r.params.get("new_col", "")
        c1.markdown(f"- **{r.name}** · `{r.rule_type}` · creates `{new_col}`")
        if c2.button("🗑", key=f"del_{r.rule_id}"):
            remove_rule(r.rule_id); st.rerun()
else:
    st.info("No calculation rules defined yet. This step is optional.")
