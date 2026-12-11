"""Text for DSTU «Продолжение/Окончание таблицы N» labels."""

CONTINUATION = "Продолжение таблицы {0}"
ENDING = "Окончание таблицы {0}"
ENDING_MIN_PARTS = 3


def continuation_label(number: str, *, part_index: int, part_count: int) -> str:
    """Build the label for a table fragment after the first page.

    ``part_index`` runs from 1 to ``part_count - 1`` (fragment 0 keeps the
    original caption). Two fragments → «Продолжение» on the second; three or
    more → «Окончание» on the last fragment only.
    """
    if part_count >= ENDING_MIN_PARTS and part_index == part_count - 1:
        return ENDING.format(number)
    return CONTINUATION.format(number)
