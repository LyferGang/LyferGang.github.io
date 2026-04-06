#!/usr/bin/env python3
"""
Siphoner Enforcer — Defensive analysis-only module for Botwave Purple-Team.

Purpose:
 - Phase 1 (analysis-only): Ingest pre-collected OSINT and Shodan JSON artifacts (if present) and build a mapping of public-facing services.
 - Phase 2 (passive discovery): Ingest pre-collected Tailscale inventory, nmap exports, and netflow summaries to identify 'unknown outlets' (unmonitored egress points) by correlation.
 - Phase 3 (defensive integration): Require containment lock and an operator authorization token file before emitting recommendations involving loud/manual testing.

Important safety constraints (enforced in code):
 - This script will NOT perform any active network scanning, Shodan API calls, or evasion techniques.
 - Any active scanning must be performed by an authorized operator out-of-band and placed into inputs/ as JSON.
 - The script validates a containment lock file before allowing outputs that could lead to noisy follow-ups.

Usage:
  - Place authorized artifacts under ./inputs/
    - inputs/shodan.json          (optional; pre-collected Shodan export)
    - inputs/osint_search.json    (optional; public search results)
    - inputs/tailscale_inventory.json  (required for internal mapping)
    - inputs/nmap_inventory.json  (optional; export from authorized nmap scan)
    - inputs/netflow_summary.json (optional)
    - inputs/authorized.op        (required: contains operator's consent token)
  - Run: python3 siphoner_enforcer.py --inputs ./inputs --outdir /logs/recon
"""

from __future__ import annotations
import argparse
import json
import os
import sys
import time
import hashlib
from pathlib import Path
from typing import Dict, List, Any, Optional

# Configuration defaults
CONTAINMENT_LOCK = Path("/opt/polyclaw/.polyclaw_containment.lock")
DEFAULT_INPUT_DIR = Path("./inputs")
DEFAULT_OUTPUT_DIR = Path("/logs/recon")
AUDIT_LOG = Path("/var/log/polyclaw/siphoner_audit.log")
AUTHORIZED_TOKEN_FILE = DEFAULT_INPUT_DIR / "authorized.op"
# Safety: active scanning is disabled here. If operators need to run active probes,
# they must do so manually and provide the results as inputs.
ACTIVE_SCANNING_ENABLED = False

# Utility helpers
def safe_mkdir(path: Path, mode: int = 0o700) -> None:
    path.mkdir(parents=True, exist_ok=True)
    try:
        path.chmod(mode)
    except PermissionError:
        pass

def write_json_secure(path: Path, data: Any) -> None:
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, sort_keys=True)
    os.replace(tmp, path)
    try:
        path.chmod(0o600)
    except PermissionError:
        pass

def audit(msg: str) -> None:
    safe_mkdir(AUDIT_LOG.parent, mode=0o700)
    timestamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    line = f"{timestamp} Siphoner: {msg}\n"
    with open(AUDIT_LOG, "a", encoding="utf-8") as fh:
        fh.write(line)
    # minimal journaling
    try:
        import logging
        logging.getLogger("siphoner").info(msg)
    except Exception:
        pass

def load_json_safe(path: Path) -> Optional[Any]:
    if not path.exists():
        audit(f"Input missing: {path}")
        return None
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception as e:
        audit(f"Failed to parse JSON {path}: {e}")
        return None

# Authorization and containment checks
def check_authorization(token_file: Path) -> bool:
    """
    Require an authorization token file. This is defensive: we don't validate legal docs here,
    but we ensure an operator explicitly placed a token file before the module proceeds.
    """
    if not token_file.exists():
        audit(f"Authorization token file not present: {token_file}")
        return False
    # Basic sanity: token must look like a hex digest and be non-empty
    try:
        content = token_file.read_text(encoding="utf-8").strip()
        if len(content) < 16:
            audit("Authorization token too short")
            return False
        # optional: hash-check if a public token fingerprint is expected (not enforced here)
        audit("Authorization token present")
        return True
    except Exception as e:
        audit(f"Failed to read authorization token: {e}")
        return False

def check_containment_lock(lock_path: Path) -> bool:
    if lock_path.exists():
        audit(f"Containment lock present: {lock_path}")
        return True
    audit(f"Containment lock MISSING: {lock_path}")
    return False

# Correlation and analysis helpers
def normalize_hostname(h: str) -> str:
    return h.strip().lower().rstrip(".")

def score_asset_risk(entry: Dict[str, Any]) -> float:
    """
    Lightweight risk scoring: based on presence of version strings and exposed ports.
    This is intentionally conservative and explainable.
    """
    score = 0.0
    if entry.get("public", False):
        score += 3.0
    if entry.get("version"):
        score += 2.0
    ports = entry.get("open_ports") or []
    score += min(len(ports) * 0.5, 3.0)
    # known keywords in banner
    banner = (entry.get("banner") or "") .lower()
    for kw, w in [("old", 1.0), ("beta", 1.5), ("deprecated", 2.0), ("sslv2", 2.5)]:
        if kw in banner:
            score += w
    return round(score, 2)

