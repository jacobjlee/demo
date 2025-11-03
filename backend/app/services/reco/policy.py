from dataclasses import dataclass


@dataclass
class PolicySet:
    """Lightweight policy knobs per mode.

    - require_outer_when_cold: force outerwear under low temperature (otherwise suggestion only)
    - budget_weight: weight of budget fit in scoring (0.0~1.0)
    """
    require_outer_when_cold: bool = False
    budget_weight: float = 1.0


def get_policy_for_mode(mode: str) -> PolicySet:
    m = (mode or "daily").lower()
    if m == "travel":
        # Travel: stricter on warmth; slightly relax budget fit
        return PolicySet(require_outer_when_cold=True, budget_weight=0.8)
    if m == "blogger":
        # Blogger: emphasize creativity/style; weaker budget influence
        return PolicySet(require_outer_when_cold=False, budget_weight=0.6)
    # Daily default policy
    return PolicySet(require_outer_when_cold=False, budget_weight=1.0)


