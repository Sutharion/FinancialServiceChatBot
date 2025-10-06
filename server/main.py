#!/usr/bin/env python3
"""
Financial Services Chat Server - Python WebSocket Implementation
"""

import asyncio
import json
import logging
import os
import sys
from pathlib import Path
from typing import Dict, List, Any

import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from dotenv import load_dotenv

from .websocket_server import FinancialAssistantServer
from .database.postgres_client import PostgresClient

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(title="Financial Services Chat API")

# Mount static files
app.mount("/static", StaticFiles(directory="client"), name="static")

# Global server instance
financial_server = None

@app.get("/")
async def read_index():
    """Serve the main HTML file"""
    return FileResponse("client/index.html")

@app.get("/websocketClient.js")
async def websocket_client():
    """Serve the WebSocket client JavaScript file"""
    return FileResponse("client/websocketClient.js", media_type="application/javascript")

@app.get("/ui.js")
async def ui_js():
    """Serve the UI JavaScript file"""
    return FileResponse("client/ui.js", media_type="application/javascript")

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "ok", "timestamp": str(asyncio.get_event_loop().time())}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for chat communication"""
    await websocket.accept()
    logger.info("🔌 New client connected")
    
    # Initialize conversation history for this connection
    conversation_history = []
    
    try:
        # Send welcome message
        await websocket.send_text(json.dumps({
            "type": "system",
            "content": "Welcome to the Financial Services Assistant! I can help you analyze Indian stock markets, company financials, and investment research. What would you like to know?",
            "timestamp": str(asyncio.get_event_loop().time())
        }))
        
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            message = json.loads(data)
            
            if message.get("type") == "user_message":
                user_text = message.get("text", "")
                logger.info(f"📨 Received user message: {user_text}")
                
                # Add user message to conversation history
                conversation_history.append({
                    "role": "user",
                    "content": user_text
                })
                
                try:
                    # Send typing indicator
                    await websocket.send_text(json.dumps({
                        "type": "typing",
                        "content": "Analyzing your request...",
                        "timestamp": str(asyncio.get_event_loop().time())
                    }))
                    
                    # Process with OpenAI and tools
                    response = await financial_server.process_with_tools(conversation_history, user_text)
                    
                    # Add assistant response to conversation history
                    conversation_history.append({
                        "role": "assistant",
                        "content": response
                    })
                    
                    # Send final response
                    await websocket.send_text(json.dumps({
                        "type": "assistant",
                        "content": response,
                        "timestamp": str(asyncio.get_event_loop().time())
                    }))
                    
                except Exception as error:
                    logger.error(f"Error processing message: {error}")
                    await websocket.send_text(json.dumps({
                        "type": "error",
                        "content": "Sorry, I encountered an error processing your request. Please try again.",
                        "timestamp": str(asyncio.get_event_loop().time())
                    }))
                    
    except WebSocketDisconnect:
        logger.info("🔌 Client disconnected")
    except Exception as error:
        logger.error(f"WebSocket error: {error}")

async def startup_event():
    """Initialize the financial assistant server"""
    global financial_server
    
    logger.info("🚀 Starting Financial Services Chat Server")
    
    # Initialize database client
    postgres_client = PostgresClient()
    
    # Test database connection
    if await postgres_client.test_connection():
        logger.info("✅ Database connection successful")
    else:
        logger.error("❌ Database connection failed")
        sys.exit(1)
    
    # Initialize financial assistant server
    financial_server = FinancialAssistantServer(postgres_client)
    logger.info("✅ Financial Assistant Server initialized")

async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("🛑 Shutting down server...")
    if financial_server:
        await financial_server.close()

# Add event handlers
app.add_event_handler("startup", startup_event)
app.add_event_handler("shutdown", shutdown_event)

if __name__ == "__main__":
    # Get configuration from environment
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("HTTP_PORT", "3000"))
    
    logger.info(f"🚀 Starting server on {host}:{port}")
    
    # Run the server
    uvicorn.run(
        "server.main:app",
        host=host,
        port=port,
        reload=True if os.getenv("ENVIRONMENT") == "development" else False,
        log_level="info"
    )
