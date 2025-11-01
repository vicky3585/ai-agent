
import pytest
from httpx import AsyncClient
from main import app

@pytest.mark.asyncio
async def test_list_customers():
    """Test listing customers"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Login first
        login_response = await client.post(
            "/api/auth/login",
            data={"username": "admin@crm.com", "password": "admin123"}
        )
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]
        
        # List customers
        response = await client.get(
            "/api/customers",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        assert isinstance(response.json(), list)

@pytest.mark.asyncio
async def test_create_customer():
    """Test creating a customer"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Login
        login_response = await client.post(
            "/api/auth/login",
            data={"username": "admin@crm.com", "password": "admin123"}
        )
        token = login_response.json()["access_token"]
        
        # Create customer
        customer_data = {
            "name": "Test Customer",
            "email": "test@example.com",
            "phone": "555-0000",
            "company": "Test Corp"
        }
        response = await client.post(
            "/api/customers",
            json=customer_data,
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == customer_data["name"]
        assert data["email"] == customer_data["email"]

@pytest.mark.asyncio
async def test_unauthorized_access():
    """Test accessing customers without authentication"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/customers")
        assert response.status_code == 401
