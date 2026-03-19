"""Write extracted invoice data to Excel."""
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side


HEADERS = ["国家", "日期", "货币", "金额", "发票编号", "发票日期段", "文件名"]
HEADER_FILL = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)
THIN_BORDER = Border(
    left=Side(style="thin"),
    right=Side(style="thin"),
    top=Side(style="thin"),
    bottom=Side(style="thin"),
)


def write_to_excel(results: list[dict], output_path: str):
    results = sorted(results, key=lambda r: (r.get("country") or "", r.get("date") or ""))

    wb = Workbook()
    ws = wb.active
    ws.title = "发票汇总"

    for col, header in enumerate(HEADERS, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center")
        cell.border = THIN_BORDER

    for row_idx, result in enumerate(results, 2):
        values = [
            result.get("country", ""),
            result.get("date", ""),
            result.get("currency", ""),
            result.get("amount", ""),
            result.get("invoice_no", ""),
            result.get("invoice_period", ""),
            result.get("filename", ""),
        ]
        for col, value in enumerate(values, 1):
            cell = ws.cell(row=row_idx, column=col, value=value)
            cell.border = THIN_BORDER
            cell.alignment = Alignment(horizontal="center")

    for col in ws.columns:
        max_len = 0
        col_letter = col[0].column_letter
        for cell in col:
            if cell.value:
                max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

    wb.save(output_path)
