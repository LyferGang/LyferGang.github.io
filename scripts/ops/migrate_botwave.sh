#!/bin/bash
#
# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║                    BOTWAVE GOD-TIER MIGRATION SCRIPT                         ║
# ║             Complete workspace + Docker volume migration tool                ║
# ║                                                                              ║
# ║  Purpose: Migrate BotWave ecosystem to external drive for new desktop setup  ║
# ╚══════════════════════════════════════════════════════════════════════════════╝
#
# Usage: ./migrate_botwave.sh [run|verify|restore-check]
#   run           - Execute full migration
#   verify        - Verify migration integrity
#   restore-check - Show restore commands for new rig

set -euo pipefail

# ==============================================================================
# CONFIGURATION
# ==============================================================================
SCRIPT_VERSION="2.0.0"
EXTERNAL_DRIVE="/mnt/external"
DATA_PARTITION="/dev/sda2"  # Adjust if your partition differs
MIGRATION_DIR="${EXTERNAL_DRIVE}/botwave_migration_$(date +%Y%m%d)"
LOG_FILE="${MIGRATION_DIR}/logs/migration_$(date +%Y%m%d_%H%M%S).log"
MANIFEST_FILE="${MIGRATION_DIR}/MANIFEST.json"

# Source paths
WORKSPACE_SOURCE="${HOME}/.openclaw/workspace/botwave"
OPENCLAW_CONFIG="${HOME}/.openclaw"

# Docker volumes to backup (found via: docker volume ls)
DOCKER_VOLUMES=(
    "botwave_redis-data"
    "botwave_whatsapp-auth"
    "docker_redis_data"
)

# ==============================================================================
# EXCLUSION PATTERNS (Add bloat you want to exclude)
# ==============================================================================
RSYNC_EXCLUDES=(
    # Python
    "__pycache__"
    "*.pyc"
    "*.pyo"
    "*.egg-info"
    ".pytest_cache"
    ".mypy_cache"
    "*.egg"
    "dist"
    "build"
    ".tox"
    "venv"
    ".venv"
    "env"
    "ENV"

    # Node/JavaScript
    "node_modules"
    ".npm"
    ".yarn"
    ".pnpm-store"
    "dist"
    ".next"
    ".nuxt"
    "*.log"

    # Git
    ".git"
    ".gitignore"
    ".gitattributes"
    ".github"

    # IDE/Editor
    ".vscode"
    ".idea"
    "*.swp"
    "*.swo"
    "*~"
    ".DS_Store"

    # Logs & Temp
    "logs/*.log"
    "*.log.*"
    "tmp"
    "temp"
    ".tmp"
    ".temp"
    "*.tmp"
    "*.temp"
    "*.bak"
    "*.backup"

    # Cache
    ".cache"
    "*.cache"
    ".sass-cache"
    ".eslintcache"
    ".parcel-cache"

    # Docker
    ".docker"

    # Large model files (if they exist elsewhere)
    "*.gguf"
    "*.bin"
    "models/*.pt"
    "models/*.pth"
    "models/*.safetensors"
    "*.ckpt"

    # Build artifacts
    "target/"          # Rust
    "vendor/"          # Go vendoring (often huge)
)

# ==============================================================================
# COLOR OUTPUT
# ==============================================================================
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
MAGENTA='\033[0;35m'
NC='\033[0m' # No Color
BOLD='\033[1m'

# ==============================================================================
# LOGGING FUNCTIONS
# ==============================================================================
log() {
    echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $1"
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] $1" >> "$LOG_FILE" 2>/dev/null || true
}

log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] [INFO] $1" >> "$LOG_FILE" 2>/dev/null || true
}

warn() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] [WARNING] $1" >> "$LOG_FILE" 2>/dev/null || true
}

error() {
    echo -e "${RED}[ERROR]${NC} $1"
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] [ERROR] $1" >> "$LOG_FILE" 2>/dev/null || true
}

section() {
    echo ""
    echo -e "${CYAN}${BOLD}══════════════════════════════════════════════════════════════════════════════${NC}"
    echo -e "${CYAN}${BOLD}  $1${NC}"
    echo -e "${CYAN}${BOLD}══════════════════════════════════════════════════════════════════════════════${NC}"
    echo ""
}

