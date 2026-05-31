"""APP-003 Rule Engine — entry point."""
import sys
import os

_APP_DIR  = os.path.dirname(os.path.abspath(__file__))
_PMU_ROOT = os.path.dirname(os.path.dirname(_APP_DIR))
for _p in [_PMU_ROOT, _APP_DIR]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

import streamlit as st
from engine import init_state

st.set_page_config(
    page_title="Rule Engine — OSEPA PMU Tools",
    page_icon="⚙️",
    layout="wide",
)
init_state()

st.markdown("# ⚙️ Rule Engine")
st.markdown("**APP-003 · OSEPA PMU Tool Suite**")
st.markdown("---")

st.markdown("""
### What this tool does

Define validation and calculation rules once — apply them to any dataset.

Validate field requirements, data types, numeric ranges, and patterns.
Check cross-field logic (totals must match, dependencies must hold).
Calculate new columns using arithmetic, conditional logic, percentages,
and weighted scoring. Every failure is captured in a detailed exception report.

---

### Workflow

| Step | Page | What you do |
|------|------|-------------|
| 1 | **Upload** | Load your dataset |
| 2 | **Validation Rules** | Define field and cross-field validation rules |
| 3 | **Calculation Rules** | Define arithmetic, conditional, and scoring rules |
| 4 | **Generate** | Run all rules — download validated.xlsx + exception_report.xlsx |

---

### Outputs

| File | Contents |
|------|----------|
| **validated.xlsx** | Summary · All Data with status · Valid Records · Calc Log |
| **exception_report.xlsx** | Rule-by-rule exception counts + detailed failure rows |
""")

st.info("👈 Use the sidebar to navigate between steps.")
