import io
import uuid
from datetime import date
import qrcode
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas


def generate_cert_code(event_date):
    """Create a unique certificate ID like UPTTI-2026-A1B2C3D4."""
    year = event_date[:4] if event_date and len(event_date) >= 4 else str(date.today().year)
    token = uuid.uuid4().hex[:8].upper()
    return f"UPTTI-{year}-{token}"


def build_certificate_pdf(
    output_path,
    college_name,
    student_name,
    event_title,
    event_date,
    cert_code,
    verify_url,
):
    """Draw a landscape A4 certificate PDF with a verification QR code."""
    width, height = landscape(A4)
    pdf = canvas.Canvas(str(output_path), pagesize=(width, height))

    # Outer and inner border
    pdf.setStrokeColor(colors.HexColor("#1f3a5f"))
    pdf.setLineWidth(4)
    pdf.rect(28, 28, width - 56, height - 56)
    pdf.setLineWidth(1)
    pdf.rect(38, 38, width - 76, height - 76)

    # College name and heading
    pdf.setFillColor(colors.HexColor("#1f3a5f"))
    pdf.setFont("Helvetica-Bold", 24)
    pdf.drawCentredString(width / 2, height - 105, college_name)

    pdf.setFillColor(colors.HexColor("#333333"))
    pdf.setFont("Helvetica-Bold", 34)
    pdf.drawCentredString(width / 2, height - 165, "Certificate of Participation")

    # Main certificate text
    pdf.setFont("Helvetica", 15)
    pdf.drawCentredString(width / 2, height - 220, "This is to certify that")

    pdf.setFillColor(colors.HexColor("#1f3a5f"))
    pdf.setFont("Helvetica-Bold", 28)
    pdf.drawCentredString(width / 2, height - 268, student_name)

    pdf.setFillColor(colors.HexColor("#333333"))
    pdf.setFont("Helvetica", 15)
    pdf.drawCentredString(width / 2, height - 315, "has successfully participated in")

    pdf.setFont("Helvetica-Bold", 22)
    pdf.drawCentredString(width / 2, height - 355, event_title)

    pdf.setFont("Helvetica", 14)
    pdf.drawCentredString(width / 2, height - 392, f"held on {event_date}")

    # Certificate ID on bottom-left
    pdf.setFont("Helvetica", 11)
    pdf.setFillColor(colors.HexColor("#444444"))
    pdf.drawString(68, 95, f"Certificate ID: {cert_code}")
    pdf.drawString(68, 76, f"Issued on: {date.today().isoformat()}")

    # Verification QR code on bottom-right
    qr = qrcode.QRCode(box_size=4, border=2)
    qr.add_data(verify_url)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="black", back_color="white")

    qr_buffer = io.BytesIO()
    qr_img.save(qr_buffer, format="PNG")
    qr_buffer.seek(0)

    qr_size = 95
    qr_x = width - 68 - qr_size
    qr_y = 68
    pdf.drawImage(ImageReader(qr_buffer), qr_x, qr_y, width=qr_size, height=qr_size)
    pdf.setFont("Helvetica", 9)
    pdf.drawCentredString(qr_x + qr_size / 2, qr_y - 12, "Scan to verify")

    pdf.showPage()
    pdf.save()
