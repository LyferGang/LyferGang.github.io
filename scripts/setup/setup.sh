#!/usr/bin/env bash
#
# Botwave Platform Setup Script
# One-command setup for new machines or fresh clones
#

set -e

BOTWAVE_DIR="$HOME/botwave_organized"
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo "=========================================="
echo "  Botwave Platform Setup"
echo "  AI for Trade Businesses"
echo "=========================================="
echo ""

# Check if we're in the right directory
if [ ! -f "$BOTWAVE_DIR/README.md" ]; then
    echo -e "${RED}Error: Botwave directory not found at $BOTWAVE_DIR${NC}"
    echo "Please ensure you're running this from the correct location."
    exit 1
fi

cd "$BOTWAVE_DIR"

echo "Step 1: Checking prerequisites..."
echo "-----------------------------------"

# Check Python
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}Python 3 is required but not installed.${NC}"
    exit 1
fi

PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
echo -e "${GREEN}✓ Python $PYTHON_VERSION found${NC}"

# Check pip
if ! command -v pip3 &> /dev/null; then
    echo -e "${RED}pip3 is required but not installed.${NC}"
    exit 1
fi
echo -e "${GREEN}✓ pip3 found${NC}"

# Check for required tools
for tool in git curl jq; do
    if command -v $tool &> /dev/null; then
        echo -e "${GREEN}✓ $tool found${NC}"
    else
        echo -e "${YELLOW}⚠ $tool not found (optional)${NC}"
    fi
done

echo ""
echo "Step 2: Setting up Python virtual environment..."
echo "-------------------------------------------------"

if [ ! -d "$BOTWAVE_DIR/.venv" ]; then
    python3 -m venv .venv
    echo -e "${GREEN}✓ Virtual environment created${NC}"
else
    echo -e "${GREEN}✓ Virtual environment already exists${NC}"
fi

# Activate virtual environment
source "$BOTWAVE_DIR/.venv/bin/activate"

echo ""
echo "Step 3: Installing Python dependencies..."
echo "------------------------------------------"

# Create requirements if it doesn't exist
if [ ! -f "$BOTWAVE_DIR/requirements.txt" ]; then
    cat > "$BOTWAVE_DIR/requirements.txt" << 'REQEOF'
# Core dependencies
pyyaml>=6.0
requests>=2.28.0
flask>=2.3.0
flask-cors>=4.0.0

# Database
sqlite3

# Security
cryptography>=40.0.0

# Monitoring
psutil>=5.9.0

# Optional: Telegram bot
python-telegram-bot>=20.0

# Optional: Web scraping
beautifulsoup4>=4.12.0
selenium>=4.9.0

# Optional: API clients
stripe>=5.0.0

# Development
pytest>=7.3.0
black>=23.0.0
REQEOF
fi

pip install -r requirements.txt --quiet
echo -e "${GREEN}✓ Dependencies installed${NC}"

echo ""
echo "Step 4: Setting up configuration..."
echo "------------------------------------"

# Create .env if it doesn't exist
if [ ! -f "$BOTWAVE_DIR/.env" ]; then
    if [ -f "$BOTWAVE_DIR/config/.env.example" ]; then
        cp "$BOTWAVE_DIR/config/.env.example" "$BOTWAVE_DIR/.env"
        echo -e "${YELLOW}⚠ Created .env from template. Please edit with your credentials.${NC}"
    fi
else
    echo -e "${GREEN}✓ .env already exists${NC}"
fi

# Set up trade config
if [ -z "$BOTWAVE_TRADE" ]; then
    echo -e "${YELLOW}⚠ BOTWAVE_TRADE not set. Defaulting to 'plumbing_v1'${NC}"
    export BOTWAVE_TRADE=plumbing_v1
fi

echo -e "${GREEN}✓ Trade set to: $BOTWAVE_TRADE${NC}"

echo ""
echo "Step 5: Creating convenient aliases..."
echo "----------------------------------------"

# Create shell aliases file
ALIAS_FILE="$HOME/.botwave_aliases"
cat > "$ALIAS_FILE" << 'ALIASEOF'
# Botwave Aliases - Source this file in your .bashrc or .zshrc

