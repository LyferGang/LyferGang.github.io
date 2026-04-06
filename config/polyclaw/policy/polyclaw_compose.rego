package polyclaw.compose

# Helpers
services := {k: input.services[k] | k := keys(input.services)[_]}

contains_sock(vol) {
  vol != null
  contains(vol, "/var/run/docker.sock")
}

is_internal_network(n) {
  net := input.networks[n]
  net != null
  net.internal == true
}

# Deny host network usage
deny[msg] {
  k := keys(input.services)[_]
  svc := input.services[k]
  svc.network_mode == "host"
  msg = sprintf("CRITICAL: service '%v' has network_mode 'host'. Use internal networks instead.", [k])
}

# Deny non-internal networks
deny[msg] {
  n := keys(input.networks)[_]
  not is_internal_network(n)
  msg = sprintf("SECURITY LEAK: Network '%v' is not marked internal. Mark networks internal:true.", [n])
}

# Deny docker.sock mounts
deny[msg] {
  k := keys(input.services)[_]
  svc := input.services[k]
  some i
  vol := svc.volumes[i]
  contains_sock(vol)
  msg = sprintf("SECURITY LEAK: service '%v' mounts /var/run/docker.sock -> remove socket mount.", [k])
}

# Require capabilities to be dropped (ALL)
deny[msg] {
  k := keys(input.services)[_]
  svc := input.services[k]
  capdrop := svc.cap_drop
  (capdrop == null)  # no cap_drop at all
  msg = sprintf("HARDENING FAIL: service '%v' missing cap_drop: [ALL]. Set cap_drop: ['ALL'].", [k])
}
deny[msg] {
  k := keys(input.services)[_]
  svc := input.services[k]
  capdrop := svc.cap_drop
  capdrop != null
  not ("ALL" in capdrop)
  msg = sprintf("HARDENING FAIL: service '%v' cap_drop does not include 'ALL'.", [k])
}

# Require read_only root filesystem
deny[msg] {
  k := keys(input.services)[_]
  svc := input.services[k]
  not svc.read_only == true
  msg = sprintf("HARDENING FAIL: service '%v' must set read_only: true.", [k])
}

# Require no-new-privileges security option
deny[msg] {
  k := keys(input.services)[_]
  svc := input.services[k]
  not svc.security_opt[_] == "no-new-privileges:true"
  msg = sprintf("HARDENING FAIL: service '%v' must include security_opt: ['no-new-privileges:true'].", [k])
}