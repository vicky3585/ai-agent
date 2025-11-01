
import os
from io import BytesIO
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_RIGHT, TA_CENTER

def generate_invoice_pdf(invoice, customer):
    """Generate PDF for invoice"""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    elements = []
    styles = getSampleStyleSheet()
    
    # Company header
    company_name = os.getenv("PDF_COMPANY_NAME", "Your Company")
    company_address = os.getenv("PDF_COMPANY_ADDRESS", "123 Business St")
    company_email = os.getenv("PDF_COMPANY_EMAIL", "info@company.com")
    company_phone = os.getenv("PDF_COMPANY_PHONE", "+1 555-0000")
    
    # Title
    title_style = ParagraphStyle(
        'Title',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#1a1a1a'),
        spaceAfter=30
    )
    elements.append(Paragraph("INVOICE", title_style))
    elements.append(Spacer(1, 0.2*inch))
    
    # Company info
    company_data = [
        [company_name],
        [company_address],
        [company_email],
        [company_phone]
    ]
    company_table = Table(company_data, colWidths=[6*inch])
    elements.append(company_table)
    elements.append(Spacer(1, 0.3*inch))
    
    # Invoice details
    invoice_data = [
        ["Invoice Number:", invoice.invoice_number],
        ["Issue Date:", str(invoice.issue_date)],
        ["Due Date:", str(invoice.due_date)],
        ["Status:", invoice.status.upper()]
    ]
    invoice_table = Table(invoice_data, colWidths=[2*inch, 3*inch])
    invoice_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    elements.append(invoice_table)
    elements.append(Spacer(1, 0.3*inch))
    
    # Customer info
    if customer:
        elements.append(Paragraph("<b>Bill To:</b>", styles['Normal']))
        customer_data = [
            [customer.get('name', 'N/A')],
            [customer.get('company', 'N/A')],
            [customer.get('email', 'N/A')],
            [customer.get('phone', 'N/A')],
        ]
        customer_table = Table(customer_data, colWidths=[6*inch])
        elements.append(customer_table)
        elements.append(Spacer(1, 0.3*inch))
    
    # Items table
    items_data = [["Description", "Quantity", "Rate", "Amount"]]
    if invoice.items:
        for item in invoice.items:
            items_data.append([
                item.get('description', ''),
                str(item.get('quantity', 0)),
                f"${item.get('rate', 0):.2f}",
                f"${item.get('amount', 0):.2f}"
            ])
    
    items_table = Table(items_data, colWidths=[3*inch, 1*inch, 1*inch, 1*inch])
    items_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4a90e2')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    elements.append(items_table)
    elements.append(Spacer(1, 0.3*inch))
    
    # Totals
    totals_data = [
        ["Subtotal:", f"${float(invoice.amount):.2f}"],
        ["Tax:", f"${float(invoice.tax):.2f}"],
        ["Total:", f"${float(invoice.total):.2f}"]
    ]
    totals_table = Table(totals_data, colWidths=[4*inch, 2*inch])
    totals_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'RIGHT'),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, -1), (-1, -1), 14),
        ('LINEABOVE', (0, -1), (-1, -1), 2, colors.black),
        ('TOPPADDING', (0, -1), (-1, -1), 12),
    ]))
    elements.append(totals_table)
    
    # Notes
    if invoice.notes:
        elements.append(Spacer(1, 0.3*inch))
        elements.append(Paragraph(f"<b>Notes:</b> {invoice.notes}", styles['Normal']))
    
    # Build PDF
    doc.build(elements)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