# Navigation
alias bw='cd ~/botwave_organized'
alias bw-core='cd ~/botwave_organized/src/core'
alias bw-agents='cd ~/botwave_organized/src/agents'
alias bw-docs='cd ~/botwave_organized/docs'
alias bw-scripts='cd ~/botwave_organized/scripts'

# Activation
alias bw-venv='source ~/botwave_organized/.venv/bin/activate'

# Running
alias bw-engine='cd ~/botwave_organized && source .venv/bin/activate && python src/core/botwave_engine.py'
alias bw-orchestrator='cd ~/botwave_organized && source .venv/bin/activate && python src/core/botwave_orchestrator.py'
alias bw-gatekeeper='cd ~/botwave_organized && source .venv/bin/activate && python src/core/gatekeeper.py'

# Utilities
alias bw-status='cat ~/botwave_organized/docs/specs/BOTWAVE_STATUS.md | head -50'
alias bw-logs='tail -f ~/botwave_organized/logs/*.log 2>/dev/null || echo "No logs yet"'
alias bw-test='cd ~/botwave_organized && source .venv/bin/activate && python -m pytest tests/ -v'

# Trade shortcuts
alias bw-plumbing='export BOTWAVE_TRADE=plumbing_v1 && echo "Trade set to: plumbing_v1"'
alias bw-electrical='export BOTWAVE_TRADE=electrical_v1 && echo "Trade set to: electrical_v1"'
alias bw-hvac='export BOTWAVE_TRADE=hvac_v1 && echo "Trade set to: hvac_v1"'

# Deployment
alias bw-deploy='~/botwave_organized/scripts/deploy/botwave_deploy_final1.sh'

ALIASEOF

echo -e "${GREEN}✓ Aliases created at $ALIAS_FILE${NC}"
echo -e "${YELLOW}  Add 'source $ALIAS_FILE' to your .bashrc or .zshrc${NC}"

echo ""
echo "Step 6: Setting up directories..."
echo "----------------------------------"

# Create logs directory
mkdir -p "$BOTWAVE_DIR/logs"

# Create data directory
mkdir -p "$BOTWAVE_DIR/data"

echo -e "${GREEN}✓ Directories set up${NC}"

echo ""
echo "Step 7: Checking GitHub credentials..."
echo "-------------------------------------"

if [ -f "$HOME/.github_token" ] || [ -n "$GITHUB_TOKEN" ]; then
    echo -e "${GREEN}✓ GitHub token found${NC}"
else
    echo -e "${YELLOW}⚠ No GitHub token found. Set GITHUB_TOKEN environment variable.${NC}"
fi

echo ""
echo "Step 8: Checking Cloudflare credentials..."
echo "------------------------------------------"

if [ -f "$HOME/.cloudflare_token" ] || [ -n "$CLOUDFLARE_TOKEN" ]; then
    echo -e "${GREEN}✓ Cloudflare token found${NC}"
else
    echo -e "${YELLOW}⚠ No Cloudflare token found. Set CLOUDFLARE_TOKEN environment variable.${NC}"
fi

echo ""
echo "Step 9: Running basic tests..."
echo "-------------------------------"

if python -c "import yaml; import flask; import requests" 2>/dev/null; then
    echo -e "${GREEN}✓ Core imports working${NC}"
else
    echo -e "${RED}✗ Some imports failed. Check requirements.txt${NC}"
fi

echo ""
echo "=========================================="
echo "  Setup Complete!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "  1. Edit ~/.env with your credentials"
echo "  2. Run: source $ALIAS_FILE"
echo "  3. Start the engine: bw-engine"
echo "  4. Or: cd ~/botwave_organized && python src/core/botwave_engine.py"
echo ""
echo "Documentation:"
echo "  - README: ~/botwave_organized/README.md"
echo "  - Manifest: ~/botwave_organized/BOTWAVE_PROJECT_MANIFEST.md"
echo "  - Usage Guide: ~/botwave_organized/docs/specs/BOTWAVE_USAGE_GUIDE.md"
echo ""
echo "Quick commands after sourcing aliases:"
echo "  bw              # Navigate to botwave directory"
echo "  bw-engine       # Run the main engine"
echo "  bw-plumbing     # Set trade to plumbing"
echo "  bw-status       # View status"
echo ""
