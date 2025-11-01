
import pytest
from httpx import AsyncClient
from datetime import date, timedelta
from main import app

@pytest.mark.asyncio
async def test_list_invoices():
    """Test listing invoices"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Login
        login_response = await client.post(
            "/api/auth/login",
            data={"username": "admin@crm.com", "password": "admin123"}
        )
        token = login_response.json()["access_token"]
        
        # List invoices
        response = await client.get(
            "/api/invoices",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        assert isinstance(response.json(), list)

@pytest.mark.asyncio
async def test_create_invoice():
    """Test creating an invoice"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Login
        login_response = await client.post(
            "/api/auth/login",
            data={"username": "admin@crm.com", "password": "admin123"}
        )
        token = login_response.json()["access_token"]
        
        # Create customer first
        customer_response = await client.post(
            "/api/customers",
            json={
                "name": "Invoice Test Customer",
                "email": "invoice@example.com"
            },
            headers={"Authorization": f"Bearer {token}"}
        )
        customer_id = customer_response.json()["id"]
        
        # Create invoice
        invoice_data = {
            "customer_id": customer_id,
            "amount": 1000.00,
            "tax": 100.00,
            "issue_date": str(date.today()),
            "due_date": str(date.today() + timedelta(days=30)),
            "status": "pending",
            "items": [
                {"description": "Service 1", "quantity": 1, "rate": 1000.00, "amount": 1000.00}
            ]
        }
        response = await client.post(
            "/api/invoices",
            json=invoice_data,
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 201
        data = response.json()
        assert "invoice_number" in data
        assert float(data["total"]) == 1100.00
