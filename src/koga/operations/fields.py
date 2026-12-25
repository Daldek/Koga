"""Operations of the group ``fields``."""

from __future__ import annotations

import datetime as dt
import importlib.metadata
import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from szkarpawa import (
    ConflictError,
    Notice,
    OperationOutput,
    OutputError,
    OutputPlan,
    cite,
    conflict_error,
    plan_directory,
    plan_outputs,
    report_progress,
    staging_directory,
)

from koga import __version__
from koga.catalog.notices import notice
from koga.domain import Domain, load_domain
from koga.fields.fetchers import (
    EXTRAS,
    credentials_report,
    dependency_report,
    fetch,
    require_credentials,
    require_dependency,
    verify_container,
)
from koga.fields.planning import Area, Plan, Unit, parse_day, plan_units
from koga.fields.sources import SOURCES, FieldSource, Record, credit_lines
from koga.operations._common import allowed_root, plan_document
from koga.provenance import PROVENANCE_FILE, add_entry, entries, refuse_foreign
from koga.store import (
    Published,
    StoreRoot,
    Version,
    ensure_store,
    find_version,
    inspect_root,
    link_state,
    link_version,
    meta_document,
    moment_text,
    publish,
    sha256_file,
    staging,
    store_around,
    store_root,
)

__all__ = ["fields_download"]


@dataclass(frozen=True)
class _Call:
    """What every mode needs: the source, its plan, the domain and the notices."""

    source: FieldSource
    plan: Plan
    domain: Domain | None
    notices: list[Notice]


def _prepare(
    source: str,
    start: str | None,
    end: str | None,
    bbox: list[float] | None,
    domain_file: str | None,
) -> _Call:
    spec = SOURCES[source]
    first = None if start is None else parse_day(start, "start")
    last = None if end is None else parse_day(end, "end")
    domain = (
        None if domain_file is None else load_domain(domain_file, option="domain_file")
    )
    area: Area | None = None
    if bbox is not None:
        area = Area.from_bbox(bbox)
    elif domain is not None:
        area = Area(**domain.extent)
    notices: list[Notice] = []
    if area is not None and not spec.by_area:
        notices.append(
            notice("area_not_subset", source=spec.id, coverage=spec.coverage)
        )
    plan = plan_units(spec, start=first, end=last, area=area if spec.by_area else None)
    if plan.widened and plan.start is not None and plan.end is not None:
        notices.append(
            notice(
                "period_widened",
                source=spec.id,
                start=plan.start.isoformat(),
                end=plan.end.isoformat(),
            )
        )
    if spec.from_first_hour and plan.start is not None and plan.end is not None:
        notices.append(
            notice(
                "first_hour_absent",
                source=spec.id,
                start=plan.start.isoformat(),
                before=(plan.start - dt.timedelta(days=1)).isoformat(),
                after=(plan.end + dt.timedelta(days=1)).isoformat(),
            )
        )
    for record in plan.records:
        notices.append(
            notice(
                "record_whole",
                source=spec.id,
                record=record.doi,
                start=record.first_day.isoformat(),
                end=record.last_day.isoformat(),
            )
        )
    if plan.replaced is not None and plan.replaced.available_from is not None:
        notices.append(
            notice(
                "record_embargoed",
                record=plan.replaced.doi,
                available_from=plan.replaced.available_from.isoformat(),
                replacement=plan.records[0].doi,
            )
        )
    return _Call(spec, plan, domain, notices)


def _described(call: _Call) -> dict[str, Any]:
    """Return what the plan and the result say about the call."""
    spec, plan = call.source, call.plan
    return {
        "source": spec.id,
        "title": spec.title,
        "dataset": spec.dataset,
        "provider_dataset": spec.provider_dataset,
        "doi": spec.doi,
        "variables": list(spec.variables),
        "start": None if plan.start is None else plan.start.isoformat(),
        "end": None if plan.end is None else plan.end.isoformat(),
        "area": None if plan.area is None else plan.area.to_dict(),
        "domain": None if call.domain is None else call.domain.reference(),
        "records": [record.doi for record in plan.records],
    }


