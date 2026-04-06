#!/bin/bash
# Twitter Auto-Poster for Bot-Wave — OAuth 1.0a
# Usage: twitter-post.sh "Your tweet text here"
TWEET_TEXT="$1"
if [ -z "$TWEET_TEXT" ]; then
  echo "Usage: twitter-post.sh \"tweet text\""
  exit 1
fi
python3 /home/gringo/.openclaw/scripts/twitter-post-oauth.py "$TWEET_TEXT"
