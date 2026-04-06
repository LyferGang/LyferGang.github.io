# Botwave GuardDog — Enterprise Release Notes (Prepared)

Summary
- Hardened systemd unit to run as non-root service user (polyclaw) with only CAP_NET_RAW.
- Corrected packaging scripts and ownership conventions.
- Added pinned Python dependencies for supply-chain review.
- Added manifest validation during deploy.

Quick start (staging)
1) Copy these files to a sanitized staging host (VM snapshot first).
2) Ensure you filled /etc/mesh_watchdog.env with lab-only secrets (root-only).
3) Run: sudo ./botwave_deploy.sh ./mesh_watchdog.py ./task_manifest.sanitized.json
4) Monitor: sudo journalctl -u mesh_watchdog.service -f

Security & compliance notes
- Secrets must never be committed. Validate CI gating and artifact creation excludes /etc/mesh_watchdog.env.
- We use pinned pip packages — for production, install from an internal PyPI mirror or wheel repository and enable SBOM / package signing.

Recommended next steps (for productization)
- Add AppArmor/SELinux profile and a SystemCallFilter for a minimal syscall allowlist.
- Build signed .deb/.rpm and publish to internal repo; enable automatic vulnerability scanning (SCA).
- Add telemetry integration (Prometheus + Grafana dashboards) and alert rules for repeated restarts / high alert counts.

Contacts
- [Project owner] (provide contact info)