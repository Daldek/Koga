"""The configuration of a domain, ``koga-domain/1``: reading it and checking it.

A domain is a YAML (or JSON) file that says where Koga's model of a sea lies (ADR-001,
decision 4): its extent, its open boundaries with the quantity imposed on each and
the field that gives it, its meshes by name, independent of the engine, the tide's
potential, the system of its water levels with its epoch and its output points. It
names no path: the data live in Koga's store.

A configuration with the old ``datum`` (``name``, ``epoch``) is read for good and
returned with ``vertical_crs`` and ``vertical_epoch`` (Nogat DAT-1.2, DAT-5.2). A key
the schema does not name is passed over, with the notice ``unknown_field``.

:func:`load_domain` reads a file with PyYAML's safe loader, refusing a key given twice,
and :func:`parse_domain` checks a document, first against the package's JSON Schema
(``koga/schemas/koga-domain-1.schema.json``), then against the rules a schema cannot
state: an extent that is not empty, every position inside it, names given once, a
refinement finer than its mesh, a polygon of three distinct vertices, a curtain whose
band is not empty. Every problem is reported at once, each with its location
(``open_boundaries[0].points[1]``), so a file is repaired in one pass.
"""

from __future__ import annotations

import functools
import hashlib
import json
import math
import os
from collections import Counter
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Any, Final

import yaml
from jsonschema import Draft202012Validator
from szkarpawa import (
    InputDataError,
    InvalidParameterError,
    NotFoundError,
    UnknownField,
    notify,
    vertical_crs,
)

__all__ = [
    "DOMAIN_SCHEMA",
    "MAX_BYTES",
    "Domain",
    "Problem",
    "domain_problems",
    "load_domain",
    "parse_domain",
]

DOMAIN_SCHEMA: Final = "koga-domain/1"
"""The schema of a domain's configuration."""
MAX_BYTES: Final = 1 << 20
"""The largest configuration Koga reads [B]."""
_SLACK: Final = 1e-9
_MESSAGE_CHARS: Final = 300


@dataclass(frozen=True)
class Problem:
    """One problem of a configuration.

    Attributes
    ----------
    location : str
        Where it is: ``open_boundaries[0].points[1]``; empty for the whole document.
    message : str
        What is wrong.
    """

    location: str
    message: str

    def to_dict(self) -> dict[str, str]:
        """Return ``{"location", "message"}``."""
        return {"location": self.location, "message": self.message}


@dataclass(frozen=True)
class Domain:
    """A checked configuration of a domain.

    Attributes
    ----------
    document : dict
        The configuration as read, JSON-native, in the present names.
    path : pathlib.Path or None
        The file it was read from; ``None`` for a document given inline.
    sha256 : str or None
        The SHA-256 of the file.
    """

    document: dict[str, Any]
    path: Path | None = None
    sha256: str | None = None

    @property
    def id(self) -> str:
        """str: the domain's name."""
        return str(self.document["id"])

    @property
    def title(self) -> str:
        """str: what the domain covers."""
        return str(self.document["title"])

    @property
    def extent(self) -> dict[str, float]:
        """dict: ``west``, ``south``, ``east`` and ``north`` [deg]."""
        return {key: float(value) for key, value in self.document["extent"].items()}

    def reference(self) -> dict[str, Any]:
        """Return how a product names its domain: ``{"id", "path", "sha256"}``."""
        return {
            "id": self.id,
            "path": None if self.path is None else str(self.path),
            "sha256": self.sha256,
        }


class _Loader(yaml.SafeLoader):
    """PyYAML's safe loader that refuses a key given twice in a mapping."""


def _mapping(loader: _Loader, node: yaml.MappingNode) -> dict[Any, Any]:
    loader.flatten_mapping(node)
    seen: set[Any] = set()
    for key_node, _value in node.value:
        key = loader.construct_object(key_node, deep=True)
        if key in seen:
            raise yaml.constructor.ConstructorError(
                "while reading a mapping",
                node.start_mark,
                f"the key {key!r} is given twice",
                key_node.start_mark,
            )
        seen.add(key)
    return loader.construct_mapping(node, deep=True)


_Loader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mapping)


def _closed(schema: Any) -> Any:
    """Return a schema whose objects refuse the keys they do not name."""
    if isinstance(schema, list):
        return [_closed(item) for item in schema]
    if not isinstance(schema, dict):
        return schema
    closed = {key: _closed(value) for key, value in schema.items()}
    if schema.get("type") == "object" and "properties" in schema:
        closed.setdefault("additionalProperties", False)
    return closed


@functools.cache
def _validator(*, closed: bool = False) -> Draft202012Validator:
    text = (
        resources.files("koga") / "schemas" / "koga-domain-1.schema.json"
    ).read_text(encoding="utf-8")
    schema = json.loads(text)
    return Draft202012Validator(_closed(schema) if closed else schema)


