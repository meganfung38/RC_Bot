/*
Hybrid RingCentral Bot - JavaScript Component
Handles RingCentral Glip communication and forwards to Python service

Based on: sample-js-bot.js from RingCentral tutorial
Modified to call Python service for message processing
*/

require('dotenv').config();
var RingCentral = require('@ringcentral/sdk').SDK;
var express = require('express');
var bp = require('body-parser');
var fs = require('fs');
var fetch = require('node-fetch');

// Configuration
const PORT = process.env.PORT || 3000;
const RINGCENTRAL_CLIENT_ID = process.env.RINGCENTRAL_CLIENT_ID;
const RINGCENTRAL_CLIENT_SECRET = process.env.RINGCENTRAL_CLIENT_SECRET;
const RINGCENTRAL_SERVER_URL = process.env.RINGCENTRAL_SERVER_URL;
const RINGCENTRAL_OAUTH_REDIRECT_URI = process.env.RINGCENTRAL_OAUTH_REDIRECT_URI;
const WEBHOOKS_DELIVERY_ADDRESS = process.env.WEBHOOKS_DELIVERY_ADDRESS;

// Python service configuration
const PYTHON_SERVICE_URL = process.env.PYTHON_SERVICE_URL || 'http://localhost:5000';

// Token storage
const TOKEN_TEMP_FILE = '.private-bot-auth';
const SUBSCRIPTION_ID_TEMP_FILE = '.private-bot-subscription';

// Initialize Express
var app = express();
app.use(bp.json());
app.use(bp.urlencoded({ extended: true }));

// Start server
app.listen(PORT, function () {
  console.log("="*60);
  console.log("🤖 RingCentral Bot (JS Component) starting...");
  console.log("="*60);
  console.log("Port:", PORT);
  console.log("Python Service:", PYTHON_SERVICE_URL);
  console.log("="*60);
  loadSavedTokens();
});

// Health check
app.get('/', function(req, res) {
  res.send('RingCentral Bot (JS Component) is running!');
});

// Initialize RingCentral SDK
var rcsdk = new RingCentral({
  server: RINGCENTRAL_SERVER_URL,
  clientId: RINGCENTRAL_CLIENT_ID,
  clientSecret: RINGCENTRAL_CLIENT_SECRET,
  redirectUri: RINGCENTRAL_OAUTH_REDIRECT_URI
});

var platform = rcsdk.platform();

// Load saved tokens on startup
async function loadSavedTokens(){
  if (fs.existsSync(TOKEN_TEMP_FILE)) {
    console.log("📂 Loading saved access token...");
    var savedTokens = JSON.parse(fs.readFileSync(TOKEN_TEMP_FILE));
    await platform.auth().setData(savedTokens);
    
    if (fs.existsSync(SUBSCRIPTION_ID_TEMP_FILE)){
      var subscriptionId = fs.readFileSync(SUBSCRIPTION_ID_TEMP_FILE);
      checkWebhooksSubscription(subscriptionId);
    } else {
      subscribeToEvents();
    }
  } else {
    console.log("\n⚠️  Bot not installed yet!");
    console.log("📝 To install:");
    console.log("   1. Go to developers.ringcentral.com");
    console.log("   2. Open your bot app");
    console.log("   3. Click Bot → General Settings");
    console.log("   4. Click 'Add to RingCentral'\n");
  }
}

// OAuth callback - receives access token when bot is installed
app.post('/oauth', async function (req, res) {
  console.log("\n🔐 Bot being installed...");
  
  if (req.body.access_token) {
    res.status(200).send('');
    
    // Create token object
    var tokenObj = platform.auth().data();
    tokenObj.access_token = req.body.access_token;
    tokenObj.token_type = "bearer";
    tokenObj.expires_in = 100000000000;
    tokenObj.refresh_token = 'xxx';
    tokenObj.refresh_token_expires_in = 10000000000;
    
    await platform.auth().setData(tokenObj);
    console.log("💾 Saving token...");
    fs.writeFileSync(TOKEN_TEMP_FILE, JSON.stringify(tokenObj));
    
    console.log("✅ Bot installation done!");
    console.log("📋 Subscribing to events...");
    subscribeToEvents();
  } else {
    res.status(401).end();
  }
});

