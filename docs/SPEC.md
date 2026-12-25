# Koga — specification (phase 0)

Koga is the model of a sea on Hydraulik's engines ([ADR-001](decisions/001-koga.md)). This file says what each
command of 0.1.0 does; the decisions behind it are in [DECISIONS.md](DECISIONS.md).

## 1. Purpose and boundaries

Koga owns a sea's domain, forcing, calibration, validation, hindcast and products;
Hydraulik owns the engines; Obserwator the observations; Kartograf the static spatial
data. Phase 0 holds the domain, the
fields and the store; the trial model, not started, builds on Kartograf's EMODnet (K1,
Kartograf `v0.12.0`) and Hydraulik's engines (H0, Hydraulik `v0.1.0`).

## 2. Commands

### 2.1 `domain validate`

Input: `config_file` (YAML or JSON) or `config` (inline), exactly one. Checks
`koga-domain/1` (`src/koga/schemas/koga-domain-1.schema.json`) and the rules beyond it:
a non-empty extent with every position inside, names given once, refinements finer
than their mesh, polygons of three distinct vertices, a non-empty curtain band, no key
given twice, values JSON can hold. Result `koga-domain-validate/1`: `id`, `title`,
`path`, `sha256`, `domain`. Errors: `not_found`; `data_error` for a file and
`validation_error` for `config`, both with `details.errors` (`location`, `message`).

### 2.2 `fields download`

Input: `product`; `start` and `end` (days, UTC; none for `cmems-mdt`); `bbox` or
`domain_file` (at most one; required for ERA5, the one source cut to an area); `root`
or `output_dir` (at most one); `force`; `check`. The period becomes units: a calendar
month of the Climate Data Store (CERRA two: analyses and forecasts; GTSM-ERA5 widened
to whole months, `period_widened`), a day's native file of Copernicus Marine's bucket
(the whole Baltic, anonymous HTTPS; that of `cmems-wav` begins at 01:00,
`first_hour_absent`), the static MDT file, or the whole files of the
E-HYPE records on Zenodo that cover the period (`record_whole`; under FLOWS2C-EH's
embargo the days to 2018 from v3.1.8, `record_embargoed`, later days `no_data` with
reason `embargoed`). A source served whole ignores an area (`area_not_subset`). Each
unit has its provider's request, file name `koga_<source>[_<area>]_<label>.<nc|zip>`
and an estimated size: 4 B per value of the Climate Data Store, a native file's
typical size, a record's file size (unknown for FLOWS2C-EH until it opens).

- `check`: `koga-plan/1`, offline: targets, units (`fetch` or `stored`), the
  credentials (`name`, `present`, `files`) and the extra a run needs
  (`credentials_missing`, `extra_missing`), a refused root (`root_conflict`:
  `nested_store`, `not_empty`, `replica`).
- Credentials of the Climate Data Store, for a run and a `check` that fetch from it:
  `CDSAPI_URL` and `CDSAPI_KEY`, each from
  `<config>/nogat/keys/koga-cdsapi-url.key` or `koga-cdsapi-key.key`, without it from
  the file `CDSAPI_URL_FILE` or `CDSAPI_KEY_FILE` names. A value in the environment is
  `validation_error` (`credential_in_environment`), and so is a `*_FILE` variable that
  is set and blank (`key_file_unnamed`); a file that cannot be used is `io_error`
  (`key_file_unreadable`, `key_file_open`) or `data_error` (`key_file_malformed`).
- Store mode: the root is inspected before any request; a unit whose current version
  the same request produced is skipped without `force` (`already_stored`), and a broken
  current version is `data_error` (`broken_version`), which `force` mends; each fetched file is checked (NetCDF or ZIP),
  hashed, given a `koga-meta/1` sidecar and published as a version; status `new` or
  `unchanged`. Result `koga-fields-download/1`.
- Plain mode: files flat in `output_dir`, with `PROVENANCE.json` (`nogat-provenance/1`,
  Nogat DAT-7.1) in place of sidecars: of each file its producer, dataset, request,
  moment of download, SHA-256 and the provider's lines. The entries of other files in it
  are kept; a file of that name in another form is `output_exists`, with `force` too.
  Otherwise `output_exists` without `force`, `output_in_store` for a directory in any
  store, both before any request.

Errors: `validation_error`, `not_found`, `conflict`, `forbidden`
(`missing_credentials`, `invalid_credentials`, `access_refused`, a default root outside
MCP's allowed directories), `missing_dependency`, `source_unavailable`, `no_data`,
`store_unavailable`, `data_error`, `io_error`. Not served by the REST server.

### 2.3 `store init`

Writes `koga-store.json` into a new or empty root or one holding only Koga's layout;
`unchanged` for Koga's store; `conflict` otherwise. Result `koga-store-init/1`. Not
served by the REST server.

### 2.4 `store versions`

The current version of each stored file, the one downloaded last (Nogat DAT-8.2): its
directory below the root (`version`), its standard path (`slot`), origin, SHA-256 and
moment of download. The standard path is only a link; `link` says whether it holds the
current version (`ok`, `stale`, `missing`; notice `link_not_current`). The next `fields
download` of the file mends it. A current version that is gone or of another size is
`data_error` (`broken_version`), and so is a sidecar that cannot be read
(`invalid_sidecar`): the version before it is never given. Result
`koga-store-versions/1`. Not served by the REST server.

A root with `koga-replica.json` is a copy of a store (DAT-8.1): `store versions` reads it,
`fields download` and `store init` refuse it (`conflict`, reason `replica`).

### 2.5 The framework's commands

`config show` (settings; `CDSAPI_URL`, `CDSAPI_KEY` and the server's keys, each with its
`state`, `files`, `source` and `hidden`, never a value; `store`: the root, where
it comes from, whether it exists and its size)
and `commands list|schema|guide|batch`.

The REST server listens on `127.0.0.1` and the setting `port`, 8074 by default; its
settings (`hosts`, `request_limit`, `request_window`, `job_limit`) and its key files
(`keys/koga-api.key`, `keys/koga-front.key`) are Szkarpawa's.

## 3. Documents

`koga-domain/1`, `koga-domain-validate/1`, `koga-fields-download/1`, `koga-plan/1`,
`koga-store-init/1`, `koga-store-versions/1`, `koga-meta/1`, `koga-store/1`: JSON Schemas in
`src/koga/schemas/`, checked against the documents by `tests/contract`.

## 4. Non-functional

Offline tests; provider credentials from key files only; the Climate Data Store through
cdsapi (60 s timeout, 5 tries, at most 60 s between them), Copernicus Marine's bucket
and Zenodo over HTTPS with the standard library (60 s timeout, three tries by Nogat's
`nogat_http.py`: no answer, a 408, 429 or 5xx is asked again after 2 s and 4 s or the
provider's `Retry-After`, up to a minute; a 404 is `no_data`, a 401 or 403 `forbidden`,
any other answer fails at once, and a file shorter than its `Content-Length` is
`data_error`); every request names Koga, its version and its address (DAT-9.3);
every write atomic per file; a store needs hard links (DEV-19.15).
