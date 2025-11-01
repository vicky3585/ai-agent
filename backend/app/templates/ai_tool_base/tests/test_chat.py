
import pytest
from httpx import AsyncClient
from main import app

@pytest.mark.asyncio
async def test_health_endpoint():
    """Test health check endpoint"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"

@pytest.mark.asyncio
async def test_list_models():
    """Test listing available models"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/models")
        assert response.status_code == 200
        data = response.json()
        assert "openai" in data
        assert "local" in data
        assert isinstance(data["openai"], list)

@pytest.mark.asyncio
async def test_models_status():
    """Test checking model status"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/models/status")
        assert response.status_code == 200
        data = response.json()
        assert "openai" in data
        assert "local" in data
        assert isinstance(data["openai"], bool)

@pytest.mark.asyncio
async def test_chat_invalid_model():
    """Test chat with invalid model"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/api/chat",
            json={
                "message": "Hello",
                "model": "invalid-model"
            }
        )
        assert response.status_code == 400

@pytest.mark.asyncio
async def test_chat_missing_message():
    """Test chat with missing message"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/api/chat",
            json={
                "model": "gpt-3.5-turbo"
            }
        )
        assert response.status_code == 422  # Validation error
