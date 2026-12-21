import io
import uuid
from datetime import date
from pathlib import Path
import qrcode
from reportlab.lib import colors
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

BASE_DIR = Path(__file__).resolve().parent
TEMPLATE_PATH = BASE_DIR / "static" / "images" / "cert-template.png"
SEAL_ALPHA_PATH = BASE_DIR / "static" / "images" / "cert-seal-alpha.png"
SEAL_FALLBACK_PATH = BASE_DIR / "static" / "images" / "cert-seal.png"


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
    """Draw a certificate PDF over cert-template.png keeping its exact 3:2 aspect ratio."""
    # Exact 3:2 landscape ratio matching cert-template.png (2496 x 1664) so it never stretches
    width = 842.0
    height = width * (1664.0 / 2496.0)
    pdf = canvas.Canvas(str(output_path), pagesize=(width, height))

    if TEMPLATE_PATH.exists():
        pdf.drawImage(
            ImageReader(str(TEMPLATE_PATH)),
            0,
            0,
            width=width,
            height=height,
            preserveAspectRatio=True,
            mask="auto",
        )
    else:
        # Fallback border if template image is removed
        pdf.setStrokeColor(colors.HexColor("#0F1B4C"))
        pdf.setLineWidth(4)
        pdf.rect(24, 24, width - 48, height - 48)

    navy = colors.HexColor("#0F1B4C")
    ink = colors.HexColor("#1E293B")
    muted = colors.HexColor("#475569")

    # Top blank slot (below upper divider): college name + certificate title
    pdf.setFillColor(navy)
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawCentredString(width / 2, height * 0.768, college_name.upper())

    pdf.setFillColor(muted)
    pdf.setFont("Helvetica", 9.5)
    pdf.drawCentredString(width / 2, height * 0.742, "Department of Computer Science & Engineering")

    pdf.setFillColor(ink)
    pdf.setFont("Helvetica-Bold", 24)
    pdf.drawCentredString(width / 2, height * 0.697, "Certificate of Participation")

    # Middle blank slot: recipient line + student name
    pdf.setFillColor(muted)
    pdf.setFont("Helvetica", 12)
    pdf.drawCentredString(width / 2, height * 0.592, "This is to certify that")

    name_font_size = 28 if len(student_name) <= 24 else 22
    pdf.setFillColor(navy)
    pdf.setFont("Helvetica-Bold", name_font_size)
    pdf.drawCentredString(width / 2, height * 0.528, student_name)

    # Event details slot (between divider 3 and divider 4)
    pdf.setFillColor(muted)
    pdf.setFont("Helvetica", 11)
    pdf.drawCentredString(width / 2, height * 0.417, "has successfully participated in")

    event_font_size = 18 if len(event_title) <= 34 else 14
    pdf.setFillColor(navy)
    pdf.setFont("Helvetica-Bold", event_font_size)
    pdf.drawCentredString(width / 2, height * 0.382, event_title)

    pdf.setFillColor(ink)
    pdf.setFont("Helvetica", 10.5)
    pdf.drawCentredString(width / 2, height * 0.304, f"held on {event_date}")

    # Signatures aligned under the template's bottom-left and bottom-right lines
    pdf.setFillColor(ink)
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawCentredString(width * 0.275, height * 0.172, "Event Coordinator")
    pdf.drawCentredString(width * 0.725, height * 0.172, "Head of Department, CSE")

    pdf.setFillColor(muted)
    pdf.setFont("Helvetica", 8.5)
    pdf.drawCentredString(width * 0.275, height * 0.150, college_name)
    pdf.drawCentredString(width * 0.725, height * 0.150, college_name)

    # Seal placed centered over the bottom-center circle
    seal_path = SEAL_ALPHA_PATH if SEAL_ALPHA_PATH.exists() else SEAL_FALLBACK_PATH
    if seal_path.exists():
        seal_w = 88
        seal_h = seal_w * (721.0 / 600.0) if seal_path == SEAL_ALPHA_PATH else seal_w
        seal_x = (width / 2) - (seal_w / 2)
        seal_y = (height * 0.197) - (seal_h / 2)
        pdf.drawImage(
            ImageReader(str(seal_path)),
            seal_x,
            seal_y,
            width=seal_w,
            height=seal_h,
            preserveAspectRatio=True,
            mask="auto",
        )

    # Certificate ID & issue date (cleanly centered below left signature, clear of corner lines)
    pdf.setFillColor(muted)
    pdf.setFont("Helvetica-Bold", 8)
    pdf.drawCentredString(width * 0.275, height * 0.114, f"ID: {cert_code}")
    pdf.setFont("Helvetica", 7.5)
    pdf.drawCentredString(width * 0.275, height * 0.095, f"Issued: {date.today().isoformat()}")

    # Verification QR code (bottom-right, lifted clear of corner trace lines)
    qr = qrcode.QRCode(box_size=4, border=2)
    qr.add_data(verify_url)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="black", back_color="white")

    qr_buffer = io.BytesIO()
    qr_img.save(qr_buffer, format="PNG")
    qr_buffer.seek(0)

    qr_size = 56
    qr_x = width * 0.848
    qr_y = height * 0.130
    pdf.drawImage(ImageReader(qr_buffer), qr_x, qr_y, width=qr_size, height=qr_size)
    pdf.setFillColor(muted)
    pdf.setFont("Helvetica", 6.5)
    pdf.drawCentredString(qr_x + qr_size / 2, qr_y - 9, "Scan to verify")

    pdf.showPage()
    pdf.save()
