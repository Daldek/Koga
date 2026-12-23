"""The registry of Koga's notices: every code its commands put in an envelope.

Every notice of a ``koga-result/1`` envelope has a code of :data:`NOTICES` with its
level, its English template and the keys of its ``details``, so a client words each
notice by its code and falls back to the English ``message``. The registry starts with
Szkarpawa's own codes (:data:`szkarpawa.FRAMEWORK_NOTICES`), then those of the fields.
"""

from __future__ import annotations

from typing import Any, Final

from szkarpawa import FRAMEWORK_NOTICES, Notice, NoticeSpec

__all__ = ["NOTICES", "notice"]

_FIELDS: Final[tuple[NoticeSpec, ...]] = (
    NoticeSpec(
        "period_widened",
        "info",
        "{source} is served by whole calendar months: the download covers {start} to "
        "{end}",
        ("source", "start", "end"),
    ),
    NoticeSpec(
        "area_not_subset",
        "info",
        "{source} is served whole ({coverage}): the area is not applied",
        ("source", "coverage"),
    ),
    NoticeSpec(
        "record_whole",
        "info",
        "{source} is served as the whole files of the record {record}, which covers "
        "{start} to {end}: the period selects the record, not its days",
        ("source", "record", "start", "end"),
    ),
    NoticeSpec(
        "record_embargoed",
        "warning",
        "The record {record} is under embargo on Zenodo until its files open on "
        "{available_from}: its days come from {replacement} instead",
        ("record", "available_from", "replacement"),
    ),
    NoticeSpec(
        "already_stored",
        "info",
        "{count} of {total} file(s) of {source} are already in the store and are not "
        "fetched again; force fetches them again",
        ("source", "count", "total"),
    ),
    NoticeSpec(
        "credentials_missing",
        "warning",
        "The download needs the credentials {credentials}, which have no key file: "
        "the run would be refused",
        ("credentials",),
    ),
    NoticeSpec(
        "extra_missing",
        "warning",
        "The download needs the extra {extra} of Koga ({package} is not installed): "
        "{install}",
        ("extra", "package", "install"),
    ),
)

NOTICES: Final = FRAMEWORK_NOTICES.extended(_FIELDS)
"""Every notice code of Koga: Szkarpawa's, then those of the fields."""


def notice(code: str, /, **details: Any) -> Notice:
    """Build a notice of one of Koga's codes.

    Parameters
    ----------
    code : str
        A code of :data:`NOTICES`.
    **details : Any
        Exactly the detail keys of the code.

    Returns
    -------
    Notice
        The notice with its level, message and details.

    Examples
    --------
    >>> notice("area_not_subset", source="gtsm", coverage="every station").message
    'gtsm is served whole (every station): the area is not applied'
    """
    return NOTICES.notice(code, **details)