// Webhook callback - receives notifications from RingCentral
app.post('/webhook-callback', async function (req, res) {
  // Handle webhook verification
  var validationToken = req.get('Validation-Token');
  if (validationToken) {
    console.log('✅ Verifying webhook token...');
    res.setHeader('Validation-Token', validationToken);
    res.status(200).end();
    return;
  }
  
  // Handle subscription renewal
  if (req.body.event == "/restapi/v1.0/subscription/~?threshold=60&interval=15") {
    console.log("🔄 Renewing subscription:", req.body.subscriptionId);
    renewSubscription(req.body.subscriptionId);
    res.status(200).end();
    return;
  }
  
  // Handle new messages
  if (req.body.body.eventType == "PostAdded") {
    var body = req.body.body;
    console.log("\n📨 Received message:", body.text);
    
    // Ignore messages from the bot itself
    if (req.body.ownerId == body.creatorId) {
      console.log("   (Ignoring - posted by bot)");
      res.status(200).end();
      return;
    }
    
    // Forward message to Python service
    await handleMessageWithPython(body);
  }
  
  // Handle bot uninstall
  else if (req.body.body.eventType == 'Delete'){
    console.log('🗑️  Bot being uninstalled - cleaning up...');
    fs.unlinkSync(TOKEN_TEMP_FILE);
    fs.unlinkSync(SUBSCRIPTION_ID_TEMP_FILE);
  }
  
  res.status(200).end();
});

// ============================================================================
// PYTHON SERVICE INTEGRATION
// ============================================================================

async function handleMessageWithPython(messageBody) {
  try {
    console.log("🐍 Forwarding to Python service...");
    
    // Prepare request for Python service
    const pythonRequest = {
      message: messageBody.text,
      user_id: messageBody.creatorId,
      group_id: messageBody.groupId,
      user_name: messageBody.creatorName || "Unknown"
    };
    
    // Call Python service
    const response = await fetch(`${PYTHON_SERVICE_URL}/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(pythonRequest)
    });
    
    if (!response.ok) {
      throw new Error(`Python service returned ${response.status}`);
    }
    
    const result = await response.json();
    console.log("✅ Python service responded:", result.response);
    
    // Send Python's response back to Glip
    await sendMessage(messageBody.groupId, result.response);
    
  } catch (error) {
    console.error("❌ Error calling Python service:", error.message);
    
    // Fallback response if Python service is down
    await sendMessage(
      messageBody.groupId, 
      "Sorry, I'm having trouble processing that right now. (Python service error)"
    );
  }
}

// ============================================================================
// RingCentral API Functions
// ============================================================================

// Send message to Glip
async function sendMessage(groupId, message) {
  console.log("📤 Posting to Glip:", message);
  try {
    await platform.post(`/restapi/v1.0/glip/chats/${groupId}/posts`, {
      "text": message
    });
    console.log("✅ Message sent successfully");
  } catch(e) {
    console.error("❌ Error sending message:", e.message);
  }
}

// Subscribe to RingCentral events
async function subscribeToEvents(){
  console.log("📡 Subscribing to posts and groups events...");
  
  var requestData = {
    eventFilters: [
      "/restapi/v1.0/glip/posts",
      "/restapi/v1.0/glip/groups",
      "/restapi/v1.0/account/~/extension/~",
      "/restapi/v1.0/subscription/~?threshold=60&interval=15"
    ],
    deliveryMode: {
      transportType: "WebHook",
      address: WEBHOOKS_DELIVERY_ADDRESS
    },
    expiresIn: 604799
  };
  
  try {
    var resp = await platform.post('/restapi/v1.0/subscription', requestData);
    var jsonObj = await resp.json();
    console.log('✅ Subscribed successfully!');
    
    fs.writeFileSync(SUBSCRIPTION_ID_TEMP_FILE, jsonObj.id);
    console.log('🎉 Bot is ready for conversations!');
    console.log('💡 Make sure Python service is running on', PYTHON_SERVICE_URL);
  } catch (e) {
    console.error('❌ Subscription failed:', e.message);
    throw e;
  }
}

// Renew subscription
async function renewSubscription(id){
  console.log("🔄 Auto-renewing subscription...");
  try{
    var resp = await platform.post(`/restapi/v1.0/subscription/${id}/renew`);
    var jsonObj = await resp.json();
    console.log("✅ Subscription renewed. Next renewal:", jsonObj.expirationTime);
  } catch(e) {
    console.error("❌ Renewal failed:", e.message);
    throw e;
  }
}

// Check subscription status
async function checkWebhooksSubscription(subscriptionId) {
  try {
    console.log("🔍 Checking subscription status...");
    var resp = await platform.get(`/restapi/v1.0/subscription/${subscriptionId}`);
    var jsonObj = await resp.json();
    
    if (jsonObj.status == 'Active') {
      console.log("✅ Webhook subscription is active");
      console.log('🎉 Bot is ready for conversations!');
      console.log('💡 Make sure Python service is running on', PYTHON_SERVICE_URL);
    } else {
      console.log("⚠️  Subscription status:", jsonObj.status);
      fs.unlinkSync(SUBSCRIPTION_ID_TEMP_FILE);
      subscribeToEvents();
    }
  } catch(e) {
    console.error("❌ Error checking subscription:", e.message);
    throw e;
  }
}


