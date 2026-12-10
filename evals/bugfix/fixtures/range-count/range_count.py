def count_inclusive(start: int, end: int) -> int:
    """Count all integers from start through end. Reversed intervals are empty."""
    return max(0, end - start)
