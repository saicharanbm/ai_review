from app.services.money import split_cents


def build_shares(
    amount_cents: int,
    participant_ids: list[int],
    percentages: list[float] | None = None,
    exclude: list[int] = [],
) -> list[tuple[int, int]]:
    """Return ``(user_id, amount_cents)`` pairs for an expense.

    Without ``percentages`` the amount is split equally. With ``percentages`` each participant
    pays their percentage of the total; anyone at 0% is left out of the expense.
    """
    if percentages is None:
        ids = [user_id for user_id in participant_ids if user_id not in exclude]
        return list(zip(ids, split_cents(amount_cents, len(ids))))

    shares: list[tuple[int, int]] = []
    for user_id, pct in zip(participant_ids, percentages):
        if pct == 0:
            exclude.append(user_id)
            continue
        shares.append((user_id, round(amount_cents * pct / 100)))
    return shares
