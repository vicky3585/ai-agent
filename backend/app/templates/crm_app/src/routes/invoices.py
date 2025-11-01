
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from typing import List
from uuid import UUID, uuid4
from datetime import datetime, date

from src.models.invoice import Invoice, InvoiceCreate, InvoiceUpdate
from src.routes.auth import get_current_user
from src.utils.database import get_db_connection
from src.services.pdf_generator import generate_invoice_pdf

router = APIRouter()

@router.get("", response_model=List[Invoice])
async def list_invoices(current_user: dict = Depends(get_current_user)):
    """Get all invoices"""
    async with get_db_connection() as conn:
        async with conn.cursor() as cur:
            await cur.execute("SELECT * FROM invoices ORDER BY created_at DESC")
            rows = await cur.fetchall()
            return [Invoice(**dict(row)) for row in rows]

@router.get("/{invoice_id}", response_model=Invoice)
async def get_invoice(invoice_id: UUID, current_user: dict = Depends(get_current_user)):
    """Get invoice by ID"""
    async with get_db_connection() as conn:
        async with conn.cursor() as cur:
            await cur.execute("SELECT * FROM invoices WHERE id = %s", (str(invoice_id),))
            row = await cur.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Invoice not found")
            return Invoice(**dict(row))

@router.post("", response_model=Invoice, status_code=status.HTTP_201_CREATED)
async def create_invoice(invoice: InvoiceCreate, current_user: dict = Depends(get_current_user)):
    """Create new invoice"""
    async with get_db_connection() as conn:
        async with conn.cursor() as cur:
            invoice_id = str(uuid4())
            invoice_number = f"INV-{datetime.now().strftime('%Y%m%d')}-{uuid4().hex[:6].upper()}"
            now = datetime.utcnow()
            
            # Calculate totals
            total = invoice.amount + invoice.tax
            
            await cur.execute(
                """
                INSERT INTO invoices (
                    id, invoice_number, customer_id, amount, tax, total, 
                    status, issue_date, due_date, items, notes, created_at
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING *
                """,
                (invoice_id, invoice_number, str(invoice.customer_id), invoice.amount, 
                 invoice.tax, total, invoice.status, invoice.issue_date, invoice.due_date,
                 invoice.items, invoice.notes, now)
            )
            row = await cur.fetchone()
            await conn.commit()
            return Invoice(**dict(row))

@router.get("/{invoice_id}/pdf")
async def get_invoice_pdf(invoice_id: UUID, current_user: dict = Depends(get_current_user)):
    """Generate PDF for invoice"""
    async with get_db_connection() as conn:
        async with conn.cursor() as cur:
            # Get invoice
            await cur.execute("SELECT * FROM invoices WHERE id = %s", (str(invoice_id),))
            invoice_row = await cur.fetchone()
            if not invoice_row:
                raise HTTPException(status_code=404, detail="Invoice not found")
            
            invoice = Invoice(**dict(invoice_row))
            
            # Get customer
            await cur.execute("SELECT * FROM customers WHERE id = %s", (str(invoice.customer_id),))
            customer_row = await cur.fetchone()
            customer = dict(customer_row) if customer_row else None
            
            # Generate PDF
            pdf_bytes = generate_invoice_pdf(invoice, customer)
            
            return Response(
                content=pdf_bytes,
                media_type="application/pdf",
                headers={
                    "Content-Disposition": f"attachment; filename=invoice_{invoice.invoice_number}.pdf"
                }
            )
