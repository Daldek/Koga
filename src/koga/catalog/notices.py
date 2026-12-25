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
        template_pl=(
            "{source} jest udostępniany całymi miesiącami kalendarzowymi: pobranie "
            "obejmuje okres od {start} do {end}"
        ),
    ),
    NoticeSpec(
        "area_not_subset",
        "info",
        "{source} is served whole ({coverage}): the area is not applied",
        ("source", "coverage"),
        template_pl=(
            "{source} jest udostępniany w całości ({coverage}): obszar nie jest "
            "stosowany"
        ),
    ),
    NoticeSpec(
        "first_hour_absent",
        "info",
        "A day's file of {source} has the hours 01:00 to 00:00 of the next day: the "
        "download ends with {after} 00:00 and lacks {start} 00:00, which is in the "
        "file of {before}",
        ("source", "start", "before", "after"),
        template_pl=(
            "Plik doby produktu {source} ma godziny od 01:00 do 00:00 następnego dnia: "
            "pobranie kończy się na {after} 00:00 i nie ma {start} 00:00, która jest w "
            "pliku z {before}"
        ),
    ),
    NoticeSpec(
        "record_whole",
        "info",
        "{source} is served as the whole files of the record {record}, which covers "
        "{start} to {end}: the period selects the record, not its days",
        ("source", "record", "start", "end"),
        template_pl=(
            "{source} jest udostępniany jako całe pliki rekordu {record}, który "
            "obejmuje okres od {start} do {end}: okres wybiera rekord, a nie jego dni"
        ),
    ),
    NoticeSpec(
        "record_embargoed",
        "warning",
        "The record {record} is under embargo on Zenodo until its files open on "
        "{available_from}: its days come from {replacement} instead",
        ("record", "available_from", "replacement"),
        template_pl=(
            "Rekord {record} jest objęty embargiem w Zenodo do otwarcia plików "
            "{available_from}: jego dni pochodzą z {replacement}"
        ),
    ),
    NoticeSpec(
        "already_stored",
        "info",
        "{count} of {total} file(s) of {source} are already in the store and are not "
        "fetched again; force fetches them again",
        ("source", "count", "total"),
        template_pl=(
            "{count} z {total} plików {source} jest już w magazynie i nie zostanie "
            "pobranych ponownie; pobiera je znów --force"
        ),
    ),
    NoticeSpec(
        "link_not_current",
        "warning",
        "The path {slot} does not hold the current version of its file ({link}): read "
        "the version named here",
        ("slot", "link"),
        template_pl=(
            "Ścieżka {slot} nie wskazuje bieżącej wersji pliku ({link}): czytaj wersję "
            "podaną tutaj"
        ),
    ),
    NoticeSpec(
        "credentials_missing",
        "warning",
        "The download needs the credentials {credentials}, which have no key file: "
        "the run would be refused",
        ("credentials",),
        template_pl=(
            "Pobranie wymaga poświadczeń {credentials}, które nie mają pliku klucza: "
            "uruchomienie zostałoby odrzucone"
        ),
    ),
    NoticeSpec(
        "extra_missing",
        "warning",
        "The download needs the extra {extra} of Koga ({package} is not installed): "
        "{install}",
        ("extra", "package", "install"),
        template_pl=(
            "Pobranie wymaga dodatku {extra} Kogi (nie ma pakietu {package}): {install}"
        ),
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
