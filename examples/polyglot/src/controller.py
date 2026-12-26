"""The application's pure decision function for one invoice."""

SIGNALS = ("worker", "timeout", "ack")
PHASES = ("idle", "pending", "settled")


def step(signal: str, phase: str) -> tuple[str, int]:
    """Return the next phase and number of requested sends."""
    if signal not in SIGNALS or phase not in PHASES:
        raise ValueError((signal, phase))
    if signal == "ack" or phase == "settled":
        return "settled", 0
    if signal == "timeout":
        return "idle", 0
    if phase == "idle":
        return "pending", 1
    return "pending", 0
