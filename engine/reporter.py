"""Output generator for APP-003 Rule Engine."""
import io
import os
import sys
import datetime

import pandas as pd
from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

_APP_DIR  = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_PMU_ROOT = os.path.dirname(os.path.dirname(_APP_DIR))
for _p in [_PMU_ROOT, _APP_DIR]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

from shared import register
from .rule_model import RuleResult
from .executor import split_valid_invalid

_OUT_DIR = os.path.join(_APP_DIR, "outputs")
os.makedirs(_OUT_DIR, exist_ok=True)

_HDR_FILL   = PatternFill("solid", fgColor="1F3864")
_HDR_FONT   = Font(color="FFFFFF", bold=True, size=10)
_TITLE_FONT = Font(size=14, bold=True, color="1F3864")
_BOLD       = Font(bold=True)
_LIGHT      = PatternFill("solid", fgColor="D9E1F2")
_GREEN      = PatternFill("solid", fgColor="C6EFCE")
_ORANGE     = PatternFill("solid", fgColor="FFEB9C")
_RED        = PatternFill("solid", fgColor="FFC7CE")

_EXCEL_MAX  = 1_048_572  # Excel row limit minus header rows


def _hdr_cell(ws, value: str) -> WriteOnlyCell:
    c = WriteOnlyCell(ws, value=value)
    c.fill = _HDR_FILL
    c.font = _HDR_FONT
    c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    return c


def _title_cell(ws, value: str, color: str = "1F3864") -> WriteOnlyCell:
    c = WriteOnlyCell(ws, value=value)
    c.font = Font(size=12, bold=True, color=color)
    return c


def _write_df_stream(ws, df: pd.DataFrame):
    """Write header + data rows using write_only append â€” no memory accumulation."""
    ws.append([_hdr_cell(ws, str(col)) for col in df.columns])
    export = df.head(_EXCEL_MAX)
    for row_vals in export.values.tolist():
        ws.append([None if (isinstance(v, float) and v != v) else v for v in row_vals])


def _set_col_widths(ws, columns):
    for c_idx, col_name in enumerate(columns, start=1):
        ws.column_dimensions[get_column_letter(c_idx)].width = min(50, max(10, len(str(col_name)) + 2))


# â”€â”€ validated.xlsx â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def save_validated(
    result_df: pd.DataFrame, val_results: list, calc_log: list,
    project_code: str, artifact_id: str,
) -> tuple:
    valid_df, invalid_df = split_valid_invalid(result_df)

    wb = Workbook(write_only=True)

    # â”€â”€ Sheet 1: Summary â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    ws_sum = wb.create_sheet("Summary")

    ws_sum.append([_title_cell(ws_sum, f"Validation Summary â€” {artifact_id}")])
    ws_sum.append([WriteOnlyCell(ws_sum,
        value=f"Generated: {datetime.datetime.now().strftime('%d %b %Y %H:%M')}  |  "
              f"Project: {project_code}")])
    ws_sum.append([])

    total_rows    = len(result_df)
    status_col    = result_df.get("_Validation_Status", pd.Series(dtype=str))
    valid_count   = (status_col == "Valid").sum()
    invalid_count = (status_col == "Invalid").sum()
    warn_count    = (status_col == "Warning").sum()

    ws_sum.append([_hdr_cell(ws_sum, "Metric"), _hdr_cell(ws_sum, "Value")])
    for lbl, val in [
        ("Total Rows",    total_rows),
        ("Valid Rows",    int(valid_count)),
        ("Invalid Rows",  int(invalid_count)),
        ("Warning Rows",  int(warn_count)),
        ("Rules Applied", len(val_results)),
        ("Rules Passed",  sum(1 for r in val_results if r.status == "PASS")),
        ("Rules Failed",  sum(1 for r in val_results if r.status in ("FAIL", "WARN"))),
    ]:
        lbl_c = WriteOnlyCell(ws_sum, value=lbl)
        lbl_c.font = _BOLD
        ws_sum.append([lbl_c, val])

    ws_sum.append([])

    # Rule results table
    ws_sum.append([_hdr_cell(ws_sum, h) for h in
                   ["Rule Name", "Type", "Severity", "Total", "Passed", "Failed", "Fail %", "Status"]])
    for rr in val_results:
        sc = WriteOnlyCell(ws_sum, value=rr.status)
        sc.fill  = _GREEN if rr.status == "PASS" else (_ORANGE if rr.status == "WARN" else _RED)
        sc.font  = Font(bold=True,
            color="276221" if rr.status == "PASS" else ("9C6500" if rr.status == "WARN" else "9C0006"))
        ws_sum.append([
            rr.rule_name,
            rr.rule_type.replace("_", " ").title(),
            rr.severity,
            rr.total, rr.passed, rr.failed,
            round(rr.fail_pct, 2),
            sc,
        ])

    # â”€â”€ Sheet 2: Valid Records â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    ws_valid = wb.create_sheet(f"Valid Records ({len(valid_df):,})")
    ws_valid.freeze_panes = "A3"
    if not valid_df.empty:
        _set_col_widths(ws_valid, valid_df.columns)
        ws_valid.append([_title_cell(ws_valid,
            f"Valid Records â€” {len(valid_df):,} rows passed all error rules", "276221")])
        _write_df_stream(ws_valid, valid_df)
    else:
        ws_valid.append([WriteOnlyCell(ws_valid, value="No valid records found.")])

    # â”€â”€ Sheet 3: Invalid Records â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    if not invalid_df.empty:
        ws_inv = wb.create_sheet(f"Invalid Records ({len(invalid_df):,})")
        ws_inv.freeze_panes = "A3"
        _set_col_widths(ws_inv, invalid_df.columns)
        ws_inv.append([_title_cell(ws_inv,
            f"Invalid Records â€” {len(invalid_df):,} rows failed one or more error rules", "9C0006")])
        _write_df_stream(ws_inv, invalid_df)

    # â”€â”€ Sheet 4: Calc log â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    if calc_log:
        ws_calc = wb.create_sheet("Calculated Columns")
        ws_calc.append([_title_cell(ws_calc, "Calculation Rules Applied")])
        ws_calc.append([])
        ws_calc.append([_hdr_cell(ws_calc, h) for h in ["Rule Name", "Type", "Description"]])
        for entry in calc_log:
            ws_calc.append([entry.get("Rule"), entry.get("Type"), entry.get("Description")])

    fname = f"{artifact_id}_validated.xlsx"
    path  = os.path.join(_OUT_DIR, fname)
    buf   = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    with open(path, "wb") as f:
        f.write(buf.getvalue())
    buf.seek(0)
    return path, buf


