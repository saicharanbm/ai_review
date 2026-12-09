from app.schemas import GroupDetailOut

_group_details: dict[int, GroupDetailOut] = {}


def get_cached_group(group_id: int) -> GroupDetailOut | None:
    return _group_details.get(group_id)


def cache_group(group_id: int, detail: GroupDetailOut) -> None:
    _group_details[group_id] = detail


def invalidate_group(group_id: int) -> None:
    _group_details.pop(group_id, None)


def clear_group_cache() -> None:
    _group_details.clear()
