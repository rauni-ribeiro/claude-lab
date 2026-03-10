"""
tools/excel.py
--------------
Generates a structured Excel report for Ben's project analysis.

Uses openpyxl — runs entirely locally, no API cost.
Output: outputs/<project_name>_report.xlsx

Three sheets:
  1. Verdict    — project approval, reason, recommendation
  2. Stacks     — full comparison table with scores and costs
  3. Budget     — cost breakdown including API session cost
"""

import os
from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import (
    Font, PatternFill, Alignment, Border, Side
)
from openpyxl.utils import get_column_letter


OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "outputs")

# Color palette
CLR_DARK        = "0F0F23"
CLR_HEADER      = "1A1A2E"
CLR_ACCENT      = "E94560"
CLR_GREEN       = "2ECC71"
CLR_YELLOW      = "F39C12"
CLR_RED         = "E74C3C"
CLR_WHITE       = "FFFFFF"
CLR_LIGHT_BG    = "F5F5F5"
CLR_MID_BG      = "E8E8E8"

VERDICT_COLORS = {
    "APPROVED":     CLR_GREEN,
    "NOT APPROVED": CLR_RED,
    "NEEDS REVIEW": CLR_YELLOW,
}


def _thin_border():
    s = Side(style="thin", color="CCCCCC")
    return Border(left=s, right=s, top=s, bottom=s)


def _header_cell(ws, row, col, value, bg=CLR_HEADER, fg=CLR_WHITE, bold=True, size=11):
    cell = ws.cell(row=row, column=col, value=value)
    cell.font       = Font(bold=bold, color=fg, size=size, name="Courier New")
    cell.fill       = PatternFill("solid", fgColor=bg)
    cell.alignment  = Alignment(horizontal="center", vertical="center", wrap_text=True)
    cell.border     = _thin_border()
    return cell


def _data_cell(ws, row, col, value, bg=CLR_WHITE, bold=False, align="left"):
    cell = ws.cell(row=row, column=col, value=value)
    cell.font       = Font(bold=bold, color="1A1A2E", size=10, name="Courier New")
    cell.fill       = PatternFill("solid", fgColor=bg)
    cell.alignment  = Alignment(horizontal=align, vertical="center", wrap_text=True)
    cell.border     = _thin_border()
    return cell


