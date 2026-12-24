"""The Polish texts of Koga's own errors, by ``details.reason`` (Nogat AGI-9.2).

The command line shows them to a person; the error document stays in English. The
reasons of the options and the files are Szkarpawa's.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Final

__all__ = ["ERROR_TEXTS_PL"]

ERROR_TEXTS_PL: Final[Mapping[str, Sequence[tuple[str, str]]]] = {
    "missing_credentials": (
        (
            "Pobranie wymaga poświadczeń, które nie mają pliku klucza: {credentials}",
            "Miejsca plików podaje koga config show",
        ),
    ),
    "invalid_bbox": (
        (
            "Opcja {flag}: {value} to nie jest obszar",
            "Podaj --bbox min_lon,min_lat,max_lon,max_lat [stopnie, EPSG:4326]",
        ),
    ),
    "invalid_date": (
        ("Opcja {flag}: {value} to nie jest dzień", "Dzień ma postać 2023-10-01"),
    ),
    "order": (("Opcja {flag}: dzień {value} jest wcześniejszy od pierwszego", ""),),
    "invalid_domain": (
        ("Konfiguracja domeny jest niepoprawna: {errors}", "Popraw plik domeny"),
    ),
    "invalid_encoding": (("Plik {path} nie jest tekstem UTF-8", ""),),
    "invalid_yaml": (
        (
            "Plik {path} nie jest poprawnym YAML (wiersz {line}, kolumna {column})",
            "Popraw plik w tym miejscu",
        ),
        ("Plik {path} nie jest poprawnym YAML", "Popraw plik"),
    ),
    "too_large": (("Plik {path} jest za duży: {size_bytes} B", ""),),
    "outside_coverage": (
        (
            "{source} nie ma danych za cały okres: obejmuje dni od {first} do {last}",
            "Podaj okres, który produkt obejmuje",
        ),
        (
            "{source} nie ma danych za cały okres: obejmuje dni od {first}",
            "Podaj okres, który produkt obejmuje",
        ),
    ),
    "embargoed": (
        (
            "Rekord {record} jest objęty embargiem w Zenodo; pliki będą dostępne "
            "{available_from}",
            "Podaj wcześniejszy okres albo poczekaj do tego dnia",
        ),
    ),
    "invalid_credentials": (
        (
            "Dostawca odrzucił poświadczenia",
            "Sprawdź pliki kluczy; ich miejsca podaje koga config show",
        ),
    ),
    "access_refused": (
        (
            "Dostawca odmówił dostępu",
            "Sprawdź, czy konto przyjęło warunki tego zbioru",
        ),
    ),
    "missing_file": (("Dostawca nie dał pliku", "Spróbuj ponownie później"),),
    "empty_file": (("Pobrany plik {path} jest pusty", "Uruchom pobieranie ponownie"),),
    "truncated": (
        (
            "Pobrany plik {path} urywa się po {size_bytes} z {expected_bytes} B",
            "Uruchom pobieranie ponownie",
        ),
    ),
    "unexpected_format": (
        (
            "Pobrany plik {path} nie jest w formacie {expected}",
            "Dostawca zmienił to, co wydaje: zgłoś to razem z poleceniem",
        ),
    ),
    "nested_store": (
        (
            "Katalog magazynu {paths} leżałby w magazynie {store} albo wokół niego",
            "Wybierz katalog poza każdym magazynem: --root",
        ),
    ),
    "not_empty": (
        (
            "Katalog {paths} zawiera inne pliki i nie jest magazynem Kogi",
            "Wybierz pusty albo nowy katalog: --root",
        ),
    ),
    "replica": (
        (
            "Katalog {paths} jest kopią magazynu tylko do odczytu",
            "Zapisuj w magazynie na hoście, który go trzyma, albo podaj inny --root",
        ),
    ),
    "broken_version": (
        (
            "Bieżąca wersja pliku jest uszkodzona: {path}",
            "Pobierz ją ponownie z --force albo odtwórz plik z kopii zapasowej",
        ),
    ),
    "no_marker": (
        (
            "Katalog {path} ma układ Kogi, ale nie ma znacznika magazynu",
            "Uzupełnij go: koga store init",
        ),
    ),
    "invalid_marker": (("Znacznik magazynu {path} jest uszkodzony", ""),),
    "invalid_sidecar": (("Plik metadanych {path} jest uszkodzony", ""),),
}
"""Koga's wordings; a reason that is not here is shown in English."""
