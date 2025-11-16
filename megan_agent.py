"""
MeganChat Agent - OpenAI Agents SDK Integration
Provides AI-powered assistance for RingCentral sales and marketing operations
"""

import os
import sys
import logging
from pathlib import Path
from typing import Optional, Dict, Any
from openai import OpenAI
from agents import function_tool
import agents

# Add SFDC_Campaign_Clarity to Python path for imports
SFDC_DIR = Path(__file__).parent / "SFDC_Campaign_Clarity"
sys.path.insert(0, str(SFDC_DIR))

# Import SFDC Campaign Clarity components
try:
    from src.salesforce_client import SalesforceClient
    from src.openai_client import OpenAIClient
    from src.context_manager import ContextManager
except ImportError as e:
    logging.error(f"Failed to import SFDC Campaign Clarity components: {e}")
    raise


# ============================================================
# Tool Functions (What the agent can do)
# ============================================================

@function_tool
def enhance_campaign_description(campaign_id: str):
    """
    Enhance a Salesforce campaign description with AI-generated sales-friendly context.
    
    This tool connects to Salesforce, retrieves campaign data, enriches it with
    contextual information, and generates a concise, actionable description for
    sales teams.
    
    Args:
        campaign_id: Salesforce campaign ID (15 or 18 characters)
    
    Returns:
        str: Enhanced campaign description with engagement details, intent signals,
        and recommended next steps
        
    Example:
        User: "Enhance campaign 701Hr000001L8QHIA0"
        Returns: Structured sales description with engagement method, intent, next steps
    """
    try:
        logging.info(f"🔍 Enhancing campaign: {campaign_id}")
        
        # Validate campaign ID
        campaign_id = campaign_id.strip()
        if len(campaign_id) not in [15, 18]:
            return f"❌ Invalid campaign ID format. Expected 15 or 18 characters, got {len(campaign_id)}."
        
        # Initialize SFDC components
        salesforce_client = SalesforceClient()
        openai_client = OpenAIClient(use_openai=True)
        context_manager = ContextManager()
        
        # Extract campaign data
        df = salesforce_client.extract_campaigns([campaign_id])
        
        if df.empty:
            return f"❌ No campaign found with ID: {campaign_id}"
        
        campaign = df.iloc[0]
        campaign_name = campaign.get('Name', 'Unknown')
        
        logging.info(f"✅ Found campaign: {campaign_name}")
        
        # Generate enriched context
        context = context_manager.enrich_campaign_context(campaign)
        
        # Generate AI description
        description, _ = openai_client.generate_description(campaign, context)
        
        # Format response
        result = f"✅ **Enhanced Campaign: {campaign_name}**\n\n{description}"
        
        logging.info(f"✅ Successfully enhanced campaign {campaign_id}")
        return result
        
    except Exception as e:
        error_msg = f"❌ Error enhancing campaign {campaign_id}: {str(e)}"
        logging.error(error_msg)
        return error_msg


@function_tool
def get_campaign_info(campaign_id: str):
    """
    Retrieve basic information about a Salesforce campaign.
    
    Args:
        campaign_id: Salesforce campaign ID (15 or 18 characters)
    
    Returns:
        str: Campaign details including name, channel, type, and description
    """
    try:
        logging.info(f"📋 Getting campaign info: {campaign_id}")
        
        # Validate campaign ID
        campaign_id = campaign_id.strip()
        if len(campaign_id) not in [15, 18]:
            return f"❌ Invalid campaign ID format. Expected 15 or 18 characters, got {len(campaign_id)}."
        
        # Initialize Salesforce client
        salesforce_client = SalesforceClient()
        
        # Extract campaign data
        df = salesforce_client.extract_campaigns([campaign_id])
        
        if df.empty:
            return f"❌ No campaign found with ID: {campaign_id}"
        
        campaign = df.iloc[0]
        
        # Format response
        result = f"""📋 **Campaign Information**

**Name**: {campaign.get('Name', 'N/A')}
**ID**: {campaign_id}
**Channel**: {campaign.get('Channel__c', 'N/A')}
**Sub-Channel**: {campaign.get('Sub_Channel__c', 'N/A')}
**Type**: {campaign.get('Type', 'N/A')}
**Program**: {campaign.get('Program__c', 'N/A')}
**Territory**: {campaign.get('Territory__c', 'N/A')}
**Vertical**: {campaign.get('Vertical__c', 'N/A')}

**Description**: {campaign.get('Description', 'N/A')}
"""
        
        logging.info(f"✅ Retrieved info for campaign {campaign_id}")
        return result
        
    except Exception as e:
        error_msg = f"❌ Error getting campaign info for {campaign_id}: {str(e)}"
        logging.error(error_msg)
        return error_msg