def save_excel_report(
    project_name: str,
    verdict: str,
    verdict_reason: str,
    stacks: list,
    recommendation: str,
    api_cost_this_session_usd: float = 0.02,
) -> str:
    """
    Parameters
    ----------
    project_name               : str
    verdict                    : "APPROVED" | "NOT APPROVED" | "NEEDS REVIEW"
    verdict_reason             : str — Ben's plain-language explanation
    stacks                     : list of dicts:
        - name                 (str)
        - monthly_cost_usd     (float)
        - setup_cost_usd       (float)
        - annual_cost_usd      (float)
        - performance_score    (int, 1-10)
        - longevity_score      (int, 1-10)
        - recommended          (bool)
        - notes                (str)
    recommendation             : str — Ben's final recommendation
    api_cost_this_session_usd  : float — estimated cost of this Ben session

    Returns
    -------
    Absolute path to the generated .xlsx file.
    """
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    wb = Workbook()

    # ══════════════════════════════════════════════════════════════════════
    # SHEET 1 — VERDICT
    # ══════════════════════════════════════════════════════════════════════
    ws1 = wb.active
    ws1.title = "Verdict"
    ws1.column_dimensions["A"].width = 22
    ws1.column_dimensions["B"].width = 70
    ws1.row_dimensions[1].height = 40

    _header_cell(ws1, 1, 1, "BEN'S VERDICT REPORT",
                 bg=CLR_ACCENT, size=14, bold=True)
    ws1.merge_cells("A1:B1")

    rows = [
        ("Project",        project_name),
        ("Date",           datetime.now().strftime("%Y-%m-%d %H:%M")),
        ("Verdict",        verdict),
        ("Reason",         verdict_reason),
        ("Recommendation", recommendation),
        ("Session Cost",   f"~${api_cost_this_session_usd:.4f} USD"),
        ("Company Budget", "$5.00 USD  |  Operating: $3.00 USD"),
    ]

    for i, (label, value) in enumerate(rows, start=2):
        ws1.row_dimensions[i].height = 30
        bg = CLR_MID_BG if i % 2 == 0 else CLR_LIGHT_BG
        verdict_bg = VERDICT_COLORS.get(verdict, CLR_YELLOW) if label == "Verdict" else bg
        fg_verdict = CLR_WHITE if label == "Verdict" else CLR_WHITE

        _header_cell(ws1, i, 1, label, bg=CLR_HEADER)
        cell = _data_cell(ws1, i, 2, value, bg=verdict_bg if label == "Verdict" else bg)
        if label == "Verdict":
            cell.font = Font(bold=True, color=CLR_WHITE, size=12, name="Courier New")
            cell.alignment = Alignment(horizontal="center", vertical="center")

    # ══════════════════════════════════════════════════════════════════════
    # SHEET 2 — STACK COMPARISON
    # ══════════════════════════════════════════════════════════════════════
    ws2 = wb.create_sheet("Stack Comparison")

    col_widths = [22, 16, 14, 16, 16, 14, 12, 40]
    for i, w in enumerate(col_widths, 1):
        ws2.column_dimensions[get_column_letter(i)].width = w

    headers = [
        "Stack", "Monthly Cost", "Setup Cost", "Annual Cost",
        "Performance", "Longevity", "Recommended", "Notes"
    ]
    ws2.row_dimensions[1].height = 30
    for col, h in enumerate(headers, 1):
        _header_cell(ws2, 1, col, h)

    for row_idx, stack in enumerate(stacks, start=2):
        ws2.row_dimensions[row_idx].height = 28
        bg = CLR_LIGHT_BG if row_idx % 2 == 0 else CLR_WHITE
        is_rec = stack.get("recommended", False)
        row_bg = "D5F5E3" if is_rec else bg  # light green for recommended

        _data_cell(ws2, row_idx, 1, stack.get("name", ""),          bg=row_bg, bold=is_rec)
        _data_cell(ws2, row_idx, 2, f"${stack.get('monthly_cost_usd', 0):.2f}", bg=row_bg, align="center")
        _data_cell(ws2, row_idx, 3, f"${stack.get('setup_cost_usd', 0):.2f}",   bg=row_bg, align="center")
        _data_cell(ws2, row_idx, 4, f"${stack.get('annual_cost_usd', 0):.2f}",  bg=row_bg, align="center")
        _data_cell(ws2, row_idx, 5, f"{stack.get('performance_score', 0)}/10",  bg=row_bg, align="center")
        _data_cell(ws2, row_idx, 6, f"{stack.get('longevity_score', 0)}/10",    bg=row_bg, align="center")
        _data_cell(ws2, row_idx, 7, "✅ YES" if is_rec else "—",                bg=row_bg, align="center")
        _data_cell(ws2, row_idx, 8, stack.get("notes", ""),                     bg=row_bg)

    # ══════════════════════════════════════════════════════════════════════
    # SHEET 3 — BUDGET
    # ══════════════════════════════════════════════════════════════════════
    ws3 = wb.create_sheet("Budget")
    ws3.column_dimensions["A"].width = 30
    ws3.column_dimensions["B"].width = 20

    _header_cell(ws3, 1, 1, "BUDGET BREAKDOWN", bg=CLR_ACCENT, size=13)
    ws3.merge_cells("A1:B1")

    budget_rows = [
        ("Company Balance",       "$5.00"),
        ("Operating Budget",      "$3.00"),
        ("Ben's No-Go Threshold", "> $1.00 per project"),
        ("This Session Cost",     f"~${api_cost_this_session_usd:.4f}"),
        ("", ""),
        ("RECOMMENDED STACK", ""),
    ]

    rec_stack = next((s for s in stacks if s.get("recommended")), stacks[0] if stacks else {})
    if rec_stack:
        budget_rows += [
            ("Stack Name",    rec_stack.get("name", "N/A")),
            ("Monthly Cost",  f"${rec_stack.get('monthly_cost_usd', 0):.2f}"),
            ("Setup Cost",    f"${rec_stack.get('setup_cost_usd', 0):.2f}"),
            ("Annual Cost",   f"${rec_stack.get('annual_cost_usd', 0):.2f}"),
            ("Year 1 Total",  f"${rec_stack.get('annual_cost_usd', 0) + rec_stack.get('setup_cost_usd', 0):.2f}"),
        ]

    for i, (label, value) in enumerate(budget_rows, start=2):
        ws3.row_dimensions[i].height = 26
        bg = CLR_MID_BG if i % 2 == 0 else CLR_LIGHT_BG
        if label == "RECOMMENDED STACK":
            _header_cell(ws3, i, 1, label, bg=CLR_GREEN)
            _header_cell(ws3, i, 2, "",    bg=CLR_GREEN)
        else:
            _header_cell(ws3, i, 1, label, bg=CLR_HEADER)
            _data_cell(ws3, i, 2, value, bg=bg, align="center")

    safe_name = project_name.lower().replace(" ", "_")
    out_path  = os.path.abspath(os.path.join(OUTPUT_DIR, f"{safe_name}_report.xlsx"))
    wb.save(out_path)

    return out_path
