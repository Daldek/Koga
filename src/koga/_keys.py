"""Credentials from key files (Nogat DEV-13.1, DEV-18.4).

A credential ``<NAME>``, such as ``CDSAPI_KEY``, is read from its fixed file
``<config>/nogat/keys/koga-<name>.key`` (``koga-cdsapi-key.key``), and only without that
file from the file the variable ``<NAME>_FILE`` names. The variable ``<NAME>``, which
would hold the value itself, stops the command. A file that is there but cannot be used
stops it too: it never means that there is no credential. No error shows a value.
"""

from __future__ import annotations

import os
import stat
from pathlib import Path

from szkarpawa import config_path
from szkarpawa.exceptions import InputDataError, InvalidParameterError, SzkarpawaError

__all__ = ["credential", "credential_files", "keys_dir"]


def keys_dir() -> Path:
    """Return ``<config>/nogat/keys``, the directory of the fixed key files.

    ``<config>/nogat`` is the user configuration directory of the ecosystem;
    ``NOGAT_CONFIG`` moves ``nogat.toml``, never the keys.

    Returns
    -------
    pathlib.Path
        The directory, which need not exist.
    """
    return config_path({}).parent / "keys"


def credential_files(name: str) -> tuple[str, str]:
    """Return the two places a credential is read from, in order (DEV-18.6).

    Parameters
    ----------
    name : str
        The credential, such as ``CDSAPI_KEY``.

    Returns
    -------
    tuple of str
        The fixed file, relative to ``<config>/nogat``, and the variable that names
        another one.

    Examples
    --------
    >>> credential_files("CDSAPI_KEY")
    ('keys/koga-cdsapi-key.key', 'CDSAPI_KEY_FILE')
    """
    return f"keys/koga-{name.lower().replace('_', '-')}.key", f"{name}_FILE"


def _present(path: Path) -> bool:
    """Whether a file is there, readable or not; ``Path.exists`` hides a refusal."""
    try:
        path.lstat()
    except (FileNotFoundError, NotADirectoryError):
        return False
    return True


def credential(name: str) -> str | None:
    """Return a credential from its key file; ``None`` when it has none.

    Parameters
    ----------
    name : str
        The credential, such as ``CDSAPI_KEY``.

    Returns
    -------
    str or None
        The one value of the file, without the whitespace around it.

    Raises
    ------
    InvalidParameterError
        ``validation_error`` (``credential_in_environment``) when the variable
        ``name`` is set.
    SzkarpawaError
        ``io_error``: the file cannot be read (``key_file_unreadable``) or is open to
        every account (``key_file_open``).
    InputDataError
        ``data_error`` (``key_file_malformed``): the file is empty or holds more than
        one value.
    """
    fixed_name, variable = credential_files(name)
    fixed = keys_dir() / Path(fixed_name).name
    if os.environ.get(name, "").strip():
        raise InvalidParameterError(
            f"{name} holds a credential's value in the environment: keep it in the "
            f"key file {fixed} or in the file {variable} names",
            details={"reason": "credential_in_environment", "variable": name},
            hint=f"Unset {name}.",
        )
    named = os.environ.get(variable, "").strip()
    path = fixed
    try:
        if not _present(fixed):
            if not named:
                return None
            path = Path(os.path.expanduser(named))
        mode = path.stat().st_mode
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise SzkarpawaError(
            f"The key file {path} of {name} cannot be read: {type(exc).__name__}",
            code="io_error",
            details={"reason": "key_file_unreadable", "path": str(path)},
            hint="Give your account a readable text file, or remove what names it.",
        ) from None  # a decoding error carries the file's bytes
    if os.name == "posix" and mode & stat.S_IRWXO:
        raise SzkarpawaError(
            f"The key file {path} of {name} is open to every account",
            code="io_error",
            details={"reason": "key_file_open", "path": str(path)},
            hint=f"Close it: chmod 600 {path}",
        )
    values = text.split()
    if len(values) != 1:
        problem = "holds more than one value" if values else "is empty"
        raise InputDataError(
            f"The key file {path} of {name} {problem}",
            details={"reason": "key_file_malformed", "path": str(path)},
            hint="Keep the value alone in the file.",
        )
    return values[0]
