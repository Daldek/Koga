"""Operations of the group ``domain``."""

from __future__ import annotations

from typing import Any

from koga.domain import load_domain, parse_domain

__all__ = ["domain_validate"]


def domain_validate(
    *, config_file: str | None = None, config: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Check a domain configuration and return it (``domain validate``).

    Parameters
    ----------
    config_file : str, optional
        A YAML or JSON file of ``koga-domain/1``.
    config : dict, optional
        The configuration inline; exactly one of the two is given.

    Returns
    -------
    dict
        ``id``, ``title``, ``path`` and ``sha256`` of the file (``None`` inline) and
        the configuration in the present names of its fields (``domain``).

    Raises
    ------
    NotFoundError
        ``not_found`` for a missing file.
    InputDataError
        ``data_error`` for a file that is not a valid configuration; every problem in
        ``details.errors``.
    InvalidParameterError
        ``validation_error`` (``invalid_domain``) for an inline configuration that is
        not valid.

    Examples
    --------
    >>> from koga.catalog.domain import EXAMPLE_DOMAIN
    >>> domain_validate(config=dict(EXAMPLE_DOMAIN))["id"]
    'gdansk-bay'
    """
    domain = (
        load_domain(config_file)
        if config_file is not None
        else parse_domain(config, option="config")
    )
    return {
        "id": domain.id,
        "title": domain.title,
        "path": None if domain.path is None else str(domain.path),
        "sha256": domain.sha256,
        "domain": domain.document,
    }
