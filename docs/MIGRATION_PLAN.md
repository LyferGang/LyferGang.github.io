# Botwave Migration and Deduplication Plan

**Version:** 1.0
**Date:** April 6, 2026
**Scope:** Consolidate 1.5+ GB of scattered Botwave files into organized structure

---

## Current State

### Source Directories (Total: ~1.6 GB)

| Directory | Size | Priority | Status |
|-----------|------|----------|--------|
| `/home/gringo/Botwave1904/` | **1.5 GB** | HIGH | Contains 890MB `botwave/` + 594MB `fleet-commander-app/` |
| `/home/gringo/Documents/BOTWAVE/` | ~5 MB | HIGH | Full platform with docs |
| `/home/gringo/Documents/botwave copilot/` | **4.7 MB** | HIGH | Copilot finals with extracted duplicates |
| `/home/gringo/Documents/Botwave V1.0/` | ~3 MB | MEDIUM | Version 1.0 platform |
| `/home/gringo/botwave_new/` | 488 KB | MEDIUM | Newer version |
| `/home/gringo/botwave_release/` | 452 KB | MEDIUM | Release builds |
| `/home/gringo/Projects/botwave/` | 136 KB | MEDIUM | Agent system |
| Others | ~10 MB | LOW | Scattered configs, proposals |

### Target Directory
**`/home/gringo/botwave_organized/`** (7.8 MB - already organized)

---

## Migration Strategy

### Phase 1: Inventory and Analysis (Day 1)

#### Step 1.1: Analyze Botwave1904 (1.5 GB)
```bash
# Check what's taking space
du -sh /home/gringo/Botwave1904/*/

# Likely large items to investigate:
# - node_modules/ directories
# - .git/ repositories
# - Build artifacts
# - Duplicate media files
# - Old backups
```

**Action:** Determine if this is unique content or old builds

#### Step 1.2: Identify Unique vs Duplicate Content

| Content Type | Source Location | Target Location | Action |
|--------------|-----------------|-----------------|--------|
| Core Python | `Documents/BOTWAVE/src/` | `botwave_organized/src/` | Compare versions |
| Dashboard | Multiple locations | `botwave_organized/dashboard/` | Keep newest |
| Documentation | Multiple locations | `botwave_organized/docs/` | Merge unique content |
| Configs | Multiple locations | `botwave_organized/config/` | Consolidate |
| Archives | `botwave copilot/finals/*.zip` | Keep only in organized | Extract unique only |

### Phase 2: Secure Credentials (Day 1 - CRITICAL)

**Files to Move Immediately:**

| File | Destination | Reason |
|------|-------------|--------|
| `Documents/notes/xapi.txt` | `~/.secrets/botwave/` | Contains API token |
| `Documents/notes/Sgk.txt` | `~/.secrets/botwave/` | May contain credentials |
| `Documents/notes/Apiiii.txt` | `~/.secrets/botwave/` | Unknown API content |
| `Documents/notes/*.txt` | Review each | Secure any credential files |

**Commands:**
```bash
mkdir -p ~/.secrets/botwave
chmod 700 ~/.secrets ~/.secrets/botwave
mv ~/Documents/notes/*.txt ~/.secrets/botwave/
chmod 600 ~/.secrets/botwave/*.txt
```

### Phase 3: Remove Duplicates (Day 2)

#### 3.1: Extracted Directories (Safe to Remove)

**Duplicate extracted directories** - keep ZIPs only:

```bash
# These are extracted from ZIPs already in organized/
rm -rf "/home/gringo/Documents/botwave copilot/finals/extracted3"
rm -rf "/home/gringo/Documents/botwave copilot/finals/extracted4"
rm -rf "/home/gringo/Documents/botwave copilot/finals/extracted5"
rm -rf "/home/gringo/Documents/botwave copilot/finals/extracted6"
rm -rf "/home/gringo/Documents/botwave copilot/finals/extracted7"
```

**Space Saved:** ~15-20 MB

#### 3.2: Old Release Directories

```bash
# Archive and remove old releases
mkdir -p ~/Archives

tar -czf ~/Archives/botwave_release_20260406.tar.gz ~/botwave_release
tar -czf ~/Archives/botwave-release-20260405_20260406.tar.gz ~/botwave-release-20260405

rm -rf ~/botwave_release ~/botwave-release-20260405
```

**Space Saved:** ~900 KB

### Phase 4: Consolidate Unique Content (Day 2-3)

#### 4.1: Merge Documents Directories

**Priority Merge Order:**

1. **`Documents/BOTWAVE/`** → `botwave_organized/`
   - Check for newer versions of existing files
   - Merge unique documentation
   - Compare configs for differences

