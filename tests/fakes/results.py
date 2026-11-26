from unittest.mock import MagicMock


def fake_result(
    *,
    one: object = None,
    one_or_none: object = None,
    many: tuple[object, ...] = (),
) -> MagicMock:
    result = MagicMock()
    result.scalar_one.return_value = one
    result.scalar_one_or_none.return_value = one_or_none
    result.all.return_value = list(many)
    return result
