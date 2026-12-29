# Changelog

All notable changes to Koga. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow
[Semantic Versioning](https://semver.org/) (Nogat REL-1.1).

## [0.3.1] - 2026-12-29

Update public servers to this release.

### Fixed

- Szkarpawa `v0.9.0` → `v0.9.1`: an unexpected failure of the REST server answers one
  fixed sentence with an `error_id`, no longer the exception's text, in which a path of
  the server could stand; the server's log has the cause under that id. The memory of
  the server is bounded: of request bodies, of answers and of the results of ended jobs
  ([Szkarpawa's
  changelog](https://github.com/Daldek/Szkarpawa/blob/v0.9.1/CHANGELOG.md)).

## [0.3.0] - 2026-12-27

### Added

- `store versions`: the current version of every stored file and whether the link at its
  standard path holds it; a broken current version is an error (Nogat DAT-8.2).
- Plain files have `PROVENANCE.json` beside them (`nogat-provenance/1`, DAT-7.1); a file
  of that name in another form is never replaced, not even with `--force`.
- `koga-replica.json` makes a store a read-only copy (DAT-8.1).
- The lines of the providers in the envelope of `fields download` and in the sidecars
  (`attribution`); the label of a version in `extra.version`.
- A request that a provider answers with 429 is sent again, by Nogat's `nogat_http.py`,
  and every request names Koga's address (DAT-9.3).

### Fixed

- A `nogat.toml` that is not valid TOML, not UTF-8 or cannot be read is told: the notice
  `settings_file_ignored` with the `problem`. The defaults hold, as before; nothing said so.
- In `commands schema` `--output`, `--force`, `--check`, `--limit`, `--cursor` and the options of `commands` have a `label`, their name for a person, in English and in
  Polish (Nogat AGI-2.3), which a form shows.

## [0.2.0] - 2026-12-26

### Added

- `koga.fields.conventions` and [FORMULAS](docs/FORMULAS.md): what a value in the files
  of ERA5, GTSM-ERA5, Copernicus Marine and E-HYPE stands for (its day and zone, an
  instant, a mean or a sum, the code of a gap), each checked against a piece of a
  provider's file (Nogat CMP-1.8). The files are stored as they come, as before.

### Changed

- A domain names the system of its levels in `vertical_crs` (`BSCD2000`, `EPSG:9651`) and
  `vertical_epoch` (Nogat DAT-5.2). A configuration with `datum` (`name`, `epoch`) is read
  too, and `domain validate` returns it in the new names; one with both that says two
  things is refused.

### Fixed

- `fields download`: the discharge of E-HYPE v3.1.8 is offered for 1960 to 2018, the years
  its files hold; 0.1.0 offered 1961 to 2019.

## [0.1.0] - 2026-12-26

Phase 0, the skeleton ([ADR-001](docs/decisions/001-koga.md)).

### Added

- Koga on Szkarpawa `v0.7.0`: the CLI `koga`, the Python API (`run_command` and the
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
  no copyleft library ([ADR-001](docs/decisions/001-koga.md), erratum 1).
- `fields download --product cmems-wav` tells that a day's file has the hours 01:00 to
  00:00 of the next day, so the first 00:00 of the period is not in the download
  (`first_hour_absent`).
- `store init` and Koga's store: the root `[koga] root`, the marker
  `koga-store.json`, nested stores and foreign files refused.
- `AGENTS.md`, `llms.txt`, the JSON Schemas of every document, the E-HYPE intake note.
- The settings `port`, `hosts` and `job_limit` of `koga server`, and the keys of its
  clients (Nogat AGI-6.13): `keys/koga-front.key` or the file `KOGA_FRONT_KEY_FILE`
  names.
- Szkarpawa's contract suite runs on Koga (`tests/contract/test_tool_contract.py`):
  the error of every command on the command line (Nogat ERR-3), the MCP server and the
  OpenAPI document against the catalog (AGI-5.13, AGI-6.6), the library (AGI-7.1)
  and the server against Tuga's conformance suite (AGI-6.13).

### Changed

- The command line keeps one convention (Nogat AGI §3). No release carried the old forms,
  so none is kept:

  | Before | Now |
  |---|---|
  | `fields download --source` | `--product`; a result keeps its field `source` |
  | `root_source` `environment` | `env` |
  | `details.reason` `required`, `missing` (a domain file) | `missing_option`, `path_missing` |

- `config show` reports the store: `root`, `source`, `name`, `exists`, `size_bytes`
  (Nogat DEV-18.6).
- `start` and `end` declare the format `date`. Progress names each file as its download
  begins. A person reads the notices and errors in Polish or English (`--lang`); they go
  to stderr.
- Koga imports only Szkarpawa's public names (Nogat AGI-7.1); it needs
  Szkarpawa 0.7.0. A page of `commands schema` ends before 20,000 characters.
- **Breaking:** the credentials of the Climate Data Store come from key files (Nogat
  DEV-13.1, DEV-18.4): `~/.config/nogat/keys/koga-cdsapi-url.key` and
  `koga-cdsapi-key.key`, each without its file from the one `CDSAPI_URL_FILE` or
  `CDSAPI_KEY_FILE` names. `CDSAPI_URL` or `CDSAPI_KEY` set in the environment stops
  `fields download` and its `--check` (`validation_error`, reason
  `credential_in_environment`): move each value to its file and unset the variable. A
  key file that is unreadable, open to every account or writable by its group, empty or
  of several values is an error, never a missing credential, and so is a `*_FILE`
  variable that is set and blank ([USAGE](docs/USAGE.md#2-fields)).
- The plan of `fields download` gives the `files` each credential is read from;
  `config show` gives each one's `state`, `files`, `source` and `hidden` (Nogat
  DEV-18.6).
- **`koga server` listens on `127.0.0.1:8074`**, the port Nogat's registry gives Koga
  (HUB-2.10), instead of 8070, which is Hydrolog's. To do: open the new address, or keep
  the old one with `--port`, `KOGA_PORT` or `port` in `[koga]`.
- **The run key of the server comes from a file only** (Nogat DEV-13.1). To do: move it
  to `~/.config/nogat/keys/koga-api.key`, mode `0600`, or to the file
  `KOGA_API_KEY_FILE` names, and unset `KOGA_API_KEY`, which now stops the server and
  `config show`; a blank `KOGA_API_KEY_FILE` stops them too.
- The server is that of Szkarpawa 0.7.0, whose CHANGELOG lists each
  change: it answers `403` for a host that is not `localhost`, a loopback address,
  `--host` or in `hosts`, `429` above 300 requests of a client in 60 s, and `api` of
  `nogat-server/1` is relative (`../v1`). To do: name a public name, a container's name
  or the address behind `--host 0.0.0.0` in `hosts`; raise `request_limit` for a client
  that sends more.
- Install commands are exact (Nogat REL-5.1): the plan and the hint of a missing extra
  give the Git address with the release tag of the running version, or with the installed
  commit of a development version (`uv sync --all-extras` in a checkout); the README, the
  usage guide, `AGENTS.md` and `llms.txt` name a commit instead of the branch `develop`.
  `tests/contract/test_install_commands.py` reads every install command.
- The working documents (progress note, plans) are kept outside the repository and the
  documentation is neutral (Nogat ECO-116, DOC-1.9): the examples name the store
  `/srv/data/koga`.
