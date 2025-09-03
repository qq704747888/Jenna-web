"""
GenSpark AI Developer - WebSocket Connection Manager
==================================================

Manages WebSocket connections for real-time AI interactions.
"""

import json
import logging
from typing import Dict, List, Optional
from datetime import datetime
from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionManager:
    """
    Manages WebSocket connections for real-time communication.
    """
    
    def __init__(self):
        # Store active connections by user_id
        self.active_connections: Dict[str, WebSocket] = {}
        # Store connection metadata
        self.connection_info: Dict[str, Dict] = {}
        
    async def connect(self, websocket: WebSocket, user_id: str):
        """Accept WebSocket connection and store it."""
        await websocket.accept()
        
        # Close existing connection for this user if any
        if user_id in self.active_connections:
            try:
                old_websocket = self.active_connections[user_id]
                await old_websocket.close()
            except Exception as e:
                logger.warning(f"Error closing old connection for {user_id}: {e}")
        
        # Store new connection
        self.active_connections[user_id] = websocket
        self.connection_info[user_id] = {
            "connected_at": datetime.now().isoformat(),
            "message_count": 0,
            "last_activity": datetime.now().isoformat()
        }
        
        logger.info(f"WebSocket connected for user {user_id}")
        
        # Send welcome message
        await self.send_personal_message({
            "type": "connection_established",
            "message": "Connected to GenSpark AI Developer",
            "user_id": user_id,
            "timestamp": datetime.now().isoformat()
        }, user_id)
    
    def disconnect(self, user_id: str):
        """Remove user connection."""
        if user_id in self.active_connections:
            del self.active_connections[user_id]
        if user_id in self.connection_info:
            del self.connection_info[user_id]
        logger.info(f"WebSocket disconnected for user {user_id}")
    
    async def send_personal_message(self, message: dict, user_id: str):
        """Send message to specific user."""
        if user_id in self.active_connections:
            try:
                websocket = self.active_connections[user_id]
                await websocket.send_text(json.dumps(message))
                
                # Update activity
                if user_id in self.connection_info:
                    self.connection_info[user_id]["last_activity"] = datetime.now().isoformat()
                    self.connection_info[user_id]["message_count"] += 1
                    
            except Exception as e:
                logger.error(f"Error sending message to {user_id}: {e}")
                # Remove disconnected user
                self.disconnect(user_id)
    
    async def broadcast(self, message: dict):
        """Broadcast message to all connected users."""
        disconnected_users = []
        
        for user_id, websocket in self.active_connections.items():
            try:
                await websocket.send_text(json.dumps(message))
            except Exception as e:
                logger.error(f"Error broadcasting to {user_id}: {e}")
                disconnected_users.append(user_id)
        
        # Clean up disconnected users
        for user_id in disconnected_users:
            self.disconnect(user_id)
    
    async def send_typing_indicator(self, user_id: str, is_typing: bool = True):
        """Send typing indicator to user."""
        await self.send_personal_message({
            "type": "typing_indicator",
            "is_typing": is_typing,
            "timestamp": datetime.now().isoformat()
        }, user_id)
    
    async def send_system_notification(self, user_id: str, notification: str, level: str = "info"):
        """Send system notification to user."""
        await self.send_personal_message({
            "type": "system_notification",
            "notification": notification,
            "level": level,
            "timestamp": datetime.now().isoformat()
        }, user_id)
    
    def get_connection_stats(self) -> Dict:
        """Get connection statistics."""
        total_connections = len(self.active_connections)
        total_messages = sum(
            info.get("message_count", 0) 
            for info in self.connection_info.values()
        )
        
        return {
            "active_connections": total_connections,
            "total_messages_sent": total_messages,
            "connected_users": list(self.active_connections.keys()),
            "connection_details": self.connection_info
        }
    
    def is_user_connected(self, user_id: str) -> bool:
        """Check if user is connected."""
        return user_id in self.active_connections
    
    async def send_code_analysis_result(self, user_id: str, analysis: dict):
        """Send code analysis result to user."""
        await self.send_personal_message({
            "type": "code_analysis",
            "analysis": analysis,
            "timestamp": datetime.now().isoformat()
        }, user_id)
    
    async def send_code_generation_result(self, user_id: str, code: str, language: str):
        """Send generated code to user."""
        await self.send_personal_message({
            "type": "code_generation",
            "code": code,
            "language": language,
            "timestamp": datetime.now().isoformat()
        }, user_id)
    
    async def send_debug_result(self, user_id: str, debug_info: dict):
        """Send debug result to user."""
        await self.send_personal_message({
            "type": "debug_result",
            "debug_info": debug_info,
            "timestamp": datetime.now().isoformat()
        }, user_id)