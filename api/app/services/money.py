def split_cents(total_cents: int, parts: int) -> list[int]:
    """Split ``total_cents`` into ``parts`` integer amounts that add up exactly to the total."""
    if parts <= 0:
        raise ValueError("parts must be positive")
    if total_cents < 0:
        raise ValueError("total_cents must be non-negative")

    base, remainder = divmod(total_cents, parts)
    amounts = [base] * parts
    for i in range(remainder):
        amounts[-(i + 1)] += 1
    return amounts
