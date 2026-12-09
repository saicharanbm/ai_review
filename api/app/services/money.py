def split_cents(total_cents: int, parts: int) -> list[int]:
    """Split ``total_cents`` into ``parts`` integer amounts that add up exactly to the total.

    Leftover cents go to the first participants, one each, so
    ``split_cents(100, 3) == [34, 33, 33]``.
    """
    if parts <= 0:
        raise ValueError("parts must be positive")
    if total_cents < 0:
        raise ValueError("total_cents must be non-negative")
    base, remainder = divmod(total_cents, parts)
    return [base + 1 if i < remainder else base for i in range(parts)]
