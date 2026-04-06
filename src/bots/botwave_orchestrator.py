# Snippet: integration point showing check_pressure() usage.
# This file assumes gatekeeper.Gatekeeper is importable and trade_configs.yaml exists.

from gatekeeper import Gatekeeper, GatekeeperError
import logging

logger = logging.getLogger("botwave.orchestrator")

# construct or inject Gatekeeper (paths can be customized)
gk = Gatekeeper(config_path="trade_configs.yaml", tiers_path="subscription_tiers.json")


def check_pressure(required_features=None, trade_name=None):
    """
    Verifies subscription before Dispatcher assigns work.
    Returns True if it's ok to proceed, otherwise raises GatekeeperError.
    Usage: call from Dispatcher before assigning subcontractor tasks.
    """
    required_features = required_features or []
    # We use the Gatekeeper.require decorator programmatically by wrapping a no-op
    # function and invoking it. This keeps logic centralized in Gatekeeper.
    @gk.require(required_features, allowed_trades=[trade_name] if trade_name else None)
    def _noop(**kwargs):
        return True

    try:
        return _noop(trade_name=trade_name)
    except GatekeeperError as e:
        # Upstream should catch; we log here for orchestrator telemetry
        logger.warning("check_pressure failed: %s", e.message)
        raise


# Example usage in Dispatcher flow:
def dispatcher_assign(task, subcontractor):
    # Determine required features for this task
    features = task.get("required_features", [])
    trade = task.get("trade")  # e.g. "Plumbing"
    # Verify subscription pressure before assignment
    check_pressure(required_features=features, trade_name=trade)
    # proceed with assignment...