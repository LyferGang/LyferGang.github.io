#!/usr/bin/env python3
import os
import json
import re
import argparse
from datetime import datetime
from typing import List, Dict, Any

HOME = os.path.expanduser("~")
GATEKEEPER_PATH = os.path.join(os.environ.get("XDG_CONFIG_HOME", os.path.join(HOME, ".config")), "botwave", "gatekeeper.json")
TRADE_CONFIG_PATH = os.path.join(HOME, "dev", "botwave-master", "trade_configs.yaml")
LOG_PATH = os.path.join(HOME, "dev", "botwave-master", "logs", "botwave_engine.log")

def gatekeeper_check() -> bool:
    env_key = os.environ.get("BOTWAVE_GATEKEY", "").strip().lower()
    if env_key == "active":
        _log("Gatekeeper: valid subscription found via BOTWAVE_GATEKEY env var.")
        return True
    try:
        with open(GATEKEEPER_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            active = bool(data.get("active", False))
            _log(f"Gatekeeper: read {GATEKEEPER_PATH}, active={active}")
            return active
    except Exception as e:
        _log(f"Gatekeeper: failed to read {GATEKEEPER_PATH}: {e}")
    return False

def parse_trade_config(path: str) -> Dict[str, Any]:
    if not os.path.exists(path):
        raise FileNotFoundError(f"Trade config not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    block_re = re.compile(r"plumbing_jps_v1:\s*((?:\n\s+.+)+)", re.MULTILINE)
    m = block_re.search(text)
    if not m:
        raise ValueError("plumbing_jps_v1 block not found in trade config")
    block = m.group(1)
    result = {"minimum_call_out": None, "currency": "USD", "keywords": [], "display_name": None, "notes": None}
    for line in block.splitlines():
        line = line.rstrip()
        kv = re.match(r"\s+([a-zA-Z_]+):\s*(.+)$", line)
        if kv:
            k, v = kv.group(1), kv.group(2).strip().strip('"').strip("'")
            if k == "minimum_call_out":
                vnum = re.sub(r"[^\d.]", "", v)
                try: result["minimum_call_out"] = float(vnum)
                except: result["minimum_call_out"] = None
            elif k in ["currency", "display_name", "notes"]:
                result[k] = v
        else:
            list_item = re.match(r"\s+-\s+\"?(.+?)\"?\s*$", line)
            if list_item:
                result["keywords"].append(list_item.group(1).strip().lower())
    return result

def score_action(action: Dict[str, Any], trade_cfg: Dict[str, Any]) -> float:
    score = 0.0
    desc = (action.get("description") or "").lower()
    cost = float(action.get("estimated_cost") or 0.0)
    urgency = float(action.get("urgency") or 5.0)
    min_call = float(trade_cfg.get("minimum_call_out") or 0.0)
    keywords = trade_cfg.get("keywords") or []

    matches = sum(1 for kw in keywords if kw.lower() in desc)
    score += matches * 10.0

    if min_call > 0:
        if cost >= min_call: score += 5.0
        if cost < 0.5 * min_call: score -= 3.0

    score *= (1.0 + (max(0.0, min(10.0, urgency)) / 20.0))

    if cost > 0 and min_call > 0:
        cost_ratio = cost / max(1.0, min_call)
        score += max(0.0, 2.0 - cost_ratio)

    action['_strategy_meta'] = {
        'keyword_matches': matches,
        'min_call_out': min_call,
        'score': score,
        'computed_at': datetime.utcnow().isoformat() + "Z"
    }
    return score

def orchestrate(actions: List[Dict[str, Any]], trade_cfg: Dict[str, Any]) -> List[Dict[str, Any]]:
    scored = []
    for a in actions:
        s = score_action(a, trade_cfg)
        a = dict(a)
        a['_score'] = s
        scored.append(a)
    scored.sort(key=lambda x: x['_score'], reverse=True)
    return scored

def _log(msg: str):
    ts = datetime.utcnow().isoformat() + "Z"
    line = f"{ts} - {msg}"
    print(line)
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass

def main():
    parser = argparse.ArgumentParser(description="Botwave Engine Orchestrator")
    parser.add_argument("--simulate", action="store_true")
    args = parser.parse_args()

    _log("Botwave Engine starting up.")
    if not gatekeeper_check():
        _log("Gatekeeper: subscription inactive. Exiting.")
        return 1

    try:
        trade_cfg = parse_trade_config(TRADE_CONFIG_PATH)
        _log(f"Loaded trade config: plumbing_jps_v1")
    except Exception as e:
        _log(f"Failed to load trade config: {e}")
        return 1

    if args.simulate:
        actions = [
            {"id": "A1", "description": "Repair slab leak in restaurant kitchen near grease trap", "estimated_cost": 220.0, "urgency": 8},
            {"id": "A2", "description": "Install new sink in high-end residence", "estimated_cost": 150.0, "urgency": 4},
            {"id": "A3", "description": "Commercial grease trap cleanout and minor repairs", "estimated_cost": 300.0, "urgency": 6},
            {"id": "A4", "description": "Emergency burst pipe (residential)", "estimated_cost": 120.0, "urgency": 10},
        ]
    else:
        _log("No actions provided. Use --simulate. Exiting.")
        return 1

    decisions = orchestrate(actions, trade_cfg)
    output = {"timestamp": datetime.utcnow().isoformat() + "Z", "decisions": decisions}
    json_output = json.dumps(output, indent=2)
    print(json_output)
    
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
