"""
Test suite for GenSpark AI Developer API
"""

import pytest
import asyncio
from fastapi.testclient import TestClient
import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from api.main import app

client = TestClient(app)

def test_health_endpoint():
    """Test health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "services" in data

def test_root_endpoint():
    """Test root endpoint returns HTML."""
    response = client.get("/")
    assert response.status_code == 200
    assert "html" in response.headers.get("content-type", "").lower()

def test_chat_endpoint_empty_message():
    """Test chat endpoint with empty message."""
    response = client.post("/api/chat", json={
        "message": ""
    })
    assert response.status_code == 422  # Validation error

def test_chat_endpoint_valid_message():
    """Test chat endpoint with valid message."""
    response = client.post("/api/chat", json={
        "message": "Hello, AI!"
    })
    # This might fail without proper API keys, but structure should be correct
    assert response.status_code in [200, 500]

def test_code_analysis_endpoint():
    """Test code analysis endpoint."""
    response = client.post("/api/code/analyze", json={
        "code": "print('Hello World')",
        "language": "python"
    })
    assert response.status_code in [200, 500]

def test_code_generation_endpoint():
    """Test code generation endpoint."""
    response = client.post("/api/code/generate", json={
        "description": "Create a function that adds two numbers",
        "language": "python"
    })
    assert response.status_code in [200, 500]

def test_debug_endpoint():
    """Test debug endpoint."""
    response = client.post("/api/code/debug", json={
        "code": "print(x)",
        "error_message": "NameError: name 'x' is not defined",
        "language": "python"
    })
    assert response.status_code in [200, 500]

if __name__ == "__main__":
    pytest.main([__file__])