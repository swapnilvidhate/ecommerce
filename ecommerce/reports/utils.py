import io
from datetime import datetime

from django.http import HttpResponse
from django.template.loader import get_template
from django.utils import timezone


def to_date(value):
    """
    Parse YYYY-MM-DD from GET params into a date object.
    Returns None for invalid/empty values.
    """
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None


def render_to_pdf_response(template_name, context, filename="report.pdf"):
    """
    Render a Django template to PDF using xhtml2pdf.
    """
    try:
        from xhtml2pdf import pisa
    except ImportError:
        raise ImportError("xhtml2pdf is not installed. Add it to requirements.txt and install dependencies.")

    template = get_template(template_name)
    html = template.render(context)

    result = io.BytesIO()
    pdf = pisa.CreatePDF(io.BytesIO(html.encode("utf-8")), dest=result, encoding="utf-8")
    if pdf.err:
        return HttpResponse("Error generating PDF", status=500)

    response = HttpResponse(result.getvalue(), content_type="application/pdf")
    response["Content-Disposition"] = 'attachment; filename="{}"'.format(filename)
    return response


def export_xlsx(sheet_title, headers, rows, filename="report.xlsx"):
    """
    Create a simple XLSX with header styling using openpyxl.
    """
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, Alignment, PatternFill
    except ImportError:
        raise ImportError("openpyxl is not installed. Add it to requirements.txt and install dependencies.")

    wb = Workbook()
    ws = wb.active
    ws.title = (sheet_title or "Report")[:31]

    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill("solid", fgColor="111111")
    header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    ws.append(list(headers))
    for col_idx, _h in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_idx)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment

    for r in rows:
        ws.append(list(r))

    # Auto-size columns (best-effort)
    for col in ws.columns:
        max_len = 0
        col_letter = col[0].column_letter
        for cell in col:
            if cell.value is None:
                continue
            max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = min(60, max(12, max_len + 2))

    out = io.BytesIO()
    wb.save(out)
    out.seek(0)

    response = HttpResponse(
        out.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = 'attachment; filename="{}"'.format(filename)
    return response

