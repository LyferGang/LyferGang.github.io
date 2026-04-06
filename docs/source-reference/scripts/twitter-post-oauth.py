#!/usr/bin/env python3
"""Twitter/X Auto-Poster — OAuth 1.0a (User Context). Free Tier: 50 tweets/day."""
import os, sys, json, time, hmac, hashlib, base64, urllib.parse, urllib.request, secrets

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

def create_oauth_signature(method, url, oauth_params, consumer_secret, token_secret):
    sorted_params = '&'.join(f'{percent_encode(k)}={percent_encode(v)}' for k, v in sorted(oauth_params.items()))
    base_string = f'{method}&{percent_encode(url)}&{percent_encode(sorted_params)}'
    signing_key = f'{percent_encode(consumer_secret)}&{percent_encode(token_secret)}'
    return base64.b64encode(hmac.new(signing_key.encode(), base_string.encode(), hashlib.sha1).digest()).decode()

def post_tweet(text):
    creds = load_creds()
    url = "https://api.twitter.com/2/tweets"
    oauth_params = {
        'oauth_consumer_key': creds['TWITTER_API_KEY'],
        'oauth_nonce': secrets.token_hex(16),
        'oauth_signature_method': 'HMAC-SHA1',
        'oauth_timestamp': str(int(time.time())),
        'oauth_token': creds['TWITTER_ACCESS_TOKEN'],
        'oauth_version': '1.0'
    }
    oauth_params['oauth_signature'] = create_oauth_signature('POST', url, oauth_params, creds['TWITTER_API_SECRET'], creds['TWITTER_ACCESS_SECRET'])
    auth_header = 'OAuth ' + ', '.join(f'{percent_encode(k)}="{percent_encode(v)}"' for k, v in sorted(oauth_params.items()))
    
    data = json.dumps({"text": text}).encode()
    req = urllib.request.Request(url, data=data, method='POST')
    req.add_header('Authorization', auth_header)
    req.add_header('Content-Type', 'application/json')
    req.add_header('User-Agent', 'BotWave/1.0')
    
    try:
        with urllib.request.urlopen(req) as resp:
            result = json.loads(resp.read())
            if 'data' in result:
                print(f"POSTED: https://x.com/i/status/{result['data']['id']}")
                return True
    except urllib.error.HTTPError as e:
        print(f"HTTP {e.code}: {e.read().decode()}")
    except Exception as e:
        print(f"ERROR: {e}")
    return False

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python3 twitter-post-oauth.py \"Your tweet\"")
        sys.exit(1)
    post_tweet(sys.argv[1])
