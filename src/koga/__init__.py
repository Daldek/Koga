"""Koga: a model of a sea on Hydraulik's engines, as a library, a CLI and servers.

Koga is the regional hydrodynamic model of the Baltic Sea in the Nogat ecosystem, and
of any other sea by configuration (Nogat plan ``2026-12-09-koga``;
docs/decisions/001-koga.md). Its first step, phase 0, holds the configuration of a
domain (``koga-domain/1``), the fields that force and check the model (ERA5, CERRA
and GTSM-ERA5 from the Copernicus Climate Data Store, the Baltic reanalyses of the
Copernicus Marine Service), fetched into Koga's store (``[koga] root``, sidecars
``koga-meta/1``), and the store itself. The engines are Hydraulik's.

The public API is exactly :data:`__all__` (AGI-7.1): the error classes, the error
registry, the five functions that drive any command of the catalog (AGI-2.1) --
:func:`list_commands`, :func:`command_schema`, :func:`validate_command`,
:func:`check_command` and :func:`run_command` -- and the two that write and read its
command lines, :func:`format_command` and :func:`parse_command`. The catalog is
declared once in :data:`koga.tool.TOOL`, from which Szkarpawa makes the command line,
the MCP and REST servers and the agent guides.

Importing the package reads no files, uses no network and imports no heavy library:
the functions import the catalog when they are first called.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

from szkarpawa.exceptions import (
    ERROR_CODES,
    CalculationError,
    ConflictError,
    ForbiddenPathError,
    InputDataError,
    InvalidParameterError,
    MissingDependencyError,
    NotFoundError,
    OutputError,
    SzkarpawaError,
)

if TYPE_CHECKING:
    from szkarpawa import CommandResult, Document, ParsedCommand

__version__ = "0.1.0.dev0"
__author__ = "Piotr de Bever"

__all__ = [
    "ERROR_CODES",
    "CalculationError",
    "ConflictError",
    "ForbiddenPathError",
    "InputDataError",
    "InvalidParameterError",
    "MissingDependencyError",
    "NotFoundError",
    "OutputError",
    "SzkarpawaError",
    "__version__",
    "check_command",
    "command_schema",
    "format_command",
    "list_commands",
    "parse_command",
    "run_command",
    "validate_command",
]


def list_commands(*, limit: int | None = None, cursor: str | None = None) -> Document:
    """List the commands of the catalog.

    Parameters
    ----------
    limit : int, optional
        Commands per page; ``None`` lists all of them.
    cursor : str, optional
        ``page.next_cursor`` of the previous page.

    Returns
    -------
    Document
        The ``koga-command-list/1`` document (``to_dict()``, ``to_json()``).

    Raises
    ------
    InvalidParameterError
        If ``limit`` or ``cursor`` is invalid.

    Examples
    --------
    >>> import koga
    >>> koga.list_commands().to_dict()["schema"]
    'koga-command-list/1'
    """
    from koga.tool import TOOL

    return TOOL.list_commands(limit=limit, cursor=cursor)


def command_schema(command: str, /) -> Document:
    """Describe one command: options, result, effects, rules, examples and errors.

    Parameters
    ----------
    command : str
        Command name (``"fields download"``) or ``operation_id``
        (``"koga_fields_download"``).

    Returns
    -------
    Document
        The ``koga-commands/1`` document holding that command.

    Raises
    ------
    NotFoundError
        If the command does not exist; ``details.suggestions`` lists similar names.

    Examples
    --------
    >>> import koga
    >>> koga.command_schema("fields download").to_dict()["commands"][0]["name"]
    'fields download'
    """
    from koga.tool import TOOL

    return TOOL.command_schema(command)


def validate_command(command: str, /, **options: Any) -> dict[str, Any]:
    """Validate the options of a command and fill in the defaults, without effects.

    Parameters
    ----------
    command : str
        Command name or ``operation_id``.
    **options
        The options of the command, named as in its catalog entry.

    Returns
    -------
    dict
        The normalized options with the defaults applied.

    Raises
    ------
    NotFoundError
        If the command does not exist.
    InvalidParameterError
        If an option is unknown, missing, of the wrong type or out of range
        (``details.option`` and ``details.reason`` say which).

    Examples
    --------
    >>> import koga
    >>> koga.validate_command("fields download", source="gtsm")["check"]
    False
    """
    from koga.tool import TOOL

    return TOOL.validate_command(command, options)


def check_command(command: str, /, **options: Any) -> CommandResult:
    """Plan a writing command without effects (the plan of ``--check``).

    ``fields download`` and ``store init`` return the plan of their files; a command
    that writes nothing has no plan.

    Parameters
    ----------
    command : str
        Command name or ``operation_id`` of a command that writes files.
    **options
        The options of the command.

    Returns
    -------
    CommandResult
        The result envelope with ``check`` true.

    Raises
    ------
    InvalidParameterError
        If the command is read-only (it has no plan) or the options are invalid.
    """
    from koga.tool import TOOL

    return TOOL.check_command(command, options)


def run_command(command: str, /, **options: Any) -> CommandResult:
    """Run a command of the catalog and return its result envelope.

    Parameters
    ----------
    command : str
        Command name or ``operation_id``.
    **options
        The options of the command, named as in its catalog entry.

    Returns
    -------
    CommandResult
        The ``koga-result/1`` envelope (``to_dict()``, ``to_json()``).

    Raises
    ------
    SzkarpawaError
        The error of the command, with ``code``, ``details`` and ``hint``.

    Examples
    --------
    >>> import koga
    >>> from koga.catalog.domain import EXAMPLE_DOMAIN
    >>> envelope = koga.run_command("domain validate", config=dict(EXAMPLE_DOMAIN))
    >>> envelope.to_dict()["result"]["id"]
    'gdansk-bay'
    """
    from koga.tool import TOOL

    return TOOL.run_command(command, options)


def format_command(
    command: str,
    options: Mapping[str, Any] | None = None,
    run: Mapping[str, Any] | None = None,
) -> str:
    """Write the canonical command line of a call (AGI-2.1).

    Parameters
    ----------
    command : str
        Command name (``"fields download"``) or ``operation_id``.
    options : Mapping[str, Any], optional
        The options of the call, named as in the catalog entry (JSON-native values;
        ``None`` is "not given").
    run : Mapping[str, Any], optional
        Run flags: ``json``, ``verbose``, ``quiet`` (booleans) and ``lang``
        (``"pl"`` or ``"en"``).

    Returns
    -------
    str
        ``koga <group> <verb> --option value ...``.

    Examples
    --------
    >>> import koga
    >>> koga.format_command("fields download", {"source": "gtsm", "check": True})
    'koga fields download --source gtsm --check'
    """
    from koga.tool import TOOL

    return TOOL.format_command(command, options, run=run)


def parse_command(line: str) -> ParsedCommand:
    """Read a command line of Koga (AGI-2.1).

    Parameters
    ----------
    line : str
        A line of the program, ``koga <group> <verb> --option value ...``.

    Returns
    -------
    ParsedCommand
        The command, its options and its run flags.

    Examples
    --------
    >>> import koga
    >>> koga.parse_command("koga fields download --source gtsm --check").command
    'fields download'
    """
    from koga.tool import TOOL

    return TOOL.parse_command(line)
