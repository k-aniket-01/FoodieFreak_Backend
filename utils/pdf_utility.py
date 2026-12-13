
from io import BytesIO

from django.http import HttpResponse
from django.template.loader import render_to_string
from xhtml2pdf import pisa


def generate_pdf_response(
    template_name: str,
    data: dict,
    filename: str
) -> HttpResponse:
    """
    Generate a PDF from a Django HTML template using xhtml2pdf.
    """

    html_content = render_to_string(
        f"reports/{template_name}",
        data
    )

    pdf_buffer = BytesIO()

    pdf_status = pisa.CreatePDF(
        src=html_content,
        dest=pdf_buffer,
        encoding="utf-8"
    )

    if pdf_status.err:
        raise RuntimeError("Failed to generate PDF report.")

    response = HttpResponse(
        pdf_buffer.getvalue(),
        content_type="application/pdf"
    )

    response["Content-Disposition"] = (
        f'attachment; filename="{filename}"'
    )

    return response
