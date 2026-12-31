"""
Head/tail text truncation helper for large tool outputs in Openzess.
"""


def truncate_head_tail(
    text: str,
    max_chars: int = 4000,
    *,
    head_ratio: float = 0.7,
) -> str:
    """Truncate `text` preserving both the start and end with an omitted marker."""
    if not text or max_chars <= 0 or len(text) <= max_chars:
        return text
    ratio = min(0.95, max(0.05, head_ratio))
    head_len = int(max_chars * ratio)
    tail_len = max_chars - head_len
    omitted = len(text) - head_len - tail_len
    marker = f"\n... [{omitted} chars truncated] ...\n"
    return f"{text[:head_len]}{marker}{text[-tail_len:] if tail_len > 0 else ''}"
