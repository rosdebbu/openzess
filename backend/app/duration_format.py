"""Human-readable millisecond duration formatter."""


def format_duration_ms(duration_ms: float) -> str:
    ms = max(0.0, float(duration_ms))
    if ms < 1000.0:
        return f"{ms:.1f}ms"
    seconds = ms / 1000.0
    if seconds < 60.0:
        return f"{seconds:.2f}s"
    minutes = int(seconds // 60)
    rem = seconds - (minutes * 60)
    return f"{minutes}m {rem:.1f}s"
