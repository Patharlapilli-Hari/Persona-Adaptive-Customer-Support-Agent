import os
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

def generate_password_reset_pdf():
    pdf_dir = "data"
    os.makedirs(pdf_dir, exist_ok=True)
    pdf_path = os.path.join(pdf_dir, "password_reset_guide.pdf")

    print(f"Generating PDF at {pdf_path}...")
    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=letter,
        rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40
    )

    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        textColor=colors.HexColor('#1E293B'),
        spaceAfter=15
    )
    
    h2_style = ParagraphStyle(
        'DocSubTitle',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=14,
        leading=18,
        textColor=colors.HexColor('#0F766E'),
        spaceBefore=12,
        spaceAfter=8
    )

    body_style = ParagraphStyle(
        'DocBody',
        parent=styles['BodyText'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#334155'),
        spaceAfter=10
    )

    story = []

    # Title
    story.append(Paragraph("Account Security: Password Reset Guide", title_style))
    story.append(Spacer(1, 10))

    # Introduction
    story.append(Paragraph(
        "This guide outlines the self-service steps required to reset your account password and restore system access.",
        body_style
    ))
    story.append(Spacer(1, 5))

    # Section 1: Standard Password Reset Steps
    story.append(Paragraph("Standard Password Reset Process", h2_style))
    story.append(Paragraph(
        "1. Open the login portal and click the 'Forgot Password' link situated below the credentials input boxes.<br/>"
        "2. Provide your registered email address in the input prompt and select 'Submit Reset Request'.<br/>"
        "3. An automated security token email containing a unique validation link will be dispatched to your inbox within 2 minutes.<br/>"
        "4. Click on the token link. Note that this validation URL remains active for exactly 15 minutes.<br/>"
        "5. Enter and confirm your new password, then click 'Update Password'.",
        body_style
    ))

    # Section 2: Complexity Requirements
    story.append(Paragraph("Password Complexity Requirements", h2_style))
    story.append(Paragraph(
        "To satisfy system security protocols, your new password must comply with the following policies:<br/>"
        "- Minimum length: 12 characters.<br/>"
        "- Must contain at least one uppercase letter (A-Z).<br/>"
        "- Must contain at least one lowercase letter (a-z).<br/>"
        "- Must contain at least one numerical digit (0-9).<br/>"
        "- Must contain at least one special symbol (e.g., !, @, #, $, %, ^, *).",
        body_style
    ))

    # Section 3: Troubleshooting Email Delivery
    story.append(Paragraph("Troubleshooting Email Dispatch Issues", h2_style))
    story.append(Paragraph(
        "If you do not receive the recovery email:<br/>"
        "- Check your 'Spam', 'Junk', or 'Promotions' filters.<br/>"
        "- Confirm that your email server allows traffic from 'noreply@adsparkx.com'.<br/>"
        "- Corporate Firewalls: Contact your IT administrator to whitelist our outgoing mail servers.",
        body_style
    ))

    doc.build(story)
    print("PDF generation completed successfully.")

if __name__ == "__main__":
    generate_password_reset_pdf()
