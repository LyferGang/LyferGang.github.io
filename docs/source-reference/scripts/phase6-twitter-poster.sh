#!/bin/bash
echo "=== PHASE 6: TWITTER AUTO-POSTER ==="

# ---- STOP GATEWAY ----
echo "--- Stopping gateway ---"
systemctl --user stop openclaw-gateway 2>/dev/null && echo "  Stopped" || echo "  Already stopped"
sleep 1

# ---- CREATE TWITTER POSTER SCRIPT ----
echo "--- Creating Twitter poster infrastructure ---"
mkdir -p /home/gringo/.openclaw/workspace/ghost/twitter

# Twitter posting script (uses X API v2 Free Tier)
cat > /home/gringo/.openclaw/scripts/twitter-post.sh << 'TWSCRIPT'
#!/bin/bash
# Twitter Auto-Poster for Bot-Wave
# Uses X API v2 Free Tier (50 posts/day)
# Usage: twitter-post.sh "Your tweet text here"

TWEET_TEXT="$1"
if [ -z "$TWEET_TEXT" ]; then
  echo "Usage: twitter-post.sh \"tweet text\""
  exit 1
fi

# Load Twitter credentials
source /home/gringo/.openclaw/workspace/ghost/twitter/.twitter-creds 2>/dev/null
if [ -z "$TWITTER_BEARER_TOKEN" ]; then
  echo "ERROR: Twitter credentials not configured."
  echo "Run: twitter-setup.sh to configure"
  exit 1
fi

# Post via X API v2
RESPONSE=$(curl -s -X POST "https://api.twitter.com/2/tweets" \
  -H "Authorization: Bearer ${TWITTER_BEARER_TOKEN}" \
  -H "Content-Type: application/json" \
  -d "{\"text\": \"$(echo "$TWEET_TEXT" | sed 's/"/\\"/g')\"}")

# Check result
echo "$RESPONSE" | python3 -c "
import sys, json
try:
    d = json.load(sys.stdin)
    if 'data' in d:
        print(f'POSTED: https://x.com/i/status/{d[\"data\"][\"id\"]}')
    else:
        print(f'ERROR: {d.get(\"detail\", d.get(\"title\", json.dumps(d)))}')
except:
    print('ERROR: Could not parse response')
" 2>/dev/null
TWSCRIPT
chmod +x /home/gringo/.openclaw/scripts/twitter-post.sh

# Twitter setup script
cat > /home/gringo/.openclaw/scripts/twitter-setup.sh << 'SETUPSCRIPT'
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
SETUPSCRIPT
chmod +x /home/gringo/.openclaw/scripts/twitter-setup.sh

# OAuth 1.0a posting script (needed for user-context tweets)
cat > /home/gringo/.openclaw/scripts/twitter-post-oauth.py << 'PYTWEET'
#!/usr/bin/env python3
"""
Twitter/X Auto-Poster using OAuth 1.0a (User Context)
Free Tier: 50 tweets/day
Usage: python3 twitter-post-oauth.py "Your tweet text"
"""
import sys, os, json, time, hmac, hashlib, base64, urllib.parse, urllib.request

CREDS_FILE = os.path.expanduser("~/.openclaw/workspace/ghost/twitter/.twitter-creds")

def load_creds():
    creds = {}
    with open(CREDS_FILE) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                k, v = line.split('=', 1)
                creds[k.strip()] = v.strip()
    return creds

def percent_encode(s):
    return urllib.parse.quote(str(s), safe='')

def generate_oauth_signature(method, url, params, consumer_secret, token_secret):
    sorted_params = '&'.join(f'{percent_encode(k)}={percent_encode(v)}' for k, v in sorted(params.items()))
    base_string = f'{method}&{percent_encode(url)}&{percent_encode(sorted_params)}'
    signing_key = f'{percent_encode(consumer_secret)}&{percent_encode(token_secret)}'
    signature = base64.b64encode(hmac.new(signing_key.encode(), base_string.encode(), hashlib.sha256).digest()).decode()
    return signature

def post_tweet(text):
    creds = load_creds()
    url = "https://api.twitter.com/2/tweets"
    
    oauth_params = {
        'oauth_consumer_key': creds['TWITTER_API_KEY'],
        'oauth_nonce': base64.b64encode(os.urandom(32)).decode().replace('=','').replace('+','').replace('/',''),
        'oauth_signature_method': 'HMAC-SHA256',
        'oauth_timestamp': str(int(time.time())),
        'oauth_token': creds['TWITTER_ACCESS_TOKEN'],
        'oauth_version': '1.0'
    }
    
    signature = generate_oauth_signature('POST', url, oauth_params, creds['TWITTER_API_SECRET'], creds['TWITTER_ACCESS_SECRET'])
    oauth_params['oauth_signature'] = signature
    
    auth_header = 'OAuth ' + ', '.join(f'{percent_encode(k)}="{percent_encode(v)}"' for k, v in sorted(oauth_params.items()))
    
    data = json.dumps({"text": text}).encode()
    req = urllib.request.Request(url, data=data, method='POST')
    req.add_header('Authorization', auth_header)
    req.add_header('Content-Type', 'application/json')
    
    try:
        with urllib.request.urlopen(req) as resp:
            result = json.loads(resp.read())
            if 'data' in result:
                print(f"POSTED: https://x.com/i/status/{result['data']['id']}")
                return True
    except urllib.error.HTTPError as e:
        error_body = e.read().decode()
        print(f"ERROR {e.code}: {error_body}")
    except Exception as e:
        print(f"ERROR: {e}")
    return False

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python3 twitter-post-oauth.py \"Your tweet\"")
        sys.exit(1)
    post_tweet(sys.argv[1])
