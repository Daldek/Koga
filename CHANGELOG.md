# Changelog

All notable changes to Koga. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow
[Semantic Versioning](https://semver.org/) (Nogat REL-1.1).

## [Unreleased]

Phase 0, the skeleton ([ADR-001](docs/decisions/001-koga.md)).

### Added

- Koga on Szkarpawa `v0.5.0`: the CLI `koga`, the Python API (`run_command` and the
  others), the MCP and REST servers, `config show` and `commands list|schema|guide|batch`.
- `interface/`, the snapshot of Koga's public interfaces (Nogat AGI-4.5): its catalog,
  command line, MCP tools, OpenAPI and routes, library, configuration defaults and
  error codes, written by Szkarpawa (`uv run python -m szkarpawa.testing.interface
  write --tool koga.tool:TOOL --directory interface`); the gate fails while it is
  stale (`tests/contract/test_interface_snapshot.py`).
- `domain validate`: the configuration of a domain, `koga-domain/1` (YAML or JSON, its
  JSON Schema in the package), every problem at once with its location;
  `configs/baltic.yaml`, the Baltic with its boundary in the western Skagerrak.
- `fields download`: ERA5, CERRA and GTSM-ERA5 from the Climate Data Store (extra
  `cds`), the daily native files of the Baltic physics and wave reanalyses and the MDT
  from Copernicus Marine's public bucket, and SMHI's E-HYPE river discharge from Zenodo
  (v3.1.8 for 1961–2019, FLOWS2C-EH for 2000–2024 once its embargo ends on
  2026-12-31), into Koga's store with `koga-meta/1` sidecars and versions or as plain
  files; `--check` plans offline with each file's request and estimated size;
  credentials from the environment only, no copyleft library ([ADR-001](docs/decisions/001-koga.md), erratum 1).
- `store init` and Koga's store: the root `[koga] root`, the marker
  `koga-store.json`, nested stores and foreign files refused.
- `AGENTS.md`, `llms.txt`, the JSON Schemas of every document, the E-HYPE intake note.

### Changed

- The working documents (progress note, plans) are kept outside the repository and the
  documentation is neutral (Nogat ECO-116, DOC-1.9): the examples name the store
  `/srv/data/koga` and the credentials file `~/.config/koga/cds.env`, as does the hint of
  a missing CDS credential.