def correlate_shodan(shodan_data: List[Dict[str,Any]]) -> Dict[str, Dict[str,Any]]:
    """
    Convert a pre-collected Shodan list into a hostname -> metadata map.
    The input must be a JSON array per authorized Shodan export.
    """
    mapped: Dict[str, Dict[str,Any]] = {}
    if not shodan_data:
        return mapped
    for rec in shodan_data:
        host = rec.get("ip_str") or rec.get("host") or rec.get("hostname")
        if not host:
            continue
        host = normalize_hostname(host)
        entry = mapped.setdefault(host, {"source": "shodan", "ip": rec.get("ip_str"), "open_ports": [], "banners": [], "raw": []})
        # ports
        for p in rec.get("ports", []):
            entry["open_ports"].append(p)
        # services / banners
        banner = rec.get("data") or rec.get("banner") or ""
        if banner:
            entry["banners"].append(banner)
        entry["raw"].append(rec)
    return mapped

def correlate_osint(osint_data: List[Dict[str,Any]]) -> Dict[str, Dict[str,Any]]:
    mapped: Dict[str, Dict[str,Any]] = {}
    if not osint_data:
        return mapped
    for rec in osint_data:
        host = rec.get("domain") or rec.get("url") or rec.get("host")
        if not host:
            continue
        host = normalize_hostname(host)
        entry = mapped.setdefault(host, {"source": "osint", "references": [], "raw": []})
        entry["references"].append(rec.get("source", "search"))
        entry["raw"].append(rec)
    return mapped

def build_internal_map(tailscale_inventory: List[Dict[str,Any]], nmap_inventory: List[Dict[str,Any]]) -> Dict[str, Dict[str,Any]]:
    """
    Build a mapping of internal nodes (100.64.0.0/10) from authorized inventory exports.
    tailscale_inventory expected to be an array of dicts: {"node":"name","ip":"100.x.x.x","services":[...]}
    nmap_inventory expected to be nmap XML/JSON exports converted to JSON objects (if provided).
    """
    internal: Dict[str, Dict[str,Any]] = {}
    if tailscale_inventory:
        for node in tailscale_inventory:
            ip = node.get("ip")
            if not ip:
                continue
            key = ip
            internal.setdefault(key, {"node": node.get("node") or node.get("name") or key, "ip": ip, "services": [], "raw": []})
            for svc in node.get("services", []) if node.get("services") else []:
                internal[key]["services"].append(svc)
            internal[key]["raw"].append(node)
    # nmap merge (best-effort)
    if nmap_inventory:
        for rec in nmap_inventory:
            ip = rec.get("ip")
            if not ip:
                continue
            rec_services = rec.get("services") or []
            entry = internal.setdefault(ip, {"node": rec.get("host") or ip, "ip": ip, "services": [], "raw": []})
            for s in rec_services:
                if s not in entry["services"]:
                    entry["services"].append(s)
            entry["raw"].append(rec)
    return internal

def detect_unmonitored_egress(internal_map: Dict[str,Any], netflow_summary: List[Dict[str,Any]]) -> List[Dict[str,Any]]:
    """
    Simple passive check: find internal nodes that show external destinations in netflow_summary but
    do not have explicit monitoring markers in the supplied inventory.
    netflow_summary is expected to be an array of records: {"src_ip":"100.x.x.x","dst":"1.2.3.4","bytes":...}
    """
    exposures = []
    if not netflow_summary:
        return exposures
    # build set of internal ips
    internal_ips = set(internal_map.keys())
    for rec in netflow_summary:
        src = rec.get("src_ip")
        dst = rec.get("dst")
        if not src or not dst:
            continue
        if src in internal_ips:
            entry = {"src_ip": src, "dst": dst, "bytes": rec.get("bytes", 0), "ports": rec.get("ports", [])}
            # if inventory indicates monitoring, skip
            inv = internal_map.get(src, {})
            monitored = inv.get("monitored", False) or any(s.get("monitoring") for s in inv.get("services", [])) if inv else False
            if not monitored:
                exposures.append(entry)
    return exposures