PYTWEET
chmod +x /home/gringo/.openclaw/scripts/twitter-post-oauth.py

echo "  ✓ twitter-post.sh (Bearer token method)"
echo "  ✓ twitter-post-oauth.py (OAuth 1.0a method)"
echo "  ✓ twitter-setup.sh (interactive credential setup)"

# ---- ADD TWITTER CRON JOB ----
echo ""
echo "--- Adding Twitter auto-post cron job ---"
python3 << 'PYINJECT'
import json, uuid, time

with open("/home/gringo/.openclaw/cron/jobs.json") as f:
    cron = json.load(f)

now_ms = int(time.time() * 1000)

# Check if twitter job already exists
for job in cron["jobs"]:
    if job["name"] == "twitter-auto-poster":
        print("  Twitter job already exists, updating...")
        cron["jobs"].remove(job)
        break

twitter_job = {
    "id": str(uuid.uuid4()),
    "name": "twitter-auto-poster",
    "description": "3x daily — Ghost writes and queues Twitter posts (9am, 1pm, 6pm)",
    "enabled": True,
    "createdAtMs": now_ms,
    "updatedAtMs": now_ms,
    "schedule": {
        "kind": "cron",
        "expr": "0 9,13,18 * * *"
    },
    "sessionTarget": "isolated",
    "wakeMode": "now",
    "payload": {
        "kind": "agentTurn",
        "message": """Twitter Auto-Poster for Bot-Wave. You fire 3x daily (9am, 1pm, 6pm).

YOUR JOB: Write ONE tweet per firing, ready to post.

ROTATION:
- 9am: VALUE tweet — genuine AI tip or insight. Build trust. No selling.
- 1pm: STORY tweet — founder angle, behind-the-scenes, real numbers.
- 6pm: PITCH tweet — specific product, price, CTA to botwave.app.

RULES:
- Under 280 chars ALWAYS
- Include botwave.app link on pitch tweets
- Use real numbers (15 agents, 17 cron jobs, $0 API cost, 90+ daily actions)
- Sound like a founder, not a marketer
- Use web_search for a trending topic to hook into when possible
- Stripe-safe language only (never hacker/exploit/attack)
- ONE tweet per firing. Quality > quantity.

FORMATS:
VALUE: "[Genuine tip]\n\n[Brief elaboration]\n\nMore at botwave.app"
STORY: "[Hook about the journey]\n\n[Real detail]\n\n#AI #Automation"
PITCH: "[Pain point → solution → price]\n\nbotwave.app"

Brand: Bot-Wave — built by a founder, not a corporation. 15 AI agents. $0/mo operating cost. Open source tools, premium configuration.""",
        "model": "groq/llama-3.3-70b-versatile",
        "timeoutSeconds": 300
    },
    "delivery": {
        "mode": "announce",
        "channel": "telegram",
        "to": "8711428786"
    },
    "state": {
        "lastRunAtMs": None,
        "lastRunStatus": None,
        "lastStatus": None,
        "consecutiveErrors": 0
    }
}

cron["jobs"].append(twitter_job)

with open("/home/gringo/.openclaw/cron/jobs.json", "w") as f:
    json.dump(cron, f, indent=2)
    f.write("\n")

print(f"  ✓ Twitter auto-poster added (9am, 1pm, 6pm)")
print(f"  Total cron jobs: {len(cron['jobs'])}")
PYINJECT

# ---- UPDATE GHOST SOUL WITH TWITTER CAPABILITIES ----
echo ""
echo "--- Updating Ghost SOUL.md with Twitter posting ---"
cat >> /home/gringo/.openclaw/workspace/ghost/SOUL.md << 'GHOSTADD'

## Twitter/X Posting
When generating Twitter content:
- ALWAYS under 280 characters
- Include botwave.app on pitch tweets
- Use trending topics as hooks when available
- Sound like a real founder, never corporate
- Real numbers only: 15 agents, 17 cron jobs, $0/mo, 90+ daily actions
- 3x daily rotation: VALUE (9am) → STORY (1pm) → PITCH (6pm)

## Output Format for Twitter
Deliver tweets in this exact format so they can be auto-posted:
```
TWEET:
[the actual tweet text, under 280 chars]
```
GHOSTADD
echo "  ✓ Ghost SOUL.md updated with Twitter capabilities"

# ---- RESTART GATEWAY ----
echo ""
echo "--- Restarting gateway ---"
systemctl --user start openclaw-gateway
sleep 2
echo "  Gateway: $(systemctl --user is-active openclaw-gateway 2>/dev/null)"

echo ""
echo "=== PHASE 6 COMPLETE ==="
echo ""
echo "TWITTER POSTING READY:"
echo "  Scripts: ~/.openclaw/scripts/twitter-post.sh (bash)"
echo "           ~/.openclaw/scripts/twitter-post-oauth.py (python)"
echo "           ~/.openclaw/scripts/twitter-setup.sh (credential setup)"
echo "  Cron: twitter-auto-poster (9am, 1pm, 6pm → tweets to your DM for review)"
echo ""
echo "NEXT STEP:"
echo "  1. Run: bash ~/.openclaw/scripts/twitter-setup.sh"
echo "  2. Enter your X API credentials"
echo "  3. Test: bash ~/.openclaw/scripts/twitter-post.sh 'Hello from Bot-Wave'"
echo ""
echo "TOTAL CRON JOBS: $(python3 -c 'import json; print(len(json.load(open("/home/gringo/.openclaw/cron/jobs.json"))["jobs"]))')"
