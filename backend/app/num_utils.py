"""Numeric clamping utility for Openzess configuration and tool params."""


def clamp_number(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))
