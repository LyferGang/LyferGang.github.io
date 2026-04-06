Botwave GuardDog — Operations Runbook (abridged)

Emergency disable:
- sudo systemctl disable --now mesh_watchdog.service
- sudo iptables -D OUTPUT -d <affected_ip> -j DROP || true

Safe testing checklist:
- Use VM snapshot
- Keep auto-contain flags disabled in staging
- Populate /etc/mesh_watchdog.env with lab secrets only

Rollback:
- sudo systemctl disable --now mesh_watchdog.service
- Remove package: sudo dpkg -r botwave-guarddog || true
- Restore VM snapshot if needed

Contact:
- [Your name]