def _unknown_keys(document: Mapping[str, Any]) -> list[str]:
    """Return the location of every key of a valid document its schema does not name."""
    return sorted(
        _location([*error.absolute_path, key])
        for error in _validator(closed=True).iter_errors(document)
        if error.validator == "additionalProperties"
        for key in error.instance
        if key not in error.schema["properties"]
    )


def _in_present_names(document: Mapping[str, Any]) -> dict[str, Any]:
    """Return a valid document with ``vertical_crs`` in place of the old ``datum``."""
    present = {key: value for key, value in document.items() if key != "datum"}
    if "vertical_crs" not in present:
        datum = document["datum"]
        present["vertical_crs"] = vertical_crs(datum["name"])
        present["vertical_epoch"] = datum["epoch"]
    return present


def _location(parts: Iterator[object] | list[object]) -> str:
    text = ""
    for part in parts:
        text += (
            f"[{part}]"
            if isinstance(part, int)
            else (f".{part}" if text else str(part))
        )
    return text


def _short(message: str) -> str:
    return (
        message if len(message) <= _MESSAGE_CHARS else message[:_MESSAGE_CHARS] + "..."
    )


def _native(value: object, location: list[object]) -> Iterator[Problem]:
    """Yield a problem for every value that JSON cannot hold (a date, a NaN)."""
    if isinstance(value, Mapping):
        for key, item in value.items():
            if not isinstance(key, str):
                yield Problem(_location(location), f"the key {key!r} must be text")
            else:
                yield from _native(item, [*location, key])
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from _native(item, [*location, index])
    elif isinstance(value, float) and not math.isfinite(value):
        yield Problem(_location(location), f"{value} is not a finite number")
    elif value is not None and not isinstance(value, str | int | float | bool):
        yield Problem(
            _location(location),
            f"{value!r} is a {type(value).__name__}, not a number or text (quote it)",
        )


def _inside(position: list[float], extent: Mapping[str, float]) -> bool:
    longitude, latitude = position
    return (
        extent["west"] - _SLACK <= longitude <= extent["east"] + _SLACK
        and extent["south"] - _SLACK <= latitude <= extent["north"] + _SLACK
    )


def _twice(names: list[str], location: str) -> Iterator[Problem]:
    for name, count in Counter(names).items():
        if count > 1:
            yield Problem(location, f"the name {name!r} is given {count} times")


def _rules(document: Mapping[str, Any]) -> Iterator[Problem]:
    """Yield the problems of a schema-valid document that its schema cannot state."""
    extent = document["extent"]
    if not (extent["west"] < extent["east"] and extent["south"] < extent["north"]):
        yield Problem("extent", "the extent is empty: west < east and south < north")
        return
    if document.get("vertical_crs") == "MSL" and "vertical_epoch" not in document:
        yield Problem("vertical_epoch", "MSL needs its years, such as 1986-2005")
    outside = "lies outside the extent"
    boundaries = document["open_boundaries"]
    yield from _twice([item["id"] for item in boundaries], "open_boundaries")
    for number, boundary in enumerate(boundaries):
        points = boundary["points"]
        for index, point in enumerate(points):
            where = f"open_boundaries[{number}].points[{index}]"
            if not _inside(point, extent):
                yield Problem(where, f"{point} {outside}")
            if index and point == points[index - 1]:
                yield Problem(where, "repeats the point before it")
    for name, mesh in document["meshes"].items():
        refinements = mesh.get("refinements", [])
        yield from _twice([item["id"] for item in refinements], f"meshes.{name}")
        for number, refinement in enumerate(refinements):
            where = f"meshes.{name}.refinements[{number}]"
            if refinement["cell_size_m"] >= mesh["cell_size_m"]:
                yield Problem(
                    f"{where}.cell_size_m",
                    "a refinement must be finer than its mesh's cell_size_m "
                    f"({mesh['cell_size_m']})",
                )
            ring = refinement["polygon"]
            if len({tuple(point) for point in ring}) < 3:
                yield Problem(f"{where}.polygon", "needs three distinct vertices")
            for index, point in enumerate(ring):
                if not _inside(point, extent):
                    yield Problem(f"{where}.polygon[{index}]", f"{point} {outside}")
    output = document.get("output", {})
    points = output.get("points", [])
    yield from _twice([item["id"] for item in points], "output.points")
    for number, point in enumerate(points):
        if not _inside(point["position"], extent):
            yield Problem(
                f"output.points[{number}].position", f"{point['position']} {outside}"
            )
    curtain = output.get("curtain")
    if curtain is not None and not curtain["isobath_m"][0] < curtain["isobath_m"][1]:
        yield Problem(
            "output.curtain.isobath_m", "the band is empty: give [shallow, deep]"
        )


