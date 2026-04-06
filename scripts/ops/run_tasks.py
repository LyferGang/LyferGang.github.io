#!/usr/bin/env python3
import concurrent.futures
import subprocess
import shlex
import time
from pathlib import Path

LOGDIR = Path("task_logs")
LOGDIR.mkdir(exist_ok=True)

TASKS = {
    "validate": "python3 validate_manifest.py task_manifest.sanitized.json",
    "lint": "pre-commit run --all-files || true",
    "test": "pytest -q",
    "bundle": "make bundle"
}

def run_cmd(name, cmd):
    logf = LOGDIR / f"{name}.log"
    start = time.time()
    with open(logf, "w") as fh:
        fh.write(f"=== RUN {name} ===\ncmd: {cmd}\n\n")
        fh.flush()
        proc = subprocess.Popen(shlex.split(cmd), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for line in proc.stdout:
            fh.write(line)
            fh.flush()
        proc.wait()
        rc = proc.returncode
        fh.write(f"\n=== END {name} rc={rc} duration={time.time()-start:.1f}s ===\n")
    return name, rc

def run_parallel(tasks, max_workers=3):
    results = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as ex:
        futures = {ex.submit(run_cmd, k, v): k for k, v in tasks.items()}
        for fut in concurrent.futures.as_completed(futures):
            name = futures[fut]
            try:
                n, rc = fut.result()
                results[n] = rc
                print(f"[{n}] finished rc={rc}")
            except Exception as e:
                results[name] = -1
                print(f"[{name}] error: {e}")
    return results

if __name__ == "__main__":
    parallel_tasks = TASKS
    results = run_parallel(parallel_tasks, max_workers=3)
    if results.get("bundle", 1) == 0:
        print("Bundle succeeded.")