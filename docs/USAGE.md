# Koga: usage guide

## Installation

Koga needs Python 3.12 or newer and has no release tag yet; install a commit of `develop`:
`uv tool install "git+https://github.com/Daldek/Koga.git@d34da08cfc5b102cd033558175054d8c9c981707"`. ERA5, CERRA and
GTSM come from the Climate Data Store and need the extra `cds`
(`uv tool install "koga[cds] @ git+https://github.com/Daldek/Koga.git@d34da08cfc5b102cd033558175054d8c9c981707"`) and
the credentials of [Fields](#2-fields).

## 1. A domain

A domain is a `koga-domain/1` YAML file; [configs/baltic.yaml](../configs/baltic.yaml)
is the Baltic (variant B, the open boundary Hanstholm–Lindesnes). Check it:

```bash
koga domain validate --config-file configs/baltic.yaml
```

Every problem comes at once in `details.errors`, each with its `location`
(`open_boundaries[0].points[1]`). Quote values YAML would read otherwise: a country
code `'NO'` (YAML reads `NO` as false), dates.

## 2. Fields

Plan first; the plan is offline and needs neither credentials nor extras:

```bash
koga fields download --product gtsm --start 2017-01-01 --end 2017-01-31 --check
```

| Source | Unit | About one month |
|---|---|---|
| `era5` (Baltic extent) | a month | 46 MB |
| `cerra` | a month, two files | 10.2 GB (whole grid) |
| `gtsm` | a whole month | 1.6 GB (every output location) |
| `cmems-phy` | a day's native file of the whole Baltic, about 46 MB | 1.4 GB |
| `cmems-wav` | a day's native file of the whole Baltic, about 210 MB | 6.5 GB |
| `cmems-mdt` | one static file | 2.4 MB |
| `ehype` | the files of a record, whole | v3.1.8: 905 MB once; FLOWS2C-EH: unknown until 2027 |

A day's file of `cmems-wav` has the hours 01:00 to 00:00 of the next day, so the download
lacks the first 00:00 of the period: give `--start` a day earlier when a run needs it
(notice `first_hour_absent`).

`ehype` takes SMHI's v3.1.8 record (1960–2018) for the days before 2000 and
FLOWS2C-EH (2000–2024) from 2000. FLOWS2C-EH is under embargo on Zenodo until
2026-12-31: until then the days to 2018 come from v3.1.8 (notice `record_embargoed`)
and a period reaching 2019–2024 is refused (`no_data`, reason `embargoed`).

The Climate Data Store needs the extra `cds` and two credentials, its API address and
your personal access token (accept each dataset's licence in your CDS profile);
Copernicus Marine's public bucket and Zenodo need nothing. Each credential stands
alone in a key file:

| Credential | Read first | Without that file |
|---|---|---|
| `CDSAPI_URL`: `https://cds.climate.copernicus.eu/api` | `~/.config/nogat/keys/koga-cdsapi-url.key` | the file `CDSAPI_URL_FILE` names |
| `CDSAPI_KEY`: the token | `~/.config/nogat/keys/koga-cdsapi-key.key` | the file `CDSAPI_KEY_FILE` names |

`~/.config/nogat` is the user configuration directory of Nogat (on macOS
`~/Library/Application Support/nogat`, on Windows `%LOCALAPPDATA%\nogat\nogat`).
Create the files; the second command waits for the token, then Enter and Ctrl+D:

```bash
install -d -m 700 ~/.config/nogat/keys
(umask 077; cat > ~/.config/nogat/keys/koga-cdsapi-key.key)
(umask 077; echo https://cds.climate.copernicus.eu/api > ~/.config/nogat/keys/koga-cdsapi-url.key)
```

- A fixed file wins over the file a variable names, for each credential apart.
- The variables `CDSAPI_URL` and `CDSAPI_KEY` are never read: a command that needs the
  credentials stops while one is set (`validation_error`, reason
  `credential_in_environment`), so unset them. A variable `*_FILE` that is set and blank
  stops it too (`key_file_unnamed`).
- A key file that is there but cannot be used is an error, never a missing credential:
  `io_error` when it is unreadable (`key_file_unreadable`) or open to every account
  (`key_file_open`; mode 600, or 640 for a group), `data_error` when it is empty or
  holds more than one value (`key_file_malformed`).
- Koga passes both values to cdsapi, so `~/.cdsapirc` is neither read nor created, and
  prints neither. `fields download --check` lists each credential with `present` and
  its `files`; `config show` says also which file each one comes from (`source`) and
  whether a fixed file hides a named one (`hidden`).

Run a long download as a user unit (DEV-17.6), which finds the fixed files by itself:

```bash
systemd-run --user --unit=koga-fields --collect -p MemoryMax=3G \
  -p StandardOutput=file:/srv/data/koga/fields.log -p StandardError=file:/srv/data/koga/fields.err \
  koga fields download --product era5 --domain-file configs/baltic.yaml \
  --start 2023-10-01 --end 2023-10-31
```

The store keeps each file under `fields/<source>/<area>/versions/<label>_<sha8>/`
(`whole` for a source served whole, the record's name for E-HYPE) with its sidecar;
`fields/<source>/<area>/<file>` is a link to the current version; `koga store versions`
names that version. A second run skips what is
stored; `--force` fetches again and keeps the old version. `--output-dir DIR` writes
plain files instead, with `PROVENANCE.json` that says where each comes from. A file of
that name that is not Nogat's stops the call, with `--force` too.

## 3. The store

`koga store init [--root DIR]` prepares a root; the first download creates it
anyway. The root comes from `--root`, `KOGA_ROOT`, `[koga] root` of `nogat.toml` or
`<data_dir>/koga`; `config show` reports it (`store`), and so does every download
result (`root`, `root_source`).

`koga store versions [--product era5] [--json]` names the current version of every
stored file, the one downloaded last. Read the file under `version`: the path without a
version is a link, and `link` says whether it is up to date. A broken current version is
an error; `koga fields download ... --force` fetches it again.

To copy a store to another host, put an empty `koga-replica.json` in the root of the copy.
Koga reads it and never writes it.

## Capabilities

| Task | CLI | MCP tool | Source and licence |
|---|---|---|---|
| Check a domain | `koga domain validate` | `koga_domain_validate` | – |
| Fetch ERA5, CERRA, GTSM-ERA5 | `koga fields download --product era5\|cerra\|gtsm` | `koga_fields_download` | C3S, CC BY 4.0 |
| Fetch the Baltic reanalyses (daily native files, the MDT) | `koga fields download --product cmems-phy\|cmems-wav\|cmems-mdt` | `koga_fields_download` | Copernicus Marine licence |
| Fetch E-HYPE river discharge | `koga fields download --product ehype` | `koga_fields_download` | SMHI, CC BY 4.0 (Zenodo) |
| Prepare the store | `koga store init` | `koga_store_init` | – |
| Name the current versions | `koga store versions` | `koga_store_versions` | – |
| Settings and credentials | `koga config show` | `koga_config_show` | – |

## For AI agents

- [llms.txt](https://raw.githubusercontent.com/Daldek/Koga/main/llms.txt) and
  [AGENTS.md](https://raw.githubusercontent.com/Daldek/Koga/main/AGENTS.md), generated
  from the catalog (`koga commands guide --format agents|llms`).
- `koga commands list`, `koga commands schema --command "fields download"`.
- Results are `koga-result/1` envelopes, errors `koga-error/1`; `--check` plans every
  writing command without effects.

## MCP server

```sh
claude mcp add koga -- uvx --from "koga[mcp,cds] @ git+https://github.com/Daldek/Koga.git@d34da08cfc5b102cd033558175054d8c9c981707" koga mcp --allow-dir /srv/data/koga
```

`--allow-dir DIR` limits file access; without `--allow-writes` every download is a
plan; `--tools` selects families (`domain`, `fields`, `store`, `config`, `commands`).

## REST server

`koga server` (extra `server`) serves the catalog over HTTP on `127.0.0.1:8074`
(`--host`, `--port`, or the setting `port`): each command at `/api/v1/<group>/<verb>`,
`GET /api/v1/server` (`nogat-server/1`) and `GET /api/v1/openapi.json`. It takes no file
path and does not serve `fields download` or `store init`; give `domain validate` its
`config` inline.

`commands batch` and `config show` need the run key in the header `X-API-Key`: the value
alone in `~/.config/nogat/keys/koga-api.key` (Linux; mode `0600`), else in the file
`KOGA_API_KEY_FILE` names; without a key they answer `401`. The server answers for
`localhost`, the loopback addresses and `--host`; name in `hosts` a public name, a
container's name or the address behind `--host 0.0.0.0`, or it answers `403`. One client
gets `request_limit` requests in `request_window` seconds and `job_limit` active jobs,
else `429`. With `keys/koga-front.key` (else the file `KOGA_FRONT_KEY_FILE` names), a
line `<client> <64 hexadecimal digits>` per key, every request but `/health` needs
`Authorization: Bearer <key>`, and `commands batch` and `config show` answer `403`. A
key in a variable, a blank `*_FILE` variable or a file open to others stops the start.
These rules are Szkarpawa's
([its guide](https://github.com/Daldek/Szkarpawa/blob/main/docs/USAGE.md#the-server)).

## Related tools

Producers: Szkarpawa (framework), Hydraulik (engines, `hydraulik-boundary/1`),
Kartograf (EMODnet), Obserwator (gauges, rivers), Oceanolog (tide and surge analysis).
Consumers: Hydraulik's child models through `hydraulik-boundary/1` (later steps).

## Errors and exit codes

The shared registry:
[ERROR_REGISTRY.md](https://github.com/Daldek/Nogat/blob/main/standards/ERROR_REGISTRY.md).

| Code | Exit | Typical cause |
|---|---|---|
| `validation_error` | 2 | a bad option: day, bbox, period, exclusive options; a credential in the environment |
| `data_error` | 7 | an invalid domain file (`details.errors`), marker, key file or fetched file |
| `io_error` | 9 | an output that cannot be written, a key file that is unreadable or open to every account |
| `forbidden` | 12 | credentials missing or refused, a path outside `--allow-dir` |
| `missing_dependency` | 6 | the extra `cds` is not installed |
| `no_data` | 14 | a period or area outside the source |

## Data and licensing

Settings come from the option, `KOGA_<KEY>`, `NOGAT_<KEY>`, `nogat.toml`
(`[koga]`, `[nogat]`), the default ([.env.example](../.env.example)). The store root is
`--root`, `KOGA_ROOT`, `[koga] root` or `<data_dir>/koga`; each file keeps every
version under `versions/<label>_<sha8>/` with a `koga-meta/1` sidecar (request,
licence and credit, SHA-256), so back a store up with a copy that keeps hard links
(`rsync -aH`). A source may withdraw old versions (CERRA and the reanalyses are
re-processed): keep the store. The credentials of the Climate Data Store come from key
files only ([Fields](#2-fields)). Copernicus Marine's native files are read from its
public bucket and E-HYPE from Zenodo, both without an account. C3S data are CC BY
4.0; Copernicus Marine data are under the Copernicus Marine Service licence; E-HYPE
(SMHI) is CC BY 4.0, each record cited in its sidecar.