def _readiness(spec: FieldSource) -> tuple[dict[str, Any], list[Notice]]:
    """Return what a run of the plan still needs: its credentials and its extra."""
    credentials = credentials_report(spec.service)
    dependency = dependency_report(spec.service)
    notices: list[Notice] = []
    missing = [entry["name"] for entry in credentials if not entry["present"]]
    if missing:
        notices.append(notice("credentials_missing", credentials=missing))
    if dependency is not None and not dependency["installed"]:
        notices.append(
            notice(
                "extra_missing",
                extra=dependency["extra"],
                package=dependency["package"],
                install=dependency["install"],
            )
        )
    return {"credentials": credentials, "dependency": dependency}, notices


def _client(spec: FieldSource) -> dict[str, str | None]:
    if spec.service not in EXTRAS:
        return {"package": "koga", "version": __version__}
    package = EXTRAS[spec.service][1]
    try:
        version: str | None = importlib.metadata.version(package)
    except importlib.metadata.PackageNotFoundError:
        version = None
    return {"package": package, "version": version}


def _sidecar(call: _Call, unit: Unit, sha256: str, size: int) -> dict[str, Any]:
    spec = call.source
    now = dt.datetime.now(dt.UTC)
    domain = None
    if call.domain is not None:
        domain = {"id": call.domain.id, "sha256": call.domain.sha256}
    record = unit.record
    owner = spec if record is None else record
    return meta_document(
        version=__version__,
        dataset=spec.dataset if record is None else record.dataset,
        country=spec.country,
        provider=spec.provider,
        size_bytes=size,
        sha256=sha256,
        downloaded_at=now,
        license=owner.licence.to_dict(now.year),
        attribution=credit_lines(owner.credits, [now.date()]),
        request=unit.request,
        extra={
            "source": spec.id,
            "title": spec.title if record is None else record.title,
            "provider_dataset": spec.provider_dataset,
            "provider_title": spec.provider_title,
            "doi": spec.doi if record is None else record.doi,
            "url": unit.url,
            "version": {"label": unit.label, "label_source": "request"},
            "part": unit.part.name,
            "start": None if unit.start is None else unit.start.isoformat(),
            "end": None if unit.end is None else unit.end.isoformat(),
            "area": None if unit.area is None else unit.area.to_dict(),
            "variables": list(spec.variables),
            "domain": domain,
            "client": _client(spec),
        },
    )


def _cite(call: _Call, days: Mapping[Unit, dt.date]) -> None:
    """Give the result the lines of its files' provider (Nogat DEV §20).

    The lines are made anew of the days of the download, one of each kind for all files
    of a source or a record.
    """
    found: dict[Record | None, list[dt.date]] = {}
    for unit, day in days.items():
        found.setdefault(unit.record, []).append(day)
    for record, downloaded in found.items():
        owner = call.source if record is None else record
        cite(credit_lines(owner.credits, downloaded))


def _block(call: _Call, unit: Unit, path: Path, now: dt.datetime) -> dict[str, Any]:
    """Return what ``PROVENANCE.json`` says of a plain file (Nogat DAT-7.1)."""
    record = unit.record
    owner = call.source if record is None else record
    return {
        "producer": {"tool": "koga", "version": __version__},
        "inputs": [
            {
                "provider": call.source.provider,
                "dataset": owner.dataset,
                "downloaded_at": moment_text(now),
                "sha256": sha256_file(path)[0],
                "request": unit.request,
            }
        ],
        "attribution": credit_lines(owner.credits, [now.date()]),
    }