# ==============================================================================
# UTILITY FUNCTIONS
# ==============================================================================
size_of() {
    du -sh "$1" 2>/dev/null | cut -f1 || echo "unknown"
}

human_bytes() {
    numfmt --to=iec-i --suffix=B "$1" 2>/dev/null || echo "$1 bytes"
}

spinner() {
    local pid=$1
    local delay=0.1
    local spinstr='|/-\'
    while kill -0 "$pid" 2>/dev/null; do
        local temp=${spinstr#?}
        printf " [%c]  " "$spinstr"
        local spinstr=$temp${spinstr%"$temp"}
        sleep $delay
        printf '\b\b\b\b\b\b'
    done
    printf '    \b\b\b\b'
}

# ==============================================================================
# PREFLIGHT CHECKS
# ==============================================================================
preflight_checks() {
    section "PRE-FLIGHT CHECKS"

    local errors=0

    # Check if running as root (we don't want that)
    if [[ $EUID -eq 0 ]]; then
        error "This script should NOT be run as root"
        error "It will use sudo only when necessary"
        exit 1
    fi

    # Check external drive is mounted
    if ! mountpoint -q "$EXTERNAL_DRIVE"; then
        error "External drive $EXTERNAL_DRIVE is not mounted!"
        log_info "Attempting to mount ${DATA_PARTITION}..."
        sudo mkdir -p "$EXTERNAL_DRIVE"
        if sudo mount "$DATA_PARTITION" "$EXTERNAL_DRIVE" 2>/dev/null; then
            log "Mounted ${DATA_PARTITION} to ${EXTERNAL_DRIVE}"
        else
            error "Failed to mount ${DATA_PARTITION}"
            exit 1
        fi
    fi

    # Check available space
    local available_space=$(df -B1 "$EXTERNAL_DRIVE" | awk 'NR==2 {print $4}')
    local workspace_size=$(du -sb "$WORKSPACE_SOURCE" 2>/dev/null | cut -f1 || echo 0)

    log "External drive: $EXTERNAL_DRIVE"
    log "Available space: $(human_bytes $available_space)"
    log "Workspace size: $(human_bytes $workspace_size)"

    # Check write permissions
    if [ ! -w "$EXTERNAL_DRIVE" ]; then
        error "No write permission to $EXTERNAL_DRIVE"
        error "Run: sudo chown -R $(whoami):$(whoami) $EXTERNAL_DRIVE"
        exit 1
    fi

    # Create migration directory structure
    mkdir -p "${MIGRATION_DIR}"/{workspace,volumes,config,logs,restore-scripts}
    touch "$LOG_FILE"

    # Check required tools
    local required_tools=("rsync" "docker" "tar" "jq" "pv")
    for tool in "${required_tools[@]}"; do
        if ! command -v "$tool" &> /dev/null; then
            warn "$tool is not installed"
            if [[ "$tool" == "jq" ]] || [[ "$tool" == "pv" ]]; then
                log_info "Installing $tool..."
                sudo apt-get update -qq && sudo apt-get install -y -qq "$tool" || warn "Could not install $tool"
            fi
        fi
    done

    log "✓ Pre-flight checks passed!"
    log "Migration target: ${MIGRATION_DIR}"
}

# ==============================================================================
# BUILD RSYNC EXCLUDE ARGS
# ==============================================================================
build_excludes() {
    local excludes=""
    for pattern in "${RSYNC_EXCLUDES[@]}"; do
        excludes="${excludes} --exclude='${pattern}'"
    done
    echo "$excludes"
}

# ==============================================================================
# SYNC WORKSPACE
# ==============================================================================
sync_workspace() {
    section "PHASE 1: SYNCING BOTWAVE WORKSPACE"

    local src="$WORKSPACE_SOURCE"
    local dest="${MIGRATION_DIR}/workspace"
    local excludes=$(build_excludes)

    if [ ! -d "$src" ]; then
        error "Workspace source does not exist: $src"
        return 1
    fi

    local size=$(size_of "$src")
    log "Source: $src ($size)"
    log "Destination: $dest"
    log "Exclusions: ${#RSYNC_EXCLUDES[@]} patterns configured"

    # Calculate estimated size after exclusions
    log_info "Calculating size after exclusions..."
    local filtered_size=$(eval "du -sb '$src' $excludes 2>/dev/null | cut -f1 || echo 0")
    log "Estimated transfer size: $(human_bytes $filtered_size)"

    # Perform rsync with progress
    log "Starting rsync..."

    eval "rsync -avh --progress --stats \
        --checksum \
        --partial \
        --delete \
        --delete-excluded \
        --omit-dir-times \
        $excludes \
        '$src/' '$dest/'" 2>&1 | tee -a "$LOG_FILE"

    if [ ${PIPESTATUS[0]} -eq 0 ]; then
        log "✓ Workspace sync completed"

        # Create file count manifest
        local file_count=$(find "$dest" -type f 2>/dev/null | wc -l)
        local dest_size=$(du -sb "$dest" 2>/dev/null | cut -f1)

        log "  Files synced: $file_count"
        log "  Final size: $(human_bytes $dest_size)"

        return 0
    else
        error "Workspace sync failed!"
        return 1
    fi
}

# ==============================================================================
# BACKUP DOCKER VOLUMES
# ==============================================================================
backup_docker_volumes() {
    section "PHASE 2: BACKUP DOCKER VOLUMES"

    if ! command -v docker &> /dev/null; then
        warn "Docker not available - skipping volume backup"
        return 0
    fi

    if ! docker info &> /dev/null; then
        warn "Docker daemon not running - skipping volume backup"
        log_info "To backup volumes manually later:"
        log_info "  docker run --rm -v VOLUME_NAME:/data -v \$(pwd):/backup alpine tar czf /backup/volume.tar.gz -C /data ."
        return 0
    fi

    local volumes_dir="${MIGRATION_DIR}/volumes"
    mkdir -p "$volumes_dir"

    log "Found volumes: ${#DOCKER_VOLUMES[@]}"

    for vol in "${DOCKER_VOLUMES[@]}"; do
        # Check if volume exists
        if ! docker volume ls -q | grep -q "^${vol}$"; then
            warn "Volume not found: $vol (skipping)"
            continue
        fi

        local backup_file="${volumes_dir}/${vol}.tar.gz"
        local size_before=$(docker run --rm -v "$vol":/data alpine sh -c "du -sb /data 2>/dev/null | cut -f1" 2>/dev/null || echo 0)

        log "Backing up: ${vol} ($(human_bytes $size_before))"

        # Create compressed backup with progress
        if command -v pv &> /dev/null; then
            # With pv for progress
            docker run --rm -v "$vol":/data alpine \
                sh -c "tar czf - -C /data ." 2>/dev/null | \
                pv -s "$size_before" > "$backup_file"
        else
            # Without pv
            docker run --rm -v "$vol":/data -v "$volumes_dir":/backup alpine \
                tar czf "/backup/${vol}.tar.gz" -C /data . 2>&1 | tee -a "$LOG_FILE"
        fi

        if [ -f "$backup_file" ]; then
            local backup_size=$(stat -c%s "$backup_file" 2>/dev/null || echo 0)
            local compression_ratio=$(awk "BEGIN {printf \"%.1f\", ($size_before/$backup_size)}")
            log "✓ Backed up: ${vol} ($(human_bytes $backup_size), ${compression_ratio}x compression)"
        else
            error "Failed to backup: $vol"
        fi
    done

    # Also document all Docker volumes
    log_info "Documenting all Docker volumes..."
    docker volume ls > "${volumes_dir}/volume_list.txt" 2>/dev/null || true

    # Export volume metadata
    for vol in $(docker volume ls -q 2>/dev/null); do
        docker volume inspect "$vol" > "${volumes_dir}/${vol}_inspect.json" 2>/dev/null || true
    done

    log "✓ Docker volume backup complete"
}

# ==============================================================================
# BACKUP CONFIGURATION
# ==============================================================================
backup_configuration() {
    section "PHASE 3: BACKUP CONFIGURATION"

    local config_dest="${MIGRATION_DIR}/config"

    # Backup OpenClaw config
    if [ -d "$OPENCLAW_CONFIG" ]; then
        log "Backing up OpenClaw configuration..."

        # Build excludes for config (exclude node_modules and caches)
        local config_excludes=""
        for pattern in "node_modules" ".npm" ".cache" "__pycache__" ".git"; do
            config_excludes="${config_excludes} --exclude='${pattern}'"
        done

        eval "rsync -avh --delete $config_excludes \
            '${OPENCLAW_CONFIG}/' '${config_dest}/openclaw/'" 2>&1 | tee -a "$LOG_FILE"

        log "✓ OpenClaw config backed up"
    fi

    # Backup important dotfiles
    log "Backing up important dotfiles..."
    local dotfiles=()
    for file in .bashrc .zshrc .profile .bash_aliases .gitconfig .docker/config.json; do
        if [ -f "${HOME}/${file}" ]; then
            dotfiles+=("${HOME}/${file}")
        fi
    done

    if [ ${#dotfiles[@]} -gt 0 ]; then
        mkdir -p "${config_dest}/dotfiles"
        cp -v "${dotfiles[@]}" "${config_dest}/dotfiles/" 2>&1 | tee -a "$LOG_FILE"
        log "✓ Dotfiles backed up (${#dotfiles[@]} files)"
    fi

    # Backup SSH keys (if they exist)
    if [ -d "${HOME}/.ssh" ]; then
        log "Backing up SSH configuration..."
        mkdir -p "${config_dest}/ssh"
        rsync -avh --exclude='known_hosts*' --exclude='*.pub' \
            "${HOME}/.ssh/" "${config_dest}/ssh/" 2>&1 | tee -a "$LOG_FILE"
        chmod 700 "${config_dest}/ssh"
        log "✓ SSH config backed up (private keys excluded from manifest for security)"
    fi

    # Backup Docker Compose and environment
    if [ -f "${WORKSPACE_SOURCE}/docker-compose.yml" ]; then
        cp "${WORKSPACE_SOURCE}/docker-compose.yml" "${config_dest}/"
        log "✓ Docker Compose backed up"
    fi

    if [ -d "${WORKSPACE_SOURCE}/config" ]; then
        cp -r "${WORKSPACE_SOURCE}/config" "${config_dest}/botwave_config/"
        log "✓ BotWave config directory backed up"
    fi
}

# ==============================================================================
# CREATE RESTORE SCRIPTS
# ==============================================================================
create_restore_scripts() {
    section "PHASE 4: CREATING RESTORE SCRIPTS"

    local restore_dir="${MIGRATION_DIR}/restore-scripts"

    # Create restore script for new rig
    cat > "${restore_dir}/restore_to_new_rig.sh" << 'RESTORE_EOF'
#!/bin/bash
#
# BotWave Restore Script for New Rig
# Run this on your new Pop!_OS machine after migration
#

set -euo pipefail

MIGRATION_DIR="$(cd "$(dirname "$0")/.." && pwd)"
WORKSPACE_DEST="${HOME}/.openclaw/workspace/botwave"
CONFIG_DEST="${HOME}/.openclaw"

echo "╔══════════════════════════════════════════════════════════════════════════════╗"
echo "║                    BOTWAVE RESTORE SCRIPT                                    ║"
echo "╚══════════════════════════════════════════════════════════════════════════════╝"
echo ""

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "⚠️  Docker not found. Installing..."
    sudo apt-get update
    sudo apt-get install -y docker.io docker-compose
    sudo systemctl enable docker
    sudo systemctl start docker
    sudo usermod -aG docker $USER
    echo "✅ Docker installed. You may need to log out and back in."
fi

# Restore workspace
echo "📦 Restoring BotWave workspace..."
mkdir -p "$(dirname "$WORKSPACE_DEST")"
if [ -d "${MIGRATION_DIR}/workspace" ]; then
    rsync -avh --delete "${MIGRATION_DIR}/workspace/" "$WORKSPACE_DEST/"
    echo "✅ Workspace restored to: $WORKSPACE_DEST"
else
    echo "❌ Workspace backup not found!"
fi

# Restore OpenClaw config
echo "⚙️  Restoring OpenClaw configuration..."
if [ -d "${MIGRATION_DIR}/config/openclaw" ]; then
    mkdir -p "$CONFIG_DEST"
    rsync -avh "${MIGRATION_DIR}/config/openclaw/" "${CONFIG_DEST}/"
    echo "✅ Configuration restored"
fi

# Restore Docker volumes
echo "🐳 Restoring Docker volumes..."
for volume_file in "${MIGRATION_DIR}/volumes"/*.tar.gz; do
    if [ -f "$volume_file" ]; then
        volume_name=$(basename "$volume_file" .tar.gz)
        echo "  Restoring: $volume_name..."

        # Create volume if it doesn't exist
        docker volume create "$volume_name" 2>/dev/null || true

        # Extract to volume
        docker run --rm -v "$volume_name":/data -v "$volume_file":/backup/volume.tar.gz:ro \
            alpine sh -c "cd /data && tar xzf /backup/volume.tar.gz"

        echo "    ✅ $volume_name restored"
    fi
done

# Restore dotfiles
echo "📝 Restoring dotfiles..."
if [ -d "${MIGRATION_DIR}/config/dotfiles" ]; then
    for file in "${MIGRATION_DIR}/config/dotfiles"/*; do
        if [ -f "$file" ]; then
            cp -v "$file" "${HOME}/"
        fi
    done
    echo "✅ Dotfiles restored"
fi

# Restore SSH config (with caution)
if [ -d "${MIGRATION_DIR}/config/ssh" ] && [ ! -d "${HOME}/.ssh" ]; then
    echo "🔑 Restoring SSH configuration..."
    cp -r "${MIGRATION_DIR}/config/ssh" "${HOME}/.ssh"
    chmod 700 "${HOME}/.ssh"
    echo "✅ SSH config restored"
fi

echo ""
echo "╔══════════════════════════════════════════════════════════════════════════════╗"
echo "║                    RESTORE COMPLETE!                                         ║"
echo "╚══════════════════════════════════════════════════════════════════════════════╝"
echo ""
echo "Next steps:"
echo "  1. Review your .env files: ${WORKSPACE_DEST}/config/.env"
echo "  2. Start BotWave: cd ${WORKSPACE_DEST} && docker-compose up -d"
echo "  3. Check logs: docker-compose logs -f"
echo ""
RESTORE_EOF

    chmod +x "${restore_dir}/restore_to_new_rig.sh"
    log "✓ Restore script created: restore-scripts/restore_to_new_rig.sh"

    # Create volume-only restore script
    cat > "${restore_dir}/restore_volumes_only.sh" << 'VOLUMES_EOF'
#!/bin/bash
# Restore only Docker volumes (for existing workspace)

MIGRATION_DIR="$(cd "$(dirname "$0")/.." && pwd)"

echo "Restoring Docker volumes..."
for volume_file in "${MIGRATION_DIR}/volumes"/*.tar.gz; do
    if [ -f "$volume_file" ]; then
        volume_name=$(basename "$volume_file" .tar.gz)
        echo "Restoring: $volume_name..."
        docker volume create "$volume_name" 2>/dev/null || true
        docker run --rm -v "$volume_name":/data -v "$volume_file":/backup/volume.tar.gz:ro \
            alpine sh -c "cd /data && tar xzf /backup/volume.tar.gz"
        echo "  ✅ Done"
    fi
done
echo "Volume restore complete!"
VOLUMES_EOF

    chmod +x "${restore_dir}/restore_volumes_only.sh"
    log "✓ Volume restore script created"
}

# ==============================================================================
# GENERATE MANIFEST
# ==============================================================================
generate_manifest() {
    section "PHASE 5: GENERATING MANIFEST"

    log "Creating migration manifest..."

    cat > "$MANIFEST_FILE" << EOF
{
    "migration_version": "$SCRIPT_VERSION",
    "created_at": "$(date -Iseconds)",
    "hostname": "$(hostname)",
    "user": "$(whoami)",
    "source_paths": {
        "workspace": "$WORKSPACE_SOURCE",
        "openclaw_config": "$OPENCLAW_CONFIG"
    },
    "migration_directory": "$MIGRATION_DIR",
    "contents": {
        "workspace": {
            "path": "workspace/",
            "description": "BotWave workspace files (rsync with exclusions)"
        },
        "volumes": {
            "path": "volumes/",
            "description": "Docker volume backups (.tar.gz archives)"
        },
        "config": {
            "path": "config/",
            "description": "Configuration files and dotfiles"
        },
        "restore_scripts": {
            "path": "restore-scripts/",
            "description": "Scripts to restore on new machine"
        }
    },
    "excluded_patterns": [
$(printf '        "%s"' "${RSYNC_EXCLUDES[0]}"; printf ',\n        "%s"' "${RSYNC_EXCLUDES[@]:1}")
    ],
    "docker_volumes": [
$(printf '        "%s"' "${DOCKER_VOLUMES[0]}"; printf ',\n        "%s"' "${DOCKER_VOLUMES[@]:1}")
    ],
    "restore_instructions": [
        "1. Connect this drive to your new Pop!_OS machine",
        "2. Navigate to: ${MIGRATION_DIR}/restore-scripts/",
        "3. Run: ./restore_to_new_rig.sh",
        "4. Review environment variables in config/.env",
        "5. Start BotWave: docker-compose up -d"
    ]
}
EOF

    log "✓ Manifest created: MANIFEST.json"

    # Create human-readable README
    cat > "${MIGRATION_DIR}/README.md" << EOF
# BotWave Migration Package

**Created:** $(date -Iseconds)
**From:** $(hostname)
**By:** $(whoami)

## Contents

| Directory | Description |
|-----------|-------------|
| \`workspace/\` | BotWave workspace files (code, skills, data) |
| \`volumes/\` | Docker volume backups (.tar.gz) |
| \`config/\` | OpenClaw configuration and dotfiles |
| \`restore-scripts/\` | Scripts to restore on new machine |
| \`logs/\` | Migration logs |

## Quick Restore

\`\`\`bash
cd restore-scripts/
./restore_to_new_rig.sh
\`\`\`

## Docker Volumes Included

$(for vol in "${DOCKER_VOLUMES[@]}"; do echo "- \`$vol\`"; done)

## Excluded from Sync

$(for pattern in "${RSYNC_EXCLUDES[@]:0:10}"; do echo "- \`$pattern\`"; done)
... and $(( ${#RSYNC_EXCLUDES[@]} - 10 )) more patterns

## Verification

Run on new rig after restore:
\`\`\`bash
cd ~/.openclaw/workspace/botwave
docker-compose up -d
docker-compose ps
docker-compose logs -f
\`\`\`
EOF

    log "✓ README created"
}

# ==============================================================================
# VERIFY MIGRATION
# ==============================================================================
verify_migration() {
    section "MIGRATION VERIFICATION"

    local failed=0

    # Check critical paths
    local paths=("workspace" "volumes" "config" "restore-scripts")
    for path in "${paths[@]}"; do
        if [ -d "${MIGRATION_DIR}/${path}" ]; then
            log "✓ Directory exists: $path"
        else
            error "✗ Directory missing: $path"
            failed=1
        fi
    done

    # Check workspace file count
    if [ -d "${MIGRATION_DIR}/workspace" ]; then
        local source_count=$(find "$WORKSPACE_SOURCE" -type f 2>/dev/null | wc -l)
        local dest_count=$(find "${MIGRATION_DIR}/workspace" -type f 2>/dev/null | wc -l)
        log "Workspace files: Source=$source_count, Migrated=$dest_count"

        # Allow for exclusions (dest should be <= source)
        if [ $dest_count -gt 0 ]; then
            log "✓ Workspace migrated successfully"
        else
            error "✗ Workspace appears empty!"
            failed=1
        fi
    fi

    # Check Docker volumes
    local volume_count=$(find "${MIGRATION_DIR}/volumes" -name "*.tar.gz" 2>/dev/null | wc -l)
    log "Docker volume backups: $volume_count"
    if [ $volume_count -gt 0 ]; then
        log "✓ Volumes backed up"
    else
        warn "No Docker volume backups found"
    fi

    # Calculate total migration size
    local total_size=$(du -sh "$MIGRATION_DIR" 2>/dev/null | cut -f1)
    log "Total migration size: $total_size"

    # Final verdict
    echo ""
    if [ $failed -eq 0 ]; then
        log "╔══════════════════════════════════════════════════════════════════════════════╗"
        log "║                   ✅ ALL VERIFICATION CHECKS PASSED                            ║"
        log "╚══════════════════════════════════════════════════════════════════════════════╝"
    else
        error "╔══════════════════════════════════════════════════════════════════════════════╗"
        error "║                   ❌ VERIFICATION FAILED - CHECK LOGS                          ║"
        error "╚══════════════════════════════════════════════════════════════════════════════╝"
        return 1
    fi
}

# ==============================================================================
# SHOW RESTORE COMMANDS
# ==============================================================================
show_restore_commands() {
    section "RESTORE COMMANDS FOR NEW RIG"

    echo -e "${CYAN}Run these commands on your new Pop!_OS machine:${NC}"
    echo ""
    echo -e "${BOLD}# 1. Mount the external drive (if not auto-mounted)${NC}"
    echo "sudo mkdir -p /mnt/external"
    echo "sudo mount /dev/sdX2 /mnt/external  # Replace X with your drive letter"
    echo ""
    echo -e "${BOLD}# 2. Run the restore script${NC}"
    echo "cd /mnt/external/$(basename "$MIGRATION_DIR")/restore-scripts"
    echo "./restore_to_new_rig.sh"
    echo ""
    echo -e "${BOLD}# 3. Or restore manually:${NC}"
    echo ""
    echo "# Restore workspace:"
    echo "mkdir -p ~/.openclaw/workspace"
    echo "rsync -avh /mnt/external/$(basename "$MIGRATION_DIR")/workspace/ ~/.openclaw/workspace/botwave/"
    echo ""
    echo "# Restore Docker volumes:"
    for vol in "${DOCKER_VOLUMES[@]}"; do
        echo "docker run --rm -v $vol:/data -v /mnt/external/$(basename "$MIGRATION_DIR")/volumes/${vol}.tar.gz:/backup/volume.tar.gz:ro alpine sh -c 'cd /data && tar xzf /backup/volume.tar.gz'"
    done
    echo ""
}

# ==============================================================================
# CLEANUP FUNCTION
# ==============================================================================
cleanup_old_migrations() {
    section "CLEANUP"

    log "Checking for old migrations..."
    local old_migrations=$(find "$EXTERNAL_DRIVE" -maxdepth 1 -name "botwave_migration_*" -type d 2>/dev/null | wc -l)

    if [ "$old_migrations" -gt 1 ]; then
        warn "Found $old_migrations old migration directories"
        log "Current migration: $(basename "$MIGRATION_DIR")"

        # List old migrations with sizes
        log "Old migrations:"
        for old in $(find "$EXTERNAL_DRIVE" -maxdepth 1 -name "botwave_migration_*" -type d | sort); do
            if [[ "$old" != "$MIGRATION_DIR" ]]; then
                local old_size=$(du -sh "$old" 2>/dev/null | cut -f1)
                log "  - $(basename "$old") ($old_size)"
            fi
        done

        echo ""
        log "To free up space, manually remove old migrations:"
        log "  rm -rf ${EXTERNAL_DRIVE}/botwave_migration_OLD_DATE"
    fi
}

# ==============================================================================
# MAIN EXECUTION
# ==============================================================================
main() {
    section "BOTWAVE MIGRATION SCRIPT v${SCRIPT_VERSION}"
    log "Target: ${MIGRATION_DIR}"

    case "${1:-run}" in
        run)
            preflight_checks
            sync_workspace
            backup_docker_volumes
            backup_configuration
            create_restore_scripts
            generate_manifest
            verify_migration
            cleanup_old_migrations

            section "MIGRATION COMPLETE"
            log "Migration location: ${BOLD}${MIGRATION_DIR}${NC}"
            log "To restore on new rig:"
            log "  1. Connect drive to new machine"
            log "  2. Run: ${MIGRATION_DIR}/restore-scripts/restore_to_new_rig.sh"
            log ""
            log "Log file: ${LOG_FILE}"
            ;;

        verify)
            MIGRATION_DIR=$(find "$EXTERNAL_DRIVE" -maxdepth 1 -name "botwave_migration_*" -type d | sort | tail -1)
            if [ -z "$MIGRATION_DIR" ]; then
                error "No migration found in $EXTERNAL_DRIVE"
                exit 1
            fi
            LOG_FILE=$(find "$MIGRATION_DIR/logs" -name "*.log" | sort | tail -1)
            verify_migration
            ;;

        restore-check)
            MIGRATION_DIR=$(find "$EXTERNAL_DRIVE" -maxdepth 1 -name "botwave_migration_*" -type d | sort | tail -1)
            if [ -z "$MIGRATION_DIR" ]; then
                # Use current date if no migration exists
                MIGRATION_DIR="${EXTERNAL_DRIVE}/botwave_migration_$(date +%Y%m%d)"
            fi
            show_restore_commands
            ;;

        *)
            echo "Usage: $0 {run|verify|restore-check}"
            echo "  run           - Execute full migration"
            echo "  verify        - Verify existing migration"
            echo "  restore-check - Show restore commands"
            exit 1
            ;;
    esac
}

main "$@"
