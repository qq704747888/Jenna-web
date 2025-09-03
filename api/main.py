"""
GenSpark AI Developer - Main API Server
=======================================

FastAPI-based REST API server for the GenSpark AI Developer platform.
Provides endpoints for AI chat, code analysis, and development tools.
"""

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Union
import json
import logging
import asyncio
import uuid
from datetime import datetime
import os
import sys

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from ai.services.chat_service import ChatService, CodeAnalysisService
from websockets.connection_manager import ConnectionManager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="GenSpark AI Developer API",
    description="Advanced AI-powered development environment API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Gzip compression
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Security
security = HTTPBearer(auto_error=False)

# Initialize services
config = {
    "openai_api_key": os.getenv("OPENAI_API_KEY"),
    "anthropic_api_key": os.getenv("ANTHROPIC_API_KEY"),
}

chat_service = ChatService(config)
code_service = CodeAnalysisService(chat_service)
websocket_manager = ConnectionManager()

# Pydantic models
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=10000)
    model: str = Field(default="gpt-4", description="AI model to use")
    stream: bool = Field(default=False, description="Enable streaming response")
    context: Optional[Dict] = Field(default=None, description="Additional context")

class ChatResponse(BaseModel):
    response: str
    model: str
    timestamp: datetime
    user_id: str

class CodeAnalysisRequest(BaseModel):
    code: str = Field(..., min_length=1)
    language: str = Field(default="python")

class CodeGenerationRequest(BaseModel):
    description: str = Field(..., min_length=1, max_length=5000)
    language: str = Field(default="python")

class DebugRequest(BaseModel):
    code: str = Field(..., min_length=1)
    error_message: str = Field(..., min_length=1)
    language: str = Field(default="python")

class HealthResponse(BaseModel):
    status: str
    timestamp: datetime
    services: Dict[str, str]

# Utility functions
def get_user_id(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)) -> str:
    """Get user ID from token or generate anonymous ID."""
    if credentials:
        # In production, decode JWT token to get user ID
        return "authenticated_user"
    return f"anonymous_{uuid.uuid4().hex[:8]}"

# API Routes

