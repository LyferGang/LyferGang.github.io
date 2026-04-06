package polyclaw.config

# Helper: test for placeholder (allow env placeholder usage)
is_placeholder(x) {
  contains(x, "${")
}

is_private_literal(host) {
  # allow common private prefixes and Tailscale 100.64.0.0/10
  startswith(host, "127.") ||
  startswith(host, "10.") ||
  startswith(host, "192.168.") ||
  startswith(host, "172.16.") ||
  startswith(host, "100.64.")
}

# Deny when zero_trust not enabled
deny[msg] {
  not input.security.zero_trust
  msg = "CONFIG FAIL: security.zero_trust must be true."
}

# Deny when privileges are not dropped
deny[msg] {
  not input.security.drop_privileges
  msg = "CONFIG FAIL: security.drop_privileges must be true."
}

# Enforce docker isolation for execution
deny[msg] {
  not input.execution.isolation == "docker"
  msg = "CONFIG FAIL: execution.isolation must be 'docker'."
}

# Enforce allowed_hosts are private or placeholders
deny[msg] {
  some i
  host := input.security.allowed_hosts[i]
  not is_placeholder(host)
  not is_private_literal(host)
  msg = sprintf("CONFIG FAIL: allowed_hosts contains public host '%v'. Use private/Tailscale addresses or placeholders.", [host])
}

# Ensure integrations reference env names
deny[msg] {
  not input.integrations.openai.api_key_env == "OPENAI_API_KEY"
  msg = "CONFIG FAIL: openai.api_key_env must be 'OPENAI_API_KEY'."
}
deny[msg] {
  not input.integrations.anthropic.api_key_env == "ANTHROPIC_API_KEY"
  msg = "CONFIG FAIL: anthropic.api_key_env must be 'ANTHROPIC_API_KEY'."
}