# â”€â”€ exception_report.xlsx â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def save_exception_report(
    val_results: list, all_exceptions: list,
    project_code: str, artifact_id: str,
) -> tuple:
    wb = Workbook(write_only=True)

    # â”€â”€ Sheet 1: Exception Summary â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    ws_sum = wb.create_sheet("Exception Summary")

    ws_sum.append([_title_cell(ws_sum, f"Exception Report â€” {artifact_id}")])
    ws_sum.append([WriteOnlyCell(ws_sum,
        value=f"Generated: {datetime.datetime.now().strftime('%d %b %Y %H:%M')}  |  "
              f"Project: {project_code}")])
    ws_sum.append([])

    ws_sum.append([_hdr_cell(ws_sum, h) for h in
                   ["Rule Name", "Type", "Severity", "Total Rows", "Exceptions", "Exception %", "Status"]])
    for rr in val_results:
        sc = WriteOnlyCell(ws_sum, value=rr.status)
        sc.fill = _GREEN if rr.status == "PASS" else (_ORANGE if rr.status == "WARN" else _RED)
        sc.font = Font(bold=True,
            color="276221" if rr.status == "PASS" else ("9C6500" if rr.status == "WARN" else "9C0006"))
        ws_sum.append([
            rr.rule_name,
            rr.rule_type.replace("_", " ").title(),
            rr.severity,
            rr.total, rr.failed,
            round(rr.fail_pct, 2),
            sc,
        ])

    # â”€â”€ Sheet 2: All Exceptions â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    if all_exceptions:
        ws_exc = wb.create_sheet(f"All Exceptions ({len(all_exceptions):,})")
        ws_exc.freeze_panes = "A2"
        exc_df = pd.DataFrame(all_exceptions)
        col_order = [c for c in ["Row #", "Rule", "Severity", "Column", "Value", "Message"]
                     if c in exc_df.columns]
        _set_col_widths(ws_exc, col_order)
        _write_df_stream(ws_exc, exc_df[col_order])

    # â”€â”€ Per-rule exception sheets (capped to rules with failures) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    for rr in val_results:
        if not rr.error_details:
            continue
        sheet_name = f"{rr.rule_name[:25]} ({rr.failed})"[:31]
        wsr = wb.create_sheet(sheet_name)
        wsr.freeze_panes = "A2"
        exc_df = pd.DataFrame(rr.error_details)
        col_order = [c for c in ["Row #", "Column", "Value", "Message"] if c in exc_df.columns]
        _set_col_widths(wsr, col_order)
        _write_df_stream(wsr, exc_df[col_order])

    fname = f"{artifact_id}_exception_report.xlsx"
    path  = os.path.join(_OUT_DIR, fname)
    buf   = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    with open(path, "wb") as f:
        f.write(buf.getvalue())
    buf.seek(0)
    return path, buf


def register_outputs(artifact_id, project_code, val_path, exc_path) -> None:
    for path, rtype in [(val_path, "Validated Dataset"), (exc_path, "Exception Report")]:
        register(
            artifact_id=artifact_id,
            app_id="APP-003",
            project=project_code,
            report_type=rtype,
            output_file=str(path),
            status="Generated",
        )