@app.get("/", response_class=HTMLResponse)
async def read_root():
    """Serve main application page."""
    try:
        with open("/home/user/webapp/index.html", "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    except FileNotFoundError:
        return HTMLResponse("<h1>GenSpark AI Developer</h1><p>Welcome to the API server!</p>")

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(
        status="healthy",
        timestamp=datetime.now(),
        services={
            "chat_service": "active",
            "code_service": "active",
            "websocket": "active"
        }
    )

@app.post("/api/chat", response_model=ChatResponse)
async def chat_endpoint(
    request: ChatRequest,
    user_id: str = Depends(get_user_id)
):
    """
    Send message to AI chat service.
    
    - **message**: User message to send to AI
    - **model**: AI model to use (gpt-4, gpt-3.5-turbo, claude-2, etc.)
    - **stream**: Enable streaming response (WebSocket recommended for streaming)
    - **context**: Additional context for the conversation
    """
    try:
        if request.stream:
            # For streaming, recommend using WebSocket endpoint
            return JSONResponse(
                content={"error": "Streaming not supported in REST API. Use WebSocket endpoint."},
                status_code=400
            )
        
        response = await chat_service.generate_response(
            message=request.message,
            user_id=user_id,
            model=request.model,
            stream=False,
            context=request.context
        )
        
        return ChatResponse(
            response=response,
            model=request.model,
            timestamp=datetime.now(),
            user_id=user_id
        )
        
    except Exception as e:
        logger.error(f"Chat endpoint error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/code/analyze")
async def analyze_code_endpoint(
    request: CodeAnalysisRequest,
    user_id: str = Depends(get_user_id)
):
    """
    Analyze code for quality, issues, and improvements.
    
    - **code**: Source code to analyze
    - **language**: Programming language of the code
    """
    try:
        analysis = await code_service.analyze_code(
            code=request.code,
            language=request.language
        )
        
        return {
            "analysis": analysis,
            "language": request.language,
            "timestamp": datetime.now(),
            "user_id": user_id
        }
        
    except Exception as e:
        logger.error(f"Code analysis error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/code/generate")
async def generate_code_endpoint(
    request: CodeGenerationRequest,
    user_id: str = Depends(get_user_id)
):
    """
    Generate code based on description.
    
    - **description**: What the code should do
    - **language**: Target programming language
    """
    try:
        generated_code = await code_service.generate_code(
            description=request.description,
            language=request.language
        )
        
        return {
            "code": generated_code,
            "language": request.language,
            "description": request.description,
            "timestamp": datetime.now(),
            "user_id": user_id
        }
        
    except Exception as e:
        logger.error(f"Code generation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/code/debug")
async def debug_code_endpoint(
    request: DebugRequest,
    user_id: str = Depends(get_user_id)
):
    """
    Help debug code with error message.
    
    - **code**: Code that has issues
    - **error_message**: Error message received
    - **language**: Programming language
    """
    try:
        debug_result = await code_service.debug_code(
            code=request.code,
            error_message=request.error_message,
            language=request.language
        )
        
        return {
            "debug_result": debug_result,
            "language": request.language,
            "timestamp": datetime.now(),
            "user_id": user_id
        }
        
    except Exception as e:
        logger.error(f"Debug endpoint error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/conversation/{user_id}")
async def get_conversation_summary(
    user_id: str,
    current_user: str = Depends(get_user_id)
):
    """Get conversation summary for user."""
    # In production, verify user has access to this conversation
    summary = chat_service.get_conversation_summary(user_id)
    return {
        "summary": summary,
        "timestamp": datetime.now()
    }

@app.delete("/api/conversation/{user_id}")
async def clear_conversation(
    user_id: str,
    current_user: str = Depends(get_user_id)
):
    """Clear conversation history for user."""
    # In production, verify user has access to this conversation
    chat_service.clear_history(user_id)
    return {
        "message": f"Conversation history cleared for user {user_id}",
        "timestamp": datetime.now()
    }

# WebSocket endpoint for real-time chat
@app.websocket("/ws/chat/{user_id}")
async def websocket_chat_endpoint(websocket: WebSocket, user_id: str):
    """
    WebSocket endpoint for real-time AI chat with streaming support.
    """
    await websocket_manager.connect(websocket, user_id)
    
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            message = message_data.get("message", "")
            model = message_data.get("model", "gpt-4")
            stream = message_data.get("stream", True)
            context = message_data.get("context")
            
            if not message:
                await websocket.send_text(json.dumps({
                    "error": "Empty message received"
                }))
                continue
            
            # Send acknowledgment
            await websocket.send_text(json.dumps({
                "type": "message_received",
                "timestamp": datetime.now().isoformat()
            }))
            
            if stream:
                # Stream response
                response_generator = await chat_service.generate_response(
                    message=message,
                    user_id=user_id,
                    model=model,
                    stream=True,
                    context=context
                )
                
                full_response = ""
                async for chunk in response_generator:
                    full_response += chunk
                    await websocket.send_text(json.dumps({
                        "type": "stream_chunk",
                        "content": chunk,
                        "timestamp": datetime.now().isoformat()
                    }))
                
                # Send completion signal
                await websocket.send_text(json.dumps({
                    "type": "stream_complete",
                    "full_response": full_response,
                    "timestamp": datetime.now().isoformat()
                }))
                
                # Add to history
                chat_service._add_to_history(user_id, "assistant", full_response)
                
            else:
                # Non-streaming response
                response = await chat_service.generate_response(
                    message=message,
                    user_id=user_id,
                    model=model,
                    stream=False,
                    context=context
                )
                
                await websocket.send_text(json.dumps({
                    "type": "response",
                    "content": response,
                    "model": model,
                    "timestamp": datetime.now().isoformat()
                }))
                
    except WebSocketDisconnect:
        websocket_manager.disconnect(user_id)
        logger.info(f"WebSocket disconnected for user {user_id}")
    except Exception as e:
        logger.error(f"WebSocket error for user {user_id}: {e}")
        await websocket.send_text(json.dumps({
            "error": f"Server error: {str(e)}"
        }))
        websocket_manager.disconnect(user_id)

# Mount static files
app.mount("/static", StaticFiles(directory="/home/user/webapp/static"), name="static")

# Error handlers
@app.exception_handler(404)
async def not_found_handler(request, exc):
    return JSONResponse(
        status_code=404,
        content={"error": "Endpoint not found", "path": str(request.url.path)}
    )

@app.exception_handler(500)
async def internal_error_handler(request, exc):
    logger.error(f"Internal server error: {exc}")
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error"}
    )

# Startup and shutdown events
@app.on_event("startup")
async def startup_event():
    """Initialize services on startup."""
    logger.info("GenSpark AI Developer API starting up...")
    logger.info("API documentation available at /docs")

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    logger.info("GenSpark AI Developer API shutting down...")

if __name__ == "__main__":
    import uvicorn
    
    # Development server
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8001,
        reload=True,
        log_level="info"
    )