#!/bin/bash
# Twitter/X API Setup for Bot-Wave
# Free Tier: 50 posts/day, 1 app

echo "=== TWITTER/X API SETUP ==="
echo ""
echo "STEP 1: Go to https://developer.x.com/en/portal/dashboard"
echo "STEP 2: Sign up for FREE tier (no credit card needed)"
echo "STEP 3: Create a new App"
echo "  - App name: Bot-Wave Automation"
echo "  - Website: https://botwave.app"
echo "  - Description: AI automation platform for small businesses"
echo "STEP 4: Go to Keys & Tokens tab"
echo "STEP 5: Generate all keys"
echo ""

CREDS_FILE="/home/gringo/.openclaw/workspace/ghost/twitter/.twitter-creds"

read -p "API Key (Consumer Key): " API_KEY
read -p "API Secret (Consumer Secret): " API_SECRET
read -p "Access Token: " ACCESS_TOKEN
read -p "Access Token Secret: " ACCESS_SECRET
read -p "Bearer Token: " BEARER_TOKEN

cat > "$CREDS_FILE" << EOF
# Twitter/X API Credentials — Bot-Wave
# Generated: $(date)
TWITTER_API_KEY=$API_KEY
TWITTER_API_SECRET=$API_SECRET
TWITTER_ACCESS_TOKEN=$ACCESS_TOKEN
TWITTER_ACCESS_SECRET=$ACCESS_SECRET
TWITTER_BEARER_TOKEN=$BEARER_TOKEN
EOF

chmod 600 "$CREDS_FILE"
echo ""
echo "✓ Credentials saved to $CREDS_FILE (chmod 600)"
echo "Test with: twitter-post.sh \"Hello from Bot-Wave\""
