#!/bin/bash
# ============================================================
# CONTENT ENGINE — Template-Based Content Generator
# Generates social posts, blogs, emails from templates
# Uses AI router ONLY to fill in the creative variable — not to think
#
# Usage:
#   content tweet                — Random tweet from template
#   content tip                  — AI tip of the day
#   content blog "topic"         — Blog post outline
#   content email "lead name"    — Nurture email
#   content proof                — Social proof post
#   content promo "product"      — Product promotion
#   content hook                 — Attention-grabbing hook
#   content thread "topic"       — Twitter/Telegram thread
#
# Bot-Wave Pipeline Method — generate once, reuse forever
# ============================================================

set -euo pipefail
ROUTER="$HOME/.openclaw/scripts/ai-router.sh"

# Day of week for rotation
DOW=$(date +%u)  # 1=Monday, 7=Sunday
HOUR=$(date +%H)
DATE=$(date +"%B %d, %Y")

# --- TEMPLATE LIBRARY ---

cmd_tweet() {
    # Rotate tweet types by day of week
    local templates=(
        "Share a quick AI automation tip that a plumber or electrician could use today. One sentence, punchy, end with a CTA to try Captain Obvious bot @CaptainObvious_bot. No hashtags."
        "Write a bold statement about why blue collar workers should be using AI right now. Controversial but true. Under 200 characters."
        "Write a 'did you know' fact about AI that would surprise someone who thinks AI is only for tech companies. Keep it real and relatable."
        "Write a short testimonial-style post: 'Before AI, I spent X hours on Y. Now it takes Z minutes.' Make it relatable to a small business owner."
        "Write a challenge post: 'I bet you can't name 3 things AI can do for your business. Drop your guesses below.' Engaging and casual."
        "Write a comparison: 'Hiring a VA: $2000/month. My AI bot: $9/month. Same results.' Make it punchy."
        "Write a motivational post about a plumber who learned AI in 48 hours and built 13 bots. Inspiring but not cheesy."
    )
    local idx=$((DOW - 1))
    local prompt="${templates[$idx]}"
    bash "$ROUTER" --fast --system "You are a social media copywriter for Bot-Wave, an AI automation brand. Write for blue collar workers and small business owners. Never use hashtags. Never mention specific AI model names. Keep it under 280 characters." "$prompt"
}

cmd_tip() {
    local topics=(
        "Give a practical AI tip about automating customer responses for a small service business"
        "Give a tip about using free AI tools to create social media content without paying for designers"
        "Give a tip about setting up an AI chatbot for lead capture on Telegram"
        "Give a tip about using AI to write professional emails and quotes faster"
        "Give a tip about automating appointment reminders with AI"
        "Give a tip about using AI to analyze your business data and find trends"
        "Give a tip about running AI locally on your own computer for free"
    )
    local idx=$((DOW - 1))
    echo "🎯 AI Tip of the Day — $DATE"
    echo ""
    bash "$ROUTER" --fast --system "You are writing an 'AI Tip of the Day' for Bot-Wave's Telegram channel. The audience is blue collar workers and small business owners with zero tech background. Give ONE specific, actionable tip they can implement TODAY. Keep it under 100 words. End with 'Try it free: @CaptainObvious_bot'" "${topics[$idx]}"
}

cmd_blog() {
    local topic="${1:-AI automation for small businesses}"
    echo "# Blog Post: $topic"
    echo "Generated: $DATE"
    echo ""
    bash "$ROUTER" --smart --system "You are a blog writer for Bot-Wave. Write for blue collar workers. No jargon. Practical examples. Include a CTA to https://zombie760.github.io at the end. Never mention specific AI model names. Use markdown formatting." "Write a 500-word blog post about: $topic. Include an attention-grabbing headline, 3-5 subheadings, practical tips, and end with a call to action."
}

