# Koga: usage guide

## Installation

Koga needs Python 3.12 or newer and has no release tag; install the `develop` branch:
`uv tool install "git+https://github.com/Daldek/Koga.git@develop"`. ERA5, CERRA and
GTSM come from the Climate Data Store and need the extra `cds`
(`uv tool install "koga[cds] @ git+https://github.com/Daldek/Koga.git@develop"`) and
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
koga fields download --source gtsm --start 2017-01-01 --end 2017-01-31 --check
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

`ehype` takes SMHI's v3.1.8 record (1961–2019) for the days before 2000 and
FLOWS2C-EH (2000–2024) from 2000. FLOWS2C-EH is under embargo on Zenodo until
2026-12-31: until then the days to 2019 come from v3.1.8 (notice `record_embargoed`)
and a period reaching 2020–2024 is refused (`no_data`, reason `embargoed`).

The Climate Data Store needs `CDSAPI_URL` (`https://cds.climate.copernicus.eu/api`)
and `CDSAPI_KEY` (your personal access token; accept each dataset's licence in your
CDS profile) in the environment and the extra `cds`; Copernicus Marine's public bucket
and Zenodo need nothing. Keep the two variables in a file only you can read,
`~/.config/nogat/secrets/koga.env` (chmod 600), and run a download as a user unit that
loads it (DEV-17.6):

```bash
systemd-run --user --unit=koga-fields --collect \
  -p EnvironmentFile=$HOME/.config/nogat/secrets/koga.env -p MemoryMax=3G \
  -p StandardOutput=file:/data/koga/fields.log -p StandardError=file:/data/koga/fields.err \
  koga fields download --source era5 --domain-file configs/baltic.yaml \
  --start 2023-10-01 --end 2023-10-31
```

Koga reads no file with keys and passes both values to cdsapi, so `~/.cdsapirc` is
neither read nor created.

The store keeps each file under `fields/<source>/<area>/versions/<label>_<sha8>/`
(`whole` for a source served whole, the record's name for E-HYPE) with its sidecar;
`fields/<source>/<area>/<file>` is the current version. A second run skips what is
stored; `--force` fetches again and keeps the old version. `--output-dir DIR` writes
plain files instead.

## 3. The store

`koga store init [--root DIR]` prepares a root; the first download creates it
anyway. The root comes from `--root`, `KOGA_ROOT`, `[koga] root` of `nogat.toml` or
`<data_dir>/koga`; `config show` does not show it yet (Szkarpawa#4), every download
result does (`root`, `root_source`).

## Capabilities

| Task | CLI | MCP tool | Source and licence |
|---|---|---|---|
| Check a domain | `koga domain validate` | `koga_domain_validate` | – |
| Fetch ERA5, CERRA, GTSM-ERA5 | `koga fields download --source era5\|cerra\|gtsm` | `koga_fields_download` | C3S, CC BY 4.0 |
| Fetch the Baltic reanalyses (daily native files, the MDT) | `koga fields download --source cmems-phy\|cmems-wav\|cmems-mdt` | `koga_fields_download` | Copernicus Marine licence |
| Fetch E-HYPE river discharge | `koga fields download --source ehype` | `koga_fields_download` | SMHI, CC BY 4.0 (Zenodo) |
| Prepare the store | `koga store init` | `koga_store_init` | – |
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
claude mcp add koga -- uvx --from "koga[mcp,cds] @ git+https://github.com/Daldek/Koga.git@develop" koga mcp --allow-dir /data/koga
```

`--allow-dir DIR` limits file access; without `--allow-writes` every download is a
plan; `--tools` selects families (`domain`, `fields`, `store`, `config`, `commands`).

## Related tools

Producers: Szkarpawa (framework), Hydraulik (engines, `hydraulik-boundary/1`),
Kartograf (EMODnet), Obserwator (gauges, rivers), Oceanolog (tide and surge analysis).
Consumers: Hydraulik's child models through `hydraulik-boundary/1` (later steps).

## Errors and exit codes

The shared registry:
[ERROR_REGISTRY.md](https://github.com/Daldek/Nogat/blob/main/standards/ERROR_REGISTRY.md).

| Code | Exit | Typical cause |
|---|---|---|
| `validation_error` | 2 | a bad option: day, bbox, period, exclusive options |
| `data_error` | 7 | an invalid domain file (`details.errors`), marker or fetched file |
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
re-processed): keep the store. Credentials: `CDSAPI_URL` and `CDSAPI_KEY` (accept each
dataset's licence in your CDS profile), from the environment only; Koga passes them to
cdsapi, which then reads no `~/.cdsapirc`, and Koga reads or writes no file with keys.
Keep them in a file only you can read, such as `~/.config/nogat/secrets/koga.env`
(chmod 600), and run downloads as user units that load it:
`systemd-run --user --unit=koga-fields --collect -p
EnvironmentFile=$HOME/.config/nogat/secrets/koga.env koga fields download ...`
([.env.example](../.env.example)). Copernicus Marine's native files are read from its
public bucket and E-HYPE from Zenodo, both without an account. C3S data are CC BY
4.0; Copernicus Marine data are under the Copernicus Marine Service licence; E-HYPE
(SMHI) is CC BY 4.0, each record cited in its sidecar.

