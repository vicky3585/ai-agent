
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from uuid import UUID
from datetime import datetime, date
from decimal import Decimal

class InvoiceBase(BaseModel):
    customer_id: UUID
    amount: Decimal
    tax: Decimal
    status: str = "pending"  # pending, paid, cancelled
    issue_date: date
    due_date: date
    items: Optional[List[Dict[str, Any]]] = []
    notes: Optional[str] = None

class InvoiceCreate(InvoiceBase):
    pass

class InvoiceUpdate(BaseModel):
    amount: Optional[Decimal] = None
    tax: Optional[Decimal] = None
    status: Optional[str] = None
    due_date: Optional[date] = None
    items: Optional[List[Dict[str, Any]]] = None
    notes: Optional[str] = None

class Invoice(InvoiceBase):
    id: UUID
    invoice_number: str
    total: Decimal
    created_at: datetime

    class Config:
        from_attributes = True
