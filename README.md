# MeganChat - Hybrid RingCentral Bot

A RingCentral Team Messaging bot using a hybrid architecture:
- **JavaScript**: RingCentral Glip communication (official SDK)
- **Python**: Message processing and AI logic (FastAPI service)

## Architecture

```
User in Glip → JS Bot (glip-bot.js) → Python Service (chat_service.py) → AI Response
```

## Phase 1: Ping/Pong Testing (Current)

Simple workflow to verify the hybrid architecture works.

### Prerequisites

- Node.js (v14+)
- Python 3.8+
- ngrok (for local development)
- RingCentral Developer Account

## Quick Start

### 1. Install Dependencies

**JavaScript:**
```bash
npm install
```

**Python:**
```bash
pip3 install -r requirements.txt
```

### 2. Configure Environment

Your `.env` file is already configured with:
- RingCentral credentials
- ngrok URL
- Python service URL (http://localhost:5000)

### 3. Start Services

**Terminal 1 - Python Service:**
```bash
python3 chat_service.py
```

You should see:
```
🐍 Starting MeganChat Python Service
Phase 1: Ping/Pong Testing
Listening on: http://localhost:5000
```

**Terminal 2 - JavaScript Bot:**
```bash
node glip-bot.js
```

You should see:
```
🤖 RingCentral Bot (JS Component) starting...
Port: 3000
Python Service: http://localhost:5000
```

**Terminal 3 - ngrok:**
```bash
ngrok http 3000
```

### 4. Install Bot

1. Go to https://developers.ringcentral.com
2. Open your bot app
3. Click Bot → General Settings
4. Click "Add to RingCentral"

You should see in Terminal 2:
```
🔐 Bot being installed...
✅ Bot installation done!
✅ Subscribed successfully!
🎉 Bot is ready for conversations!
```

### 5. Test the Bot

1. Open RingCentral app
2. Search for your bot by name ("MeganChat")
3. Start a conversation
4. Send test messages:
   - `ping` → bot responds `pong`
   - `hello` → bot responds with greeting
   - Any other text → bot echoes with Python branding

### Verify the Workflow

Watch the logs to see the message flow:

**Terminal 2 (JS Bot):**
```
📨 Received message: ping
🐍 Forwarding to Python service...
✅ Python service responded: pong
📤 Posting to Glip: pong
```

**Terminal 1 (Python Service):**
```
📨 Received message from user 12345: 'ping'
✅ Responding with: pong
```

## File Structure

```
MeganChat/
├── glip-bot.js              # JavaScript bot (RingCentral communication)
├── chat_service.py          # Python service (message processing)
├── package.json             # Node.js dependencies
├── requirements.txt         # Python dependencies
├── .env                     # Configuration
├── .private-bot-auth        # Token storage (auto-generated)
└── README.md               # This file
```

## Troubleshooting

### Python service not responding
```bash
# Check if Python service is running
curl http://localhost:5000/health
```

### Bot not receiving messages
```bash
# Check webhook subscription in JS bot logs
# Should see: "✅ Subscribed successfully!"
```

### ngrok URL changed
Update `.env` with new ngrok URL and reinstall bot

## Phase 2: OpenAI Integration (Next)

Once ping/pong works, we'll integrate OpenAI Agents:
- Add `openai` to requirements.txt
- Implement AI logic in chat_service.py
- Add conversation context management
- Deploy to production

## Development

### JS Bot
- Handles OAuth and webhooks
- Forwards messages to Python service via HTTP POST
- Posts responses back to Glip

### Python Service
- Receives messages as JSON
- Processes with simple logic (Phase 1) or AI (Phase 2)
- Returns response as JSON

### API Contract

**Request to Python Service:**
```json
POST http://localhost:5000/chat
{
  "message": "user's text",
  "user_id": "12345",
  "group_id": "67890",
  "user_name": "John Doe"
}
```

**Response from Python Service:**
```json
{
  "response": "bot's reply",
  "success": true
}
```

## License

MIT


