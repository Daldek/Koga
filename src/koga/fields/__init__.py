"""The fields of Koga: the model data that force and check a sea's model.

Koga fetches them itself (Nogat plan ``2026-12-09-koga``, ADR-001, decision 6): ERA5,
CERRA and GTSM-ERA5 from the Copernicus Climate Data Store, and the Baltic Sea
reanalyses of the Copernicus Marine Service. :mod:`koga.fields.sources` declares each
source once (its provider's dataset, variables, grid, licence),
:mod:`koga.fields.planning` turns a call into units, one file each, with their
requests and estimated sizes, and :mod:`koga.fields.fetchers` runs a unit's request
with the provider's client (the extras ``cds`` and ``cmems``) and the user's
credentials from the environment (Nogat DEV-18.4).
"""