def _store(
    call: _Call, root: str | None, *, force: bool, check: bool
) -> OperationOutput:
    spec, plan = call.source, call.plan
    found: StoreRoot = store_root(root)
    allowed_root(found, given=root is not None)
    state = inspect_root(found.path)
    stored: dict[Unit, Version] = {}
    if not force and state.state == "store":
        for unit in plan.units:
            version = find_version(found.path / unit.directory, unit.name, unit.request)
            if version is not None:
                stored[unit] = version
    pending = [unit for unit in plan.units if unit not in stored]
    notices = list(call.notices)
    if len(pending) < len(plan.units):
        notices.append(
            notice(
                "already_stored",
                source=spec.id,
                count=len(plan.units) - len(pending),
                total=len(plan.units),
            )
        )
    described = {
        **_described(call),
        "mode": "store",
        "root": str(found.path),
        "root_source": found.source,
        "output_dir": None,
    }
    if check:
        conflict = None
        if state.state == "conflict":
            targets = [
                {"option": "root", "path": str(found.path), "action": "conflict"}
            ]
            conflict = {
                "reason": state.reason,
                "store": None if state.store is None else str(state.store),
            }
        else:
            targets = []
            for unit in pending:
                current = found.path / unit.directory / unit.name
                action = "replace" if current.exists() else "write"
                targets.append(
                    {"option": "root", "path": str(current), "action": action}
                )
        units = [
            {
                **unit.to_dict(),
                "status": "fetch" if unit in pending else "stored",
                "path": str(found.path / unit.directory / unit.name),
            }
            for unit in plan.units
        ]
        ready, missing = _readiness(spec) if pending else ({}, [])
        document = plan_document(
            targets,
            **described,
            root_conflict=conflict,
            units=units,
            estimated_size_bytes=sum(
                unit.estimated_size_bytes or 0 for unit in pending
            ),
            **ready,
        )
        return OperationOutput(document, [*notices, *missing], check=True)
    if state.state == "conflict":
        raise state.error(found.path)
    for version in stored.values():
        if link_state(version) != "ok":
            link_version(version.path)
    published: dict[Unit, Published] = {}
    if pending:
        require_dependency(spec.service)
        secrets = require_credentials(spec.service)
        ensure_store(found.path, version=__version__)
        with staging(found.path) as directory:
            for done, unit in enumerate(pending, start=1):
                report_progress(done, len(pending), unit.name)
                target = directory / unit.name
                fetch(unit, target, secrets)
                verify_container(target, Path(unit.name).suffix)
                digest, size = sha256_file(target)
                published[unit] = publish(
                    found.path / unit.directory,
                    label=unit.label,
                    staged=target,
                    sha256=digest,
                    size_bytes=size,
                    sidecar=_sidecar(call, unit, digest, size),
                )
                target.unlink()
    units = []
    for unit in plan.units:
        entry = {
            **unit.to_dict(),
            "current": str(found.path / unit.directory / unit.name),
        }
        if unit in published:
            entry |= {
                "status": published[unit].status,
                "path": str(published[unit].path),
            }
        else:
            entry |= {"status": "stored", "path": str(stored[unit].path)}
        units.append(entry)
    document = {
        **described,
        "units": units,
        "estimated_size_bytes": sum(unit.estimated_size_bytes or 0 for unit in pending),
        "files": [item.to_dict() for item in published.values()],
    }
    today = dt.datetime.now(dt.UTC).date()
    days = {
        unit: stored[unit].downloaded_at.astimezone(dt.UTC).date()
        if unit in stored
        else today
        for unit in plan.units
    }
    _cite(call, days)
    return OperationOutput(document, notices)


def _plain_plan(directory: Path, names: list[str], *, force: bool) -> OutputPlan:
    """Plan the plain files; a directory in any store refuses them all (DEV-19.11).

    The ``PROVENANCE.json`` beside them comes last. One that holds the entries of other
    files is added to; one of another kind is a conflict, with ``force`` too.
    """
    planned = plan_directory("output_dir", directory, names, force=force)
    if store_around(directory) is None:
        beside = directory / PROVENANCE_FILE
        joined = plan_outputs({"output_dir": beside}, force=entries(beside) is not None)
        return OutputPlan((*planned.targets, *joined.targets))
    return OutputPlan(
        tuple(
            type(item)(item.option, item.path, "conflict", "output_in_store")
            if item.reason != "duplicate_output_name"
            else item
            for item in planned.targets
        )
    )


