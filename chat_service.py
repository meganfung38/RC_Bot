"""
Python Chat Service - Handles message processing for RingCentral bot

This service receives messages from the JS bot and returns responses.
Phase 2: OpenAI Agents integration with Salesforce Campaign Clarity

Copyright: 2025
License: MIT
"""

from fastapi import FastAPI, Request
from pydantic import BaseModel
from typing import Optional
import logging
import os
from dotenv import load_dotenv

# Load environment variables from single .env file
load_dotenv()  # Loads all credentials: RingCentral, OpenAI, Salesforce

# Import the MeganChat agent
from megan_agent import MeganChatAgent

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI
app = FastAPI(title="MeganChat Service with OpenAI Agents")

# Global agent instance
megan_agent = None


@app.on_event("startup")
async def startup_event():
    """Initialize the MeganChat agent on startup"""
    global megan_agent
    try:
        logger.info("🚀 Initializing MeganChat Agent with OpenAI Agents SDK...")
        megan_agent = MeganChatAgent()
        logger.info("✅ MeganChat Agent ready! Connected to Salesforce and OpenAI.")
    except Exception as e:
        logger.error(f"❌ Failed to initialize agent: {e}")
        logger.warning("⚠️  Service will run in fallback mode (ping/pong only)")
        megan_agent = None


class MessageRequest(BaseModel):
    """Request model for incoming messages"""
    message: str
    user_id: Optional[str] = None
    group_id: Optional[str] = None
    user_name: Optional[str] = None


class MessageResponse(BaseModel):
    """Response model for outgoing messages"""
    response: str
    success: bool = True


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "ok",
        "service": "MeganChat Python Service with OpenAI Agents",
        "phase": "2 - OpenAI Agents + Salesforce Integration",
        "agent_status": "ready" if megan_agent else "not initialized"
    }


@app.post("/chat", response_model=MessageResponse)
async def handle_chat(request: MessageRequest):
    """
    Main chat endpoint - receives messages from JS bot
    
    Phase 2: Uses OpenAI Agents SDK to process messages and call Salesforce tools
    """
    logger.info(f"📨 Received message from user {request.user_id}: '{request.message}'")
    
    # Check if agent is initialized
    if not megan_agent:
        # Fallback to ping/pong if agent failed to initialize
        logger.warning("⚠️  Agent not initialized, using fallback mode")
        message_lower = request.message.lower().strip()
        
        if message_lower == "ping":
            response_text = "pong (fallback mode - agent not initialized)"
        elif message_lower == "hello":
            response_text = "Hello! I'm MeganChat, but my AI brain isn't connected. Please check server logs."
        else:
            response_text = "Sorry, my AI capabilities are currently unavailable. Please contact support."
        
        return MessageResponse(response=response_text, success=False)
    
    # Use the agent to process the message
    try:
        response_text = await megan_agent.chat(
            message=request.message,
            user_id=request.user_id or "unknown",
            group_id=request.group_id or "unknown"
        )
        logger.info(f"✅ Agent responded successfully")
        
        return MessageResponse(
            response=response_text,
            success=True
        )
        
    except Exception as e:
        logger.error(f"❌ Error processing message with agent: {e}", exc_info=True)
        error_response = f"Sorry, I encountered an error while processing your message. Please try again or contact support."
        
        return MessageResponse(
            response=error_response,
            success=False
        )


@app.get("/health")
async def health_check():
    """Detailed health check"""
    return {
        "status": "healthy",
        "service": "MeganChat Service",
        "phase": "2",
        "features": [
            "OpenAI Agents SDK",
            "Salesforce Campaign Clarity",
            "Campaign Description Enhancement",
            "Campaign Information Retrieval"
        ],
        "agent_status": "ready" if megan_agent else "not initialized",
        "ready_for": "production testing"
    }


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv('PYTHON_SERVICE_PORT', 5001))
    print("="*70)
    print("🤖 Starting MeganChat Python Service with OpenAI Agents")
    print("="*70)
    print("Phase 2: OpenAI Agents + Salesforce Integration")
    print(f"Port: {port}")
    print("\nFeatures:")
    print("  ✅ OpenAI Agents SDK")
    print("  ✅ Salesforce Campaign Clarity")
    print("  ✅ Campaign Description Enhancement")
    print("  ✅ Campaign Information Retrieval")
    print("="*70)
    uvicorn.run(app, host="0.0.0.0", port=port)