cmd_email() {
    local name="${1:-there}"
    local day_templates=(
        "Write a welcome email. Introduce Bot-Wave, mention the free Captain Obvious bot, and set expectations for what's coming."
        "Write a value email sharing 3 quick wins someone can get with AI automation this week. No selling, just value."
        "Write a story email about a plumber who learned AI in 48 hours. Make it inspiring and relatable."
        "Write an email showing the math: AI bot at $9/mo vs hiring help. Include specific time savings."
        "Write a soft-sell email about the Rookie tier ($9/mo). Focus on what they'll get, not what it costs."
        "Write a case study email: 'How a contractor automated his follow-ups and doubled repeat business.'"
        "Write a final nudge email with a time-sensitive offer. Create urgency but don't be sleazy."
    )
    local idx=$(( ($(date +%j) % 7) ))
    bash "$ROUTER" --smart --system "You are writing a nurture email for Bot-Wave's drip sequence. Recipient name: $name. Tone: friendly, direct, blue-collar relatable. Never mention specific AI model names. Keep under 200 words. Include one clear CTA." "${day_templates[$idx]}"
}

cmd_proof() {
    local stats=(
        "9 automated bots running 24/7 generating content, leads, and revenue on autopilot"
        "200+ API calls per day across 5 providers — total cost: $0.00/month"
        "13 AI bots built in 48 hours by a plumber with zero coding experience"
        "Content posted to 4 platforms automatically while the owner sleeps"
        "Lead nurture sequences running on autopilot — personalized messages at scale"
        "Full pentest toolkit automated with one-word commands"
        "Revenue tracking, customer support, and content creation — all AI-powered"
    )
    local idx=$(( ($(date +%j) % ${#stats[@]}) ))
    echo "📊 Automation Stats — $DATE"
    echo ""
    echo "${stats[$idx]}"
    echo ""
    echo "Built with Bot-Wave. AI For The Rest of Us."
    echo "Try it free: @CaptainObvious_bot"
}

cmd_promo() {
    local product="${1:-Rookie tier}"
    bash "$ROUTER" --fast --system "You are writing a product promotion for Bot-Wave's Telegram channel. Be persuasive but not pushy. Include pricing. End with a link to https://zombie760.github.io/#pricing. Never mention specific AI model names. Under 150 words." "Write a promotional post for: $product. Highlight the top 3 benefits and include a clear CTA."
}

cmd_hook() {
    local hooks=(
        "I spent $0 on AI this month. My competitors spent thousands. We got the same results."
        "A plumber built 13 AI bots in 48 hours. What's your excuse?"
        "The tech world built AI for themselves. We're bringing it to everyone else."
        "Your competitor is using AI. You're not. Guess who's winning?"
        "I automated my entire business for less than a Netflix subscription."
        "They told me AI was for programmers. I'm a plumber."
        "100% free secured AI. Ask me how."
    )
    local idx=$(( RANDOM % ${#hooks[@]} ))
    echo "${hooks[$idx]}"
}

cmd_thread() {
    local topic="${1:-Why blue collar workers need AI}"
    bash "$ROUTER" --smart --system "You are writing a Twitter/Telegram thread for Bot-Wave. Write 5-7 connected posts (each under 280 chars). Number them 1/ through 7/. Make it a compelling narrative. End with a CTA to @CaptainObvious_bot. Never mention specific AI model names." "Write a thread about: $topic"
}

# --- MAIN ---
case "${1:-help}" in
    tweet)    cmd_tweet ;;
    tip)      cmd_tip ;;
    blog)     shift; cmd_blog "$@" ;;
    email)    shift; cmd_email "$@" ;;
    proof)    cmd_proof ;;
    promo)    shift; cmd_promo "$@" ;;
    hook)     cmd_hook ;;
    thread)   shift; cmd_thread "$@" ;;
    help|*)
        echo "Content Engine — Template-Based Content Generator"
        echo ""
        echo "  content tweet              — Social media post (rotates daily)"
        echo "  content tip                — AI tip of the day"
        echo "  content blog 'topic'       — Blog post (500 words)"
        echo "  content email 'name'       — Nurture email (rotates by day)"
        echo "  content proof              — Social proof stats post"
        echo "  content promo 'product'    — Product promotion"
        echo "  content hook               — Random attention-grabbing hook"
        echo "  content thread 'topic'     — 5-7 post thread"
        ;;
esac
