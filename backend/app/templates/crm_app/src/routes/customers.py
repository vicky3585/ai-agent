
from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
from uuid import UUID, uuid4
from datetime import datetime

from src.models.customer import Customer, CustomerCreate, CustomerUpdate
from src.routes.auth import get_current_user
from src.utils.database import get_db_connection

router = APIRouter()

@router.get("", response_model=List[Customer])
async def list_customers(current_user: dict = Depends(get_current_user)):
    """Get all customers"""
    async with get_db_connection() as conn:
        async with conn.cursor() as cur:
            await cur.execute("SELECT * FROM customers ORDER BY created_at DESC")
            rows = await cur.fetchall()
            return [Customer(**dict(row)) for row in rows]

@router.get("/{customer_id}", response_model=Customer)
async def get_customer(customer_id: UUID, current_user: dict = Depends(get_current_user)):
    """Get customer by ID"""
    async with get_db_connection() as conn:
        async with conn.cursor() as cur:
            await cur.execute("SELECT * FROM customers WHERE id = %s", (str(customer_id),))
            row = await cur.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Customer not found")
            return Customer(**dict(row))

@router.post("", response_model=Customer, status_code=status.HTTP_201_CREATED)
async def create_customer(customer: CustomerCreate, current_user: dict = Depends(get_current_user)):
    """Create new customer"""
    async with get_db_connection() as conn:
        async with conn.cursor() as cur:
            customer_id = str(uuid4())
            now = datetime.utcnow()
            
            await cur.execute(
                """
                INSERT INTO customers (id, name, email, phone, company, address, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING *
                """,
                (customer_id, customer.name, customer.email, customer.phone, 
                 customer.company, customer.address, now, now)
            )
            row = await cur.fetchone()
            await conn.commit()
            return Customer(**dict(row))

@router.put("/{customer_id}", response_model=Customer)
async def update_customer(
    customer_id: UUID, 
    customer: CustomerUpdate, 
    current_user: dict = Depends(get_current_user)
):
    """Update customer"""
    async with get_db_connection() as conn:
        async with conn.cursor() as cur:
            update_data = customer.model_dump(exclude_unset=True)
            if not update_data:
                raise HTTPException(status_code=400, detail="No fields to update")
            
            set_clause = ", ".join([f"{k} = %s" for k in update_data.keys()])
            values = list(update_data.values()) + [datetime.utcnow(), str(customer_id)]
            
            await cur.execute(
                f"UPDATE customers SET {set_clause}, updated_at = %s WHERE id = %s RETURNING *",
                values
            )
            row = await cur.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Customer not found")
            await conn.commit()
            return Customer(**dict(row))

@router.delete("/{customer_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_customer(customer_id: UUID, current_user: dict = Depends(get_current_user)):
    """Delete customer"""
    async with get_db_connection() as conn:
        async with conn.cursor() as cur:
            await cur.execute("DELETE FROM customers WHERE id = %s", (str(customer_id),))
            if cur.rowcount == 0:
                raise HTTPException(status_code=404, detail="Customer not found")
            await conn.commit()
