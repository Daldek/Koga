"""The human renderings of Koga's results on the command line (Nogat DEV-2.2, DEV-2.3).

Without ``--json`` the command line shows a result in the user's language, Polish by
default (``--lang en`` for English). Szkarpawa lays out most results itself; Koga
renders its own documents (:data:`RENDERERS`, :attr:`szkarpawa.Tool.renderers`):
the plan of ``--check`` with each file's request and estimated size and the store
root's refusals (``nested_store``, ``not_empty``, ``replica``) that Szkarpawa's plan
does not word, the result of ``fields download``, a checked domain, ``store init`` and
``store versions``. The texts live in :data:`TEXTS`, by English key, never inline
(DEV-2.3).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Final

from szkarpawa import Renderer

__all__ = ["RENDERERS", "TEXTS", "human_size", "text"]

TEXTS: Final[Mapping[str, tuple[str, str]]] = {
    "plan_title": ("Plan, nic nie zostało zapisane:", "Plan, nothing was written:"),
    "download_title": ("Pobrane pole:", "Downloaded field:"),
    "source": ("źródło", "source"),
    "store": ("magazyn", "store"),
    "directory": ("katalog", "directory"),
    "period": ("okres", "period"),
    "static": ("pole stałe, bez czasu", "static field, no time"),
    "area": ("obszar", "area"),
    "area_value": (
        "{west} do {east}° E, {south} do {north}° N",
        "{west} to {east}° E, {south} to {north}° N",
    ),
    "whole": ("całe źródło", "the whole source"),
    "domain": ("domena", "domain"),
    "files": ("pliki", "files"),
    "fetch": ("do pobrania", "to fetch"),
    "stored": ("w magazynie", "stored"),
    "new": ("nowa wersja", "new version"),
    "unchanged": ("bez zmian", "unchanged"),
    "written": ("zapisany", "written"),
    "values": ("{count} wartości, ok. {size}", "{count} values, about {size}"),
    "whole_file": (
        "cały plik dostawcy, ok. {size}",
        "the provider's file, about {size}",
    ),
    "unknown": ("rozmiar nieznany", "size unknown"),
    "total": (
        "razem do pobrania: {count} plik(i), ok. {size}",
        "to fetch in all: {count} file(s), about {size}",
    ),
    "needs": ("pobranie wymaga", "a run needs"),
    "credentials": (
        "plików z poświadczeniami {names}",
        "the credential files {names}",
    ),
    "extra": ("dodatku {extra}: {install}", "the extra {extra}: {install}"),
    "root_refused": ("katalog magazynu odrzucony", "store root refused"),
    "nested_store": (
        "leży w innym magazynie albo go zawiera: {store}",
        "lies in another store or holds one: {store}",
    ),
    "not_empty": ("zawiera inne pliki", "holds other files"),
    "replica": ("jest kopią tylko do odczytu", "is a read-only copy"),
    "no_versions": ("magazyn nie ma plików", "the store holds no files"),
    "downloaded": ("pobrano {when}", "downloaded {when}"),
    "stale": (
        "ścieżka bez wersji wskazuje inną wersję",
        "the path without a version holds another one",
    ),
    "missing": ("brak ścieżki bez wersji", "no path without a version"),
    "write": ("zapis", "write"),
    "replace": ("zastąpienie", "replace"),
    "conflict": ("konflikt", "conflict"),
    "marker": ("znacznik", "marker"),
    "created": ("utworzono magazyn", "store created"),
    "already": ("już jest magazynem Kogi", "already Koga's store"),
    "domain_valid": (
        "Konfiguracja domeny jest poprawna:",
        "The domain configuration is valid:",
    ),
    "boundaries": ("granice otwarte", "open boundaries"),
    "meshes": ("siatki", "meshes"),
    "vertical_crs": ("układ wysokościowy", "system of heights"),
    "vertical_epoch": ("epoka", "epoch"),
    "points": ("punkty wyjściowe", "output points"),
    "file": ("plik", "file"),
    "inline": ("podana wprost", "given inline"),
}
"""Every text of the renderings: Polish, English."""


def text(key: str, lang: str, **values: object) -> str:
    """Return a text of :data:`TEXTS` in ``lang`` with its values filled in.

    Parameters
    ----------
    key : str
        The key.
    lang : {"pl", "en"}
        The language.
    **values : object
        The values of its ``{name}`` fields.

    Returns
    -------
    str
        The text.

    Examples
    --------
    >>> text("values", "en", count=10, size="40 B")
    '10 values, about 40 B'
    """
    polish, english = TEXTS[key]
    chosen = english if lang == "en" else polish
    return chosen.format(**values) if values else chosen


def _decimal(value: float, lang: str, digits: int = 1) -> str:
    shown = f"{value:.{digits}f}"
    return shown.replace(".", ",") if lang == "pl" else shown


def human_size(size: int, lang: str = "en") -> str:
    """Return a size in decimal units (B, kB, MB, GB, TB).

    Parameters
    ----------
    size : int
        The size [B].
    lang : {"pl", "en"}, optional
        The language of the decimal separator.

    Returns
    -------
    str
        The size with its unit.

    Examples
    --------
    >>> human_size(45_898_848)
    '45.9 MB'
    """
    value = float(size)
    for unit in ("B", "kB", "MB", "GB"):
        if value < 1000:
            return f"{size} B" if unit == "B" else f"{_decimal(value, lang)} {unit}"
        value /= 1000
    return f"{_decimal(value, lang)} TB"


def _count(value: int, lang: str) -> str:
    grouped = f"{value:,}"
    return grouped.replace(",", "\u00a0") if lang == "pl" else grouped


def _header(result: Mapping[str, Any], lang: str) -> list[str]:
    lines = [
        f"  {text('source', lang)}: {result['source']} - {result.get('title', '')}"
    ]
    if result.get("mode") == "store":
        root = f"{result.get('root')} ({result.get('root_source')})"
        lines.append(f"  {text('store', lang)}: {root}")
    elif result.get("output_dir"):
        lines.append(f"  {text('directory', lang)}: {result['output_dir']}")
    if result.get("start"):
        lines.append(f"  {text('period', lang)}: {result['start']} - {result['end']}")
    else:
        lines.append(f"  {text('period', lang)}: {text('static', lang)}")
    area = result.get("area")
    shown = text("area_value", lang, **area) if area else text("whole", lang)
    lines.append(f"  {text('area', lang)}: {shown}")
    domain = result.get("domain")
    if domain:
        lines.append(f"  {text('domain', lang)}: {domain['id']} ({domain.get('path')})")
    return lines


def _units(units: Sequence[Mapping[str, Any]], lang: str) -> list[str]:
    lines = [f"  {text('files', lang)}:"]
    for unit in units:
        estimate = unit.get("estimated_size_bytes")
        size = text("unknown", lang) if estimate is None else human_size(estimate, lang)
        values = (
            text("whole_file", lang, size=size)
            if unit.get("values") is None
            else text(
                "values", lang, count=_count(int(unit["values"]), lang), size=size
            )
        )
        lines.append(
            f"    {unit['label']}: {text(str(unit['status']), lang)}; {values}"
        )
        lines.append(f"      {unit.get('path')}")
    return lines


def _plan(result: Mapping[str, Any], lang: str) -> list[str]:
    lines = [text("plan_title", lang)]
    if "source" not in result:
        for target in result.get("targets", []):
            lines.append(f"  {text(str(target['action']), lang)}: {target['path']}")
        if not result.get("targets") and not result.get("root_conflict"):
            lines.append(f"  {result.get('root')}: {text('already', lang)}")
    else:
        lines.extend(_header(result, lang))
        lines.extend(_units(result.get("units", []), lang))
        fetched = [
            unit for unit in result.get("units", []) if unit["status"] == "fetch"
        ]
        size = human_size(int(result.get("estimated_size_bytes", 0)), lang)
        lines.append(f"  {text('total', lang, count=len(fetched), size=size)}")
        missing = [
            f"{entry['name']} ({', '.join(entry['files'])})"
            for entry in result.get("credentials", [])
            if not entry["present"]
        ]
        dependency = result.get("dependency") or {}
        needs = []
        if missing:
            needs.append(text("credentials", lang, names=", ".join(missing)))
        if dependency and not dependency.get("installed", True):
            needs.append(
                text("extra", lang, **{k: dependency[k] for k in ("extra", "install")})
            )
        if needs:
            lines.append(f"  {text('needs', lang)}: {'; '.join(needs)}")
    conflict = result.get("root_conflict")
    if conflict:
        reason = text(str(conflict["reason"]), lang, store=conflict.get("store"))
        lines.append(f"  {text('root_refused', lang)}: {reason}")
    return lines


def _download(result: Mapping[str, Any], lang: str) -> list[str]:
    lines = [text("download_title", lang), *_header(result, lang)]
    lines.extend(_units(result.get("units", []), lang))
    return lines


def _domain(result: Mapping[str, Any], lang: str) -> list[str]:
    domain = result["domain"]
    origin = (
        f"{text('file', lang)} {result['path']} (SHA-256 {result['sha256']})"
        if result.get("path")
        else text("inline", lang)
    )
    output = domain.get("output") or {}
    epoch = domain.get("vertical_epoch")
    since = "" if epoch is None else f", {text('vertical_epoch', lang)} {epoch}"
    return [
        text("domain_valid", lang),
        f"  {result['id']}: {result['title']}",
        f"  {origin}",
        f"  {text('area', lang)}: {text('area_value', lang, **domain['extent'])}",
        f"  {text('boundaries', lang)}: "
        + ", ".join(item["id"] for item in domain["open_boundaries"]),
        f"  {text('meshes', lang)}: " + ", ".join(domain["meshes"]),
        f"  {text('vertical_crs', lang)}: {domain['vertical_crs']}{since}",
        f"  {text('points', lang)}: {len(output.get('points', []))}",
    ]


def _store_init(result: Mapping[str, Any], lang: str) -> list[str]:
    status = "created" if result.get("status") == "created" else "already"
    return [
        f"{result['root']} ({result['root_source']}): {text(status, lang)}",
        f"  {text('marker', lang)}: {result['marker']}",
    ]


def _store_versions(result: Mapping[str, Any], lang: str) -> list[str]:
    copy = f"; {text('replica', lang)}" if result["replica"] else ""
    lines = [f"{result['root']} ({result['root_source']}){copy}"]
    for item in result["versions"]:
        when = text("downloaded", lang, when=item["downloaded_at"])
        size = human_size(item["size_bytes"], lang)
        link = "" if item["link"] == "ok" else f"; {text(item['link'], lang)}"
        lines.append(f"  {item['version']}/{item['file']}: {size}, {when}{link}")
    if not result["versions"]:
        lines.append(f"  {text('no_versions', lang)}")
    return lines


RENDERERS: Final[Mapping[str, Renderer]] = {
    "koga-plan/1": _plan,
    "koga-fields-download/1": _download,
    "koga-domain-validate/1": _domain,
    "koga-store-init/1": _store_init,
    "koga-store-versions/1": _store_versions,
}
"""Koga's renderings by the schema of the result."""
