# Koga: a model of a sea on Hydraulik's engines, the Baltic first

Koga is the regional hydrodynamic model of the Baltic Sea, with the Kattegat and the
Skagerrak, in the [Nogat](https://github.com/Daldek/Nogat) ecosystem, and of any other
sea by configuration. Its phase 0 checks the configuration of a domain
(`koga-domain/1`) and fetches the model fields that force and check the model into its
own store: ERA5 and CERRA wind and pressure and GTSM-ERA5 water levels from the
Copernicus Climate Data Store, the native files of the Baltic physics and wave
reanalyses of Copernicus Marine, and SMHI's E-HYPE river discharge from Zenodo. Python
library, CLI (`koga`), MCP and REST servers, all generated from one
command catalog by [Szkarpawa](https://github.com/Daldek/Szkarpawa). The engines
(D-Flow FM, SFINCS) are [Hydraulik](https://github.com/Daldek/Hydraulik)'s.

## When to use

- check a domain's configuration: extent, open boundaries, meshes, datum and output
  points (`domain validate`);
- plan, offline, and fetch the fields of a period: requests, values and estimated
  sizes first (`fields download --check`), then the files with their sidecars
  (`fields download`);
- prepare the store (`store init`).

## When not to use

- Observations (tide gauges, rivers, station wind): use
  [Obserwator](https://github.com/Daldek/Obserwator).
- Bathymetry, coastline, catchments: use [Kartograf](https://github.com/Daldek/Kartograf)
  (EMODnet).
- Tides, surges and mean sea levels of a gauge's record: use
  [Oceanolog](https://github.com/Daldek/Oceanolog).
- Building or running a model: not before Hydraulik's engines (plan step H0).

## Install

Python 3.12 or newer. Koga is not released yet and not on PyPI; it depends on
Szkarpawa by its tag (`szkarpawa @ git+https://github.com/Daldek/Szkarpawa@v0.4.0`,
Nogat REL-5.1).

```sh
uv tool install "koga[all] @ git+https://github.com/Daldek/Koga.git@develop"   # CLI with every extra
uv add "koga @ git+https://github.com/Daldek/Koga.git@develop"                 # Python library
```

| Extra | Brings | Needed for |
|---|---|---|
| `cds` | cdsapi (Apache-2.0) | ERA5, CERRA, GTSM-ERA5 |
| `mcp` | `szkarpawa[mcp]` | `koga mcp` |
| `server` | `szkarpawa[server]` | `koga server` |
| `all` | all of them | everything |

## Quick start

```bash
koga domain validate --config-file configs/baltic.yaml --json
koga fields download --source era5 --domain-file configs/baltic.yaml \
  --start 2023-10-01 --end 2023-10-31 --check        # offline plan: about 45.9 MB
koga fields download --source era5 --domain-file configs/baltic.yaml \
  --start 2023-10-01 --end 2023-10-31                # needs CDSAPI_URL, CDSAPI_KEY
```

```python
import koga

plan = koga.check_command("fields download", source="gtsm",
                          start="2017-01-01", end="2017-01-31")
print(plan.to_dict()["result"]["estimated_size_bytes"])   # 1597540608
```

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
(`[koga]`, `[nogat]`), the default ([.env.example](.env.example)). The store root is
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
([.env.example](.env.example)). Copernicus Marine's native files are read from its
public bucket and E-HYPE from Zenodo, both without an account. C3S data are CC BY
4.0; Copernicus Marine data are under the Copernicus Marine Service licence; E-HYPE
(SMHI) is CC BY 4.0, each record cited in its sidecar.

## Documentation

- [Usage](https://github.com/Daldek/Koga/blob/main/docs/USAGE.md),
  [Specification](https://github.com/Daldek/Koga/blob/main/docs/SPEC.md),
  [Decisions](https://github.com/Daldek/Koga/blob/main/docs/DECISIONS.md),
  [Changelog](https://github.com/Daldek/Koga/blob/main/CHANGELOG.md),
  [Progress](https://github.com/Daldek/Koga/blob/main/docs/PROGRESS.md)

## Development

[CLAUDE.md](CLAUDE.md) holds the instructions; set up with `uv sync --locked
--all-extras` and run `scripts/gate.sh` before every commit. See also
[CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md).

## Status, licence, author

Pre-alpha, phase 0, nothing released (`0.1.0.dev0`). Licence: MIT. Author: Piotr de
Bever ([Daldek](https://github.com/Daldek)). Koga is part of the Nogat ecosystem and
follows its standard 1.8.