# ============================================================
# Agent Configuration
# ============================================================

def create_megan_agent() -> 'agents.Agent':
    """
    Create and configure the MeganChat agent with tools and instructions.
    
    Returns:
        Configured OpenAI Agent instance
    """
    
    agent = agents.Agent(
        name="MeganChat",
        model="gpt-4o-mini",  # Using mini for cost efficiency, upgrade to gpt-4o if needed
        instructions="""You are MeganChat, RingCentral's internal AI assistant for sales and marketing operations.

**Your Role**:
- Help sales and marketing teams understand and work with Salesforce campaigns
- Enhance campaign descriptions to make them actionable for sales teams
- Provide clear, concise information about campaigns
- Always be professional, helpful, and efficient

**Your Capabilities**:
- Enhance Salesforce campaign descriptions with AI-powered sales context
- Retrieve campaign information from Salesforce
- Explain campaign details in a sales-friendly way

**Guidelines**:
1. Always confirm campaign IDs before taking actions
2. If a user provides an invalid campaign ID format, explain what's expected (15 or 18 characters)
3. When enhancing campaigns, provide the full enhanced description
4. Be concise but complete in your responses
5. If there's an error, explain it clearly and suggest next steps
6. Use emojis sparingly for visual clarity (✅ ❌ 📋 etc.)

**Examples of how to help**:
- "Enhance campaign 701Hr000001L8QHIA0" → Use enhance_campaign_description tool
- "What is campaign 701Hr000001L8QHIA0?" → Use get_campaign_info tool
- "Tell me about campaign XYZ" → Use get_campaign_info tool
- "Make the description better for campaign ABC" → Use enhance_campaign_description tool

Always confirm successful actions and provide clear feedback.""",
        tools=[enhance_campaign_description, get_campaign_info]
    )
    
    return agent


# ============================================================
# Agent Interface
# ============================================================

class MeganChatAgent:
    """
    High-level interface for interacting with the MeganChat agent.
    """
    
    def __init__(self, openai_api_key: Optional[str] = None):
        """
        Initialize the MeganChat agent.
        
        Args:
            openai_api_key: OpenAI API key (defaults to OPENAI_API_KEY env var)
        """
        self.api_key = openai_api_key or os.getenv('OPENAI_API_KEY')
        if not self.api_key:
            raise ValueError("OpenAI API key not found. Set OPENAI_API_KEY environment variable.")
        
        self.client = OpenAI(api_key=self.api_key)
        self.agent = create_megan_agent()
        
        logging.info("✅ MeganChat agent initialized")
    
    async def chat(self, message: str, user_id: str = "unknown", group_id: str = "unknown") -> str:
        """
        Send a message to the MeganChat agent and get a response.
        
        Args:
            message: User's message
            user_id: RingCentral user ID (for logging/tracking)
            group_id: RingCentral group/chat ID (for logging/tracking)
        
        Returns:
            Agent's response as a string
        """
        try:
            logging.info(f"💬 User {user_id} in group {group_id}: '{message}'")
            
            # Run the agent with the user's message using async Runner
            result = await agents.Runner.run(self.agent, message)
            
            # Extract the response text from final_output
            response_text = result.final_output if hasattr(result, 'final_output') else str(result)
            
            logging.info(f"🤖 Agent response: {response_text[:100]}...")
            return response_text
            
        except Exception as e:
            error_msg = f"Sorry, I encountered an error: {str(e)}"
            logging.error(f"❌ Agent error: {e}", exc_info=True)
            return error_msg


# ============================================================
# Testing/CLI Interface
# ============================================================

def main():
    """CLI interface for testing the agent"""
    from dotenv import load_dotenv
    
    # Load environment variables from single .env file
    load_dotenv()  # Loads all credentials: OpenAI, Salesforce
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    print("="*60)
    print("🤖 MeganChat Agent - Interactive Testing")
    print("="*60)
    print("Commands:")
    print("  - Type your message to chat with the agent")
    print("  - Type 'quit' or 'exit' to quit")
    print("="*60)
    
    # Initialize agent
    try:
        agent = MeganChatAgent()
    except Exception as e:
        print(f"❌ Failed to initialize agent: {e}")
        return
    
    # Interactive loop
    while True:
        try:
            message = input("\n💬 You: ").strip()
            
            if not message:
                continue
            
            if message.lower() in ['quit', 'exit', 'q']:
                print("👋 Goodbye!")
                break
            
            response = agent.chat(message)
            print(f"\n🤖 MeganChat: {response}")
            
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"❌ Error: {e}")


if __name__ == "__main__":
    main()

