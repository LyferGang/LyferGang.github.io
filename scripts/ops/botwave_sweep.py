#!/usr/bin/env python3
"""
Botwave Surgical Sweep & Business Audit
========================================
Comprehensive analysis of all Botwave content and OpenClaw setup
"""

import os
import json
import subprocess
from pathlib import Path
from datetime import datetime
from collections import defaultdict

# Configuration
HOME = Path("/home/gringo")
BOTWAVE_DIRS = [
    HOME / "botwave",
    HOME / "Botwave1904",
    HOME / "Projects" / "botwave",
    HOME / "Projects" / "botwave-new",
    HOME / "Projects" / "botwave-scraper",
    HOME / "Projects" / "projects" / "BOTWAVE.APP",
    HOME / "Desktop" / "Forge" / "botwave-panel",
]

OPENCLAW_DIRS = [
    HOME / ".clawdhub",
    HOME / ".openclaw",
    HOME / "Projects" / "projects" / "BOTWAVE.APP" / "OpenClaw-Workspace",
    HOME / "Projects" / "openclaw-backups",
    HOME / "self-hosted-ai" / "openclaw-data",
]

class SurgicalSweep:
    def __init__(self):
        self.findings = defaultdict(list)
        self.stats = {
            "total_files": 0,
            "total_size": 0,
            "categories": defaultdict(int)
        }

    def run_command(self, cmd):
        """Run shell command and return output"""
        try:
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
            return result.stdout.strip(), result.returncode
        except Exception as e:
            return str(e), 1

    def search_files(self, pattern, base_path=HOME):
        """Search for files matching pattern"""
        cmd = f'find "{base_path}" -type f -name "*{pattern}*" 2>/dev/null | head -200'
        output, _ = self.run_command(cmd)
        return [f for f in output.split('\n') if f.strip()]

    def search_content(self, keyword, base_path=HOME):
        """Search file contents for keyword"""
        cmd = f'grep -rli "{keyword}" "{base_path}" 2>/dev/null | head -100'
        output, _ = self.run_command(cmd)
        return [f for f in output.split('\n') if f.strip()]

    def get_dir_stats(self, path):
        """Get directory statistics"""
        if not os.path.exists(path):
            return None
        cmd = f'du -sh "{path}" 2>/dev/null'
        size, _ = self.run_command(cmd)
        cmd = f'find "{path}" -type f 2>/dev/null | wc -l'
        count, _ = self.run_command(cmd)
        return {"size": size.split()[0] if size else "0", "files": count}

    def analyze_backup_files(self):
        """Analyze backup archives"""
        backups = self.search_files("botwave", HOME / "Backups")
        print(f"📦 Found {len(backups)} backup files")
        return backups

    def scan_botwave_ecosystem(self):
        """Comprehensive scan of Botwave content"""
        print("\n" + "="*60)
        print("🔍 SURGICAL SWEEP: Botwave Content")
        print("="*60)

        # Search for files with botwave in name
        print("\n📁 Searching for Botwave files...")
        all_files = self.search_files("botwave")
        all_files.extend(self.search_files("Botwave"))

        # Categorize findings
        categories = {
            "scripts": [],
            "configs": [],
            "docs": [],
            "images": [],
            "3d_prints": [],
            "backups": [],
            "data": [],
            "apps": []
        }

        for f in all_files:
            ext = os.path.splitext(f)[1].lower()
            if "/scripts/" in f or f.endswith('.sh'):
                categories["scripts"].append(f)
            elif ext in ['.md', '.txt', '.html']:
                categories["docs"].append(f)
            elif ext in ['.png', '.jpg', '.svg', '.ico']:
                categories["images"].append(f)
            elif ext in ['.stl', '.scad', '.3mf']:
                categories["3d_prints"].append(f)
            elif ext in ['.zip', '.tar', '.gz', '.7z']:
                categories["backups"].append(f)
            elif ext in ['.json', '.yaml', '.yml', '.toml']:
                categories["configs"].append(f)
            elif "/app" in f.lower() or "/fleet" in f.lower():
                categories["apps"].append(f)
            else:
                categories["data"].append(f)

        # Print summary
        for cat, files in categories.items():
            if files:
                self.stats["categories"][cat] = len(files)
                self.stats["total_files"] += len(files)
                print(f"  {cat.upper()}: {len(files)} files")

        return categories

    def analyze_openclaw_status(self):
        """Check OpenClaw setup status"""
        print("\n" + "="*60)
        print("🤖 OpenClaw Status Analysis")
        print("="*60)

        status = {
            "config_exists": False,
            "workspace_exists": False,
            "agents_configured": 0,
            "last_activity": None
        }

        # Check main config
        for d in OPENCLAW_DIRS:
            if d.exists():
                print(f"✅ Found: {d}")
                status["config_exists"] = True
                files = list(d.glob("*"))
                if files:
                    latest = max(files, key=lambda x: x.stat().st_mtime)
                    status["last_activity"] = datetime.fromtimestamp(latest.stat().st_mtime).strftime("%Y-%m-%d %H:%M")

        # Count configured agents
        agent_dirs = list(HOME.glob("**/.openclaw"))
        status["agents_configured"] = len(agent_dirs)
        print(f"\n🤖 Agents configured: {len(agent_dirs)}")

        # Check for OpenClaw workspace
        workspace = HOME / "Projects" / "projects" / "BOTWAVE.APP" / "OpenClaw-Workspace"
        if workspace.exists():
            status["workspace_exists"] = True
            print(f"✅ Workspace: {workspace}")

        return status

    def assess_business_assets(self):
        """Assess current business assets"""
        print("\n" + "="*60)
        print("💼 Business Asset Assessment")
        print("="*60)

        assets = {}

        # Main project assets
        main_project = HOME / "Projects" / "projects" / "BOTWAVE.APP"
        if main_project.exists():
            stats = self.get_dir_stats(main_project)
            assets["main_project"] = {
                "path": str(main_project),
                "size": stats["size"] if stats else "unknown",
                "file_count": stats["files"] if stats else 0
            }
            print(f"📂 Main Project: {stats['size'] if stats else 'N/A'} ({stats['files'] if stats else 0} files)")

        # Hardware/catalog
        catalog = HOME / "Projects" / "projects" / "BOTWAVE.APP" / "01-HARDWARE-CATALOG-v2.md"
        if catalog.exists():
            assets["hardware_catalog"] = str(catalog)
            print(f"📋 Hardware catalog exists")

        # Business documentation
        docs_dir = main_project / "business"
        if docs_dir.exists():
            docs = list(docs_dir.glob("*.md"))
            assets["business_docs"] = [str(d) for d in docs]
            print(f"📄 Business docs: {len(docs)} files")

        # Bot templates
        bot_templates = HOME / "Projects" / "projects" / "botwave" / "botwave" / "bot-templates"
        if bot_templates.exists():
            bots = [d.name for d in bot_templates.iterdir() if d.is_dir()]
            assets["bot_templates"] = bots
            print(f"🤖 Bot templates: {len(bots)} bots")

        return assets

    def generate_report(self):
        """Generate comprehensive audit report"""
        print("\n" + "="*60)
        print("📊 AUDIT REPORT SUMMARY")
        print("="*60)

        report = {
            "timestamp": datetime.now().isoformat(),
            "stats": dict(self.stats),
            "findings": "Analysis complete"
        }

        return report


def main():
    print("🚀 Starting Botwave Surgical Sweep...")
    print(f"⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    sweep = SurgicalSweep()

    # Run all analyses
    categories = sweep.scan_botwave_ecosystem()
    openclaw_status = sweep.analyze_openclaw_status()
    assets = sweep.assess_business_assets()
    report = sweep.generate_report()

    # Print final summary
    print("\n" + "="*60)
    print("✅ SWEEP COMPLETE")
    print("="*60)
    print(f"Total Botwave files found: {sweep.stats['total_files']}")
    print(f"OpenClaw configured: {'Yes' if openclaw_status['config_exists'] else 'No'}")
    print(f"Agents: {openclaw_status['agents_configured']}")

    return {
        "categories": categories,
        "openclaw": openclaw_status,
        "assets": assets,
        "stats": sweep.stats
    }

if __name__ == "__main__":
    results = main()
    print("\n" + json.dumps(results, indent=2, default=str))