def _plain(
    call: _Call, output_dir: str, *, force: bool, check: bool
) -> OperationOutput:
    spec, plan = call.source, call.plan
    directory = Path(output_dir)
    planned = _plain_plan(directory, [unit.name for unit in plan.units], force=force)
    described = {
        **_described(call),
        "mode": "plain",
        "root": None,
        "root_source": None,
        "output_dir": str(directory),
    }
    if check:
        ready, missing = _readiness(spec)
        document = plan_document(
            planned.document("koga")["targets"],
            **described,
            root_conflict=None,
            units=[
                {
                    **unit.to_dict(),
                    "status": "fetch",
                    "path": str(directory / unit.name),
                }
                for unit in plan.units
            ],
            estimated_size_bytes=plan.estimated_size_bytes,
            **ready,
        )
        return OperationOutput(document, [*call.notices, *missing], check=True)
    in_store = store_around(directory)
    if in_store is not None:
        raise ConflictError(
            f"The output directory {directory} lies in the store {in_store}",
            details={
                "reason": "output_in_store",
                "paths": [str(directory)],
                "store": str(in_store),
            },
            hint="Give a directory outside every store, or write a store with --root.",
        )
    beside = directory / PROVENANCE_FILE
    if [item.path for item in planned.conflicts] == [os.path.abspath(beside)]:
        refuse_foreign(beside)
    error = conflict_error(planned)
    if error is not None:
        raise error
    require_dependency(spec.service)
    secrets = require_credentials(spec.service)
    written: list[Path] = []
    days: dict[Unit, dt.date] = {}
    try:
        with staging_directory(directory, "koga") as stage:
            for done, unit in enumerate(plan.units, start=1):
                report_progress(done, len(plan.units), unit.name)
                staged = stage / unit.name
                fetch(unit, staged, secrets)
                verify_container(staged, Path(unit.name).suffix)
                now = dt.datetime.now(dt.UTC)
                block = _block(call, unit, staged, now)
                target = directory / unit.name
                os.replace(staged, target)
                add_entry(beside, unit.name, block)
                written.append(target)
                days[unit] = now.date()
    except OSError as exc:
        raise _io_error(exc, directory) from exc
    document = {
        **described,
        "units": [
            {**unit.to_dict(), "status": "written", "path": str(directory / unit.name)}
            for unit in plan.units
        ],
        "estimated_size_bytes": plan.estimated_size_bytes,
    }
    _cite(call, days)
    return OperationOutput(
        document,
        call.notices,
        files=[*written, beside],
        replaced=list(planned.replaced),
    )


def _io_error(exc: OSError, directory: Path) -> OutputError:
    return OutputError(
        f"The files cannot be written into {directory}: {exc.strerror or exc}",
        details={"path": str(exc.filename or directory)},
    )


def fields_download(
    *,
    product: str,
    start: str | None = None,
    end: str | None = None,
    bbox: list[float] | None = None,
    domain_file: str | None = None,
    root: str | None = None,
    output_dir: str | None = None,
    force: bool = False,
    check: bool = False,
) -> OperationOutput:
    """Fetch a model field into the store or a directory (``fields download``).

    Parameters
    ----------
    product : str
        A field of :data:`koga.fields.sources.SOURCES`.
    start, end : str, optional
        The first and last day, ``YYYY-MM-DD``; none for ``cmems-mdt``.
    bbox : list of float, optional
        The area ``min_lon, min_lat, max_lon, max_lat`` [deg].
    domain_file : str, optional
        A domain configuration whose extent is the area; not with ``bbox``.
    root : str, optional
        The store root; by default the one of the settings.
    output_dir : str, optional
        Plain files in this directory instead of the store; not with ``root``.
    force : bool, optional
        Store: fetch stored files again; plain: replace existing files.
    check : bool, optional
        Plan without effects and without network.

    Returns
    -------
    OperationOutput
        With ``check``, the plan ``koga-plan/1``: the targets, each unit with its
        request, values, estimated size and status (``fetch`` or ``stored``), the
        credentials and the extra a run needs. Otherwise ``koga-fields-download/1``:
        each unit with its status (``new``, ``unchanged`` or ``stored`` in the store,
        ``written`` in a directory) and the files written.

    Raises
    ------
    InvalidParameterError
        ``validation_error``: a bad day, bbox or period, ``bbox`` with
        ``domain_file`` or ``root`` with ``output_dir`` (``one_of``), a credential's
        value in the environment (``credential_in_environment``).
    SzkarpawaError
        ``no_data`` outside the source's coverage or grid; ``forbidden``
        (``missing_credentials``, ``invalid_credentials``, a root outside the allowed
        directories); ``missing_dependency``; ``source_unavailable``;
        ``store_unavailable``; ``conflict`` (``nested_store``, ``not_empty``,
        ``replica``, ``output_in_store``, ``output_exists``); ``data_error`` for a
        domain file, a marker, a sidecar, a stored version, a key file or a fetched
        file that is not what it should be;
        ``io_error`` for a key file that is unreadable or open to every account.
    """
    call = _prepare(product, start, end, bbox, domain_file)
    if output_dir is not None:
        return _plain(call, output_dir, force=force, check=check)
    return _store(call, root, force=force, check=check)