def domain_problems(document: object) -> list[Problem]:
    """List every problem of a configuration (empty when it is valid).

    Parameters
    ----------
    document : object
        The configuration as read.

    Returns
    -------
    list of Problem
        By location; the rules beyond the schema are checked once the schema holds.

    Examples
    --------
    >>> [p.location for p in domain_problems({"schema": "koga-domain/1"})][:2]
    ['', '']
    """
    if document is None:
        return [Problem("", "the configuration is empty")]
    problems = list(_native(document, []))
    if problems:
        return problems
    found = sorted(
        _validator().iter_errors(document),
        key=lambda error: (_location(list(error.absolute_path)), error.message),
    )
    problems = [
        Problem(
            _location(list(error.absolute_path)),
            "'vertical_crs' is a required property"
            if error.validator == "anyOf"
            else _short(error.message),
        )
        for error in found
    ]
    if not problems and isinstance(document, Mapping):
        problems = list(_rules(document))
    return problems


def parse_domain(
    document: object,
    *,
    path: Path | None = None,
    sha256: str | None = None,
    option: str = "config",
) -> Domain:
    """Check a configuration and return it, in the present names of its fields.

    A key the schema does not name is passed over, with the notice ``unknown_field``.

    Parameters
    ----------
    document : object
        The configuration as read.
    path : pathlib.Path, optional
        The file it was read from: a problem is then a ``data_error``.
    sha256 : str, optional
        The SHA-256 of that file.
    option : str, optional
        The option that gave an inline configuration, named by its error.

    Returns
    -------
    Domain
        The checked configuration.

    Raises
    ------
    InputDataError
        ``data_error`` (``invalid_domain``) for a file, with every problem in
        ``details.errors``.
    InvalidParameterError
        ``validation_error`` (``invalid_domain``) for an inline document, the same.
    """
    problems = domain_problems(document)
    if problems:
        first = problems[0]
        where = f"{first.location}: " if first.location else ""
        message = (
            f"The domain configuration has {len(problems)} problem(s), the first "
            f"{where}{first.message}"
        )
        errors = [problem.to_dict() for problem in problems]
        hint = "Fix every entry of details.errors (location, message) and check again."
        if path is not None:
            raise InputDataError(
                message,
                details={
                    "reason": "invalid_domain",
                    "path": str(path),
                    "errors": errors,
                },
                hint=hint,
            )
        raise InvalidParameterError(
            message,
            details={"option": option, "reason": "invalid_domain", "errors": errors},
            hint=hint,
        )
    if not isinstance(document, dict):
        raise TypeError("a valid configuration is a mapping")
    if unknown := _unknown_keys(document):
        notify(UnknownField(fields=unknown))
    return Domain(_in_present_names(document), path, sha256)


def load_domain(path: str | os.PathLike[str], *, option: str = "config_file") -> Domain:
    """Read a configuration file (YAML or JSON) and check it.

    Parameters
    ----------
    path : str or os.PathLike
        The file.
    option : str, optional
        The option that named it, for its errors.

    Returns
    -------
    Domain
        The checked configuration with the file's path and SHA-256.

    Raises
    ------
    NotFoundError
        ``not_found`` when the file is missing or is not a file.
    InputDataError
        ``data_error``: a file larger than :data:`MAX_BYTES` (``too_large``), not
        UTF-8 (``invalid_encoding``), not YAML (``invalid_yaml``, with ``line`` and
        ``column``) or not a valid configuration (``invalid_domain``).
    """
    file = Path(os.fspath(path))
    if not file.is_file():
        reason = "not_a_file" if file.exists() else "path_missing"
        raise NotFoundError(
            f"The domain configuration {file} is not a file",
            details={"option": option, "path": str(file), "reason": reason},
            hint="Give the path of a koga-domain/1 YAML file.",
        )
    size = file.stat().st_size
    if size > MAX_BYTES:
        raise InputDataError(
            f"The domain configuration {file} has {size} bytes, more than {MAX_BYTES}",
            details={"reason": "too_large", "path": str(file), "size_bytes": size},
        )
    data = file.read_bytes()
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise InputDataError(
            f"The domain configuration {file} is not UTF-8: {exc}",
            details={"reason": "invalid_encoding", "path": str(file)},
        ) from exc
    try:
        document = yaml.load(text, Loader=_Loader)
    except yaml.YAMLError as exc:
        mark = getattr(exc, "problem_mark", None)
        details: dict[str, Any] = {"reason": "invalid_yaml", "path": str(file)}
        if mark is not None:
            details |= {"line": mark.line + 1, "column": mark.column + 1}
        raise InputDataError(
            f"The domain configuration {file} is not valid YAML: {exc}",
            details=details,
            hint="Fix the YAML at details.line and details.column.",
        ) from exc
    return parse_domain(
        document, path=file, sha256=hashlib.sha256(data).hexdigest(), option=option
    )