# Main orchestration
def main() -> int:
    p = argparse.ArgumentParser(description="Siphoner Enforcer (analysis-only).")
    p.add_argument("--inputs", "-i", type=Path, default=DEFAULT_INPUT_DIR, help="Inputs directory with pre-collected JSON artifacts")
    p.add_argument("--outdir", "-o", type=Path, default=DEFAULT_OUTPUT_DIR, help="Output directory for blueprint and artifacts")
    p.add_argument("--allow-noisy-outputs", action="store_true", help="Permit the script to include recommendations that may lead to loud/manual testing (requires containment lock and authorization)")
    args = p.parse_args()

    inputs_dir = args.inputs
    outdir = args.outdir
    safe_mkdir(outdir, mode=0o700)
    audit(f"Starting Siphoner analysis. inputs={inputs_dir} outdir={outdir}")

    # Authorization and containment
    if not check_authorization(inputs_dir / "authorized.op"):
        print("Authorization token missing. Place a valid token at inputs/authorized.op. Exiting.", file=sys.stderr)
        audit("Exiting: Missing authorization token.")
        return 2

    has_lock = check_containment_lock(CONTAINMENT_LOCK)
    if not has_lock and args.allow_noisy_outputs:
        print("Containment lock missing. For safety, noisy follow-ups are disabled. Re-run with containment lock present.", file=sys.stderr)
        audit("Noisy outputs requested but containment lock missing. Exiting.")
        return 3

    # Load artifacts
    shodan = load_json_safe(inputs_dir / "shodan.json") or []
    osint = load_json_safe(inputs_dir / "osint_search.json") or []
    tailscale = load_json_safe(inputs_dir / "tailscale_inventory.json") or []
    nmap = load_json_safe(inputs_dir / "nmap_inventory.json") or []
    netflow = load_json_safe(inputs_dir / "netflow_summary.json") or []

    # Phase 1: OSINT correlation
    audit("Phase 1: OSINT correlation start")
    shodan_map = correlate_shodan(shodan) if shodan else {}
    osint_map = correlate_osint(osint) if osint else {}
    # Merge public maps conservatively
    public_assets: Dict[str, Dict[str,Any]] = {}
    for h, v in {**shodan_map, **osint_map}.items():
        entry = public_assets.setdefault(h, {"hosts": [], "sources": set(), "open_ports": [], "banners": []})
        if v.get("raw"):
            entry["hosts"].extend([r.get("ip_str") or r.get("host") for r in v.get("raw", []) if r.get("ip_str") or r.get("host")])
        if v.get("banners"):
            entry["banners"].extend(v.get("banners", []))
        if v.get("references"):
            entry["sources"].update(v.get("references", []))
    # translate sets to lists
    for k in public_assets:
        public_assets[k]["sources"] = list(public_assets[k]["sources"])

    # Phase 2: Internal map + passive discovery
    audit("Phase 2: Internal passive mapping start")
    internal_map = build_internal_map(tailscale, nmap)
    unmonitored = detect_unmonitored_egress(internal_map, netflow)

    # Phase 3: Build blueprint
    audit("Phase 3: Blueprint generation start")
    blueprint = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "public_assets_count": len(public_assets),
        "internal_nodes_count": len(internal_map),
        "high_value_assets": [],
        "unmonitored_egress": unmonitored,
        "correlations": [],
        "notes": [
            "Siphoner is analysis-only: any active probing must be performed out-of-band by an authorized operator.",
            "If noisy validation is required, ensure containment lock present and run authorized operator workflow."
        ]
    }

    # Identify high-value assets: correlate public assets with internal nodes by IP overlap or hostname similarity
    for host, data in public_assets.items():
        # compute a risk entry
        entry = {
            "host": host,
            "ips": data.get("hosts", []),
            "open_ports": data.get("open_ports", []),
            "banners": data.get("banners", [])[:3],
            "risk_score": 0.0,
            "notes": []
        }
        # cross-check with internal map
        for ip in entry["ips"]:
            if ip in internal_map:
                entry["notes"].append(f"IP {ip} appears in internal inventory")
                entry["risk_score"] += 2.0
        entry["risk_score"] += score_asset_risk({"public": True, "version": None, "open_ports": entry["open_ports"], "banner": " ".join(entry["banners"])})
        if entry["risk_score"] >= 3.0:
            blueprint["high_value_assets"].append(entry)
        blueprint["correlations"].append(entry)

    # Also mark internal nodes that expose unmonitored egress
    for u in unmonitored:
        ip = u.get("src_ip")
        node = internal_map.get(ip, {})
        hv = {
            "internal_ip": ip,
            "node_name": node.get("node"),
            "exposed_dst": u.get("dst"),
            "bytes": u.get("bytes"),
            "reason": "netflow indicates external communication without monitoring",
            "risk_score": 3.0
        }
        blueprint["high_value_assets"].append(hv)

    # Finalize blueprint: sort by risk
    blueprint["high_value_assets"] = sorted(blueprint["high_value_assets"], key=lambda x: x.get("risk_score", 0), reverse=True)

    # Write outputs securely
    safe_mkdir(outdir, mode=0o700)
    blueprint_path = outdir / "blueprint.json"
    write_json_secure(blueprint_path, blueprint)
    audit(f"Wrote blueprint to {blueprint_path}")

    # Also write a concise summary for humans
    summary_path = outdir / "summary.txt"
    with open(summary_path, "w", encoding="utf-8") as fh:
        fh.write(f"Siphoner Blueprint generated: {blueprint['generated_at']}\n")
        fh.write(f"High-value assets: {len(blueprint['high_value_assets'])}\n")
        fh.write(f"Internal nodes analyzed: {len(internal_map)}\n")
        fh.write(f"Unmonitored egress events: {len(unmonitored)}\n")
    try:
        summary_path.chmod(0o600)
    except PermissionError:
        pass
    audit(f"Wrote summary to {summary_path}")

    print(f"Blueprint written to: {blueprint_path}")
    print("Audit log:", AUDIT_LOG)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())