2. **`Documents/Botwave V1.0/`** → `botwave_organized/`
   - Archive if older than organized version
   - Extract any unique features

3. **`Projects/botwave/`** → `botwave_organized/`
   - Contains hub.js - may be unique
   - Check agent system architecture

#### 4.2: Process Botwave1904 (1.5 GB)

**Investigation Steps:**

```bash
cd /home/gringo/Botwave1904

# Find large subdirectories
du -sh */ | sort -hr | head -20

# Check for node_modules (can be deleted)
find . -name "node_modules" -type d | head -10

# Check for .git directories
du -sh */.git 2>/dev/null | head -10

# Identify media files
find . -name "*.mp4" -o -name "*.mov" -o -name "*.avi" | wc -l
```

**Decision Tree:**

```
Is content in Botwave1904?
├── Is it in botwave_organized/?
│   ├── YES → Archive or Delete
│   └── NO → Move to organized/
├── Is it a build artifact?
│   ├── YES → Delete (reproducible)
│   └── NO → Review
└── Is it node_modules/?
    ├── YES → Delete (reinstallable)
    └── NO → Keep
```

### Phase 5: Final Consolidation (Day 3)

#### 5.1: Update Master Inventory

After migration, update:
- `BOTWAVE_PROJECT_MANIFEST.md`
- `README.md`
- `CONSOLIDATION_PLAN.md`

#### 5.2: Create Archive Package

```bash
# Create final archive of all old directories
tar -czf ~/Archives/botwave_legacy_20260406.tar.gz \
  ~/Botwave1904 \
  ~/Documents/BOTWAVE \
  ~/Documents/Botwave\ V1.0 \
  ~/botwave_new \
  ~/botwave_release \
  ~/botwave-release-20260405
```

#### 5.3: Verification

```bash
# Verify organized directory is complete
ls -la ~/botwave_organized/

# Check for any remaining duplicates
find ~/botwave_organized -name "*.py" | wc -l
find ~/botwave_organized -name "*.md" | wc -l

# Verify git status
cd ~/botwave_organized && git status
```

---

## Deduplication Commands

### Quick Reference

```bash
# 1. Find duplicate Python files by content
find ~/Documents -name "*.py" -exec md5sum {} + | sort | uniq -d -w32

# 2. Find duplicate config files
find ~/Documents -name "*.yaml" -o -name "*.json" | xargs md5sum | sort | uniq -d -w32

# 3. List largest files
find ~/Botwave1904 -type f -size +10M | head -20

# 4. Count files by type
echo "Python: $(find ~/Botwave1904 -name '*.py' | wc -l)"
echo "Markdown: $(find ~/Botwave1904 -name '*.md' | wc -l)"
echo "JSON: $(find ~/Botwave1904 -name '*.json' | wc -l)"

# 5. Check for credentials in remaining files
grep -r "sk-ant\|sk-or\|ghp_\|gsk_\|cfat_" ~/Documents --include="*.py" --include="*.json" --include="*.md" 2>/dev/null
```

---

## Expected Outcomes

### Before Migration
- **Total Size:** ~1.6 GB
- **Locations:** 25+ directories
- **Duplicates:** High (extracted ZIPs, multiple versions)
- **Security Risk:** Credentials in Documents/

### After Migration
- **Primary:** `botwave_organized/` (~8 MB)
- **Archive:** `~/Archives/` (compressed legacy)
- **Secrets:** `~/.secrets/botwave/` (secured)
- **Cleanup:** Remove ~1.5 GB of duplicates/old builds

### Space Savings
- **Estimated Cleanup:** 1.5 GB
- **Archive Size:** ~500 MB (compressed)
- **Net Savings:** ~1 GB

---

## Risk Mitigation

| Risk | Mitigation |
|------|------------|
| Delete unique content | Verify in botwave_organized first |
| Lose credential files | Secure before any cleanup |
| Break working code | Test botwave_organized before deleting sources |
| Archive corruption | Verify archive before deleting source |

---

## Success Criteria

- [ ] All credentials secured in `~/.secrets/`
- [ ] Botwave1904 analyzed and processed
- [ ] Extracted directories removed
- [ ] Unique content merged to organized/
- [ ] Archives created and verified
- [ ] Old directories removed
- [ ] GitHub repo updated
- [ ] botwave.app deployment verified

---

## Timeline

| Phase | Duration | Tasks |
|-------|----------|-------|
| Day 1 | 4 hours | Inventory, credential security, Botwave1904 analysis |
| Day 2 | 6 hours | Remove duplicates, consolidate unique content |
| Day 3 | 4 hours | Final verification, archive creation, cleanup |

**Total:** ~14 hours over 3 days

---

**Plan Status:** Ready to execute
**Next Step:** Begin Phase 1 - Analyze Botwave1904 content
