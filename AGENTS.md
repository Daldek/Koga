# Koga - guide for agents

> Generated from the command catalog: `koga commands guide --format agents`. Do not edit it by hand.

## Purpose and scope

Koga is a Python library, the `koga` CLI, an MCP server and a REST server for a model of a sea on Hydraulik's engines, the Baltic Sea first (with the Kattegat and the Skagerrak). Phase 0 holds the configuration of a domain (`koga-domain/1`: extent, open boundaries, meshes, vertical datum, output points) and the model fields Koga fetches itself into its store: ERA5 and CERRA wind and pressure, GTSM-ERA5 water levels from the Copernicus Climate Data Store, and the Baltic physics and wave reanalyses of Copernicus Marine. All interfaces come from one command catalog, on the framework Szkarpawa.

Use it to check a domain and to plan and fetch the fields of a period. Times are UTC; positions are longitude and latitude in degrees (EPSG:4326). The engines (D-Flow FM, SFINCS) are Hydraulik's; until Hydraulik provides them, Koga builds and runs no model. Not for:

- observations (tide gauges, rivers, wind at stations): use Obserwator;
- bathymetry, coastline and catchments: use Kartograf (EMODnet);
- tides, surges and mean sea levels of a gauge's record: use Oceanolog.

## Install

Python >= 3.12: `pip install "koga @ git+https://github.com/Daldek/Koga.git@d34da08cfc5b102cd033558175054d8c9c981707"`. Extras: `cds` (cdsapi, the Climate Data Store), `mcp` (the MCP server), `server` (the REST server), `all`. Copernicus Marine's native files and E-HYPE on Zenodo need no extra and no account.

## Interfaces

- Python: `koga.run_command("fields download", product="era5", domain_file="/srv/data/koga/baltic.yaml", start="2023-10-01", end="2023-10-31", check=true)` (keyword arguments are the options). Also `check_command`, `validate_command`, `list_commands`, `command_schema`, `format_command` and `parse_command` of `koga`. `run_command` returns the envelope (`to_dict()`, `to_json()`); errors raise `koga.SzkarpawaError` subclasses (`code`, `hint`, `details`).
- CLI: `koga <group> <verb> --option value --json`, e.g. `koga fields download --product era5 --start 2023-10-01 --end 2023-10-31 --domain-file /srv/data/koga/baltic.yaml --check --json`. A flag is `--` and the option name with `-` for `_`; lists are comma-separated (`--bbox 14,53.9,15,54.5`), objects JSON text. `--json` prints the envelope on one line of stdout; `--lang pl|en` only changes human output.
- MCP: `koga mcp --allow-dir DIR [--allow-writes] [--tools FAMILIES]`. `--allow-dir` can be repeated; without `--allow-writes` every download is a plan. A tool is named like the `operation_id`, its arguments are the options.
- REST: `koga server [--host HOST] [--port PORT]` (127.0.0.1:8074): `GET|POST /api/v1/<group>/<verb>`, `GET /api/v1/server` (`nogat-server/1`) and `GET /api/v1/openapi.json`. The server takes no file path and does not serve `fields download` or `store init`; give `domain validate` its `config` inline.
- Settings: `koga config show` prints each setting with its source and which file each credential comes from, never its value; a plan of `fields download` says whether the credentials of its source are there and which files they are read from.

## Workflow rules

Discover (`koga commands list`, then `koga commands schema --command "<name>"`), check (`--check` first for a call that writes: `fields download`, `store init`), run, read `result` and `notices`.

Rules:

1. **Discover, do not guess:** `commands list` lists the commands, `commands schema` (option `command`) gives options, units, bounds and examples; in MCP use `tools/list`.
2. **Plan before you fetch:** `fields download` with `check` is offline and lists each file, its request and estimated size, and the credentials and extra the run still needs; a month of GTSM-ERA5 is over a gigabyte, a day of the wave hindcast's native files about 210 MB.
3. **Credentials from key files only:** the Climate Data Store needs the user's koga-cdsapi-url.key and koga-cdsapi-key.key (`credentials[].files` of a plan); Copernicus Marine's public files and E-HYPE on Zenodo need none. Never put a key in options, files of a call or the environment, and never open a key file.
4. **Conventions:** times are UTC; positions are longitude and latitude in degrees (EPSG:4326); a level names its system (`vertical_crs`) and epoch.
5. **Errors by code:** decide by `code`, `details.option` and `details.reason` (or the exit code), fix the call as `hint` says and call again; never present an error as a result.
6. **Absolute paths in allowed directories:** MCP refuses (`forbidden`) files outside `--allow-dir`, and a default store root outside them.
7. **Read `notices`:** a period widened to whole months, an area not applied, a record served whole or under embargo, files already stored; pass them on.

## Result envelope

A command returns `koga-result/1`: `schema`, `tool` (`koga`), `version`, `command`, `check` (true for a `--check` plan), `status` (`ok`; `partial` or `failed`, with `items`, for a batch with failed calls; a failing command raises an error), `result`, `computation_version`, `notices` and `inputs`.

- `result`: the values of the command with its own `schema` (`koga-<group>-<verb>/1`, a plan `koga-plan/1`); sizes are bytes (`estimated_size_bytes`), positions degrees.
- `notices`: non-fatal `{level, code, message}` entries, values in `details`.
- `inputs`: the options after normalization (defaults filled in, paths absolute).
- A file in the store has a sidecar `<file>.meta.json` (`koga-meta/1`): the request, the licence with its credit, the SHA-256 and the download's time.

## Error codes

Errors are `koga-error/1` documents (`schema`, `code`, `title`, `message`, `hint`, `details`, `exit_code`, `command`; with `--json` the last line of stderr). The code is the same in Python, the CLI exit code, MCP and REST. Registry: https://github.com/Daldek/Nogat/blob/main/standards/ERROR_REGISTRY.md

| Code | Exit | What to do |
|---|---|---|
| `internal_error` | 1 | bug in Koga: report command, options, version |
| `validation_error` | 2 | wrong or missing option: fix `details.option` (`hint`) |
| `not_found` | 3 | a missing input file (`path_missing`) |
| `conflict` | 4 | a file or the store root is taken: see `details.reason` |
| `source_unavailable` | 5 | the provider failed: try again later (`details.error`) |
| `missing_dependency` | 6 | extra cds missing: install it (`hint`) |
| `data_error` | 7 | malformed file: see `details.path`, `details.errors` |
| `store_unavailable` | 8 | a root without its marker: `koga store init` (`hint`) |
| `io_error` | 9 | output not written or key file unusable: check `details.path` |
| `forbidden` | 12 | credentials missing or refused, or a path outside allowed dirs |
| `calculation_error` | 13 | valid input, no result: change the data |
| `no_data` | 14 | period or area outside the source: see `details.reason` |
| `unsupported` | 15 | the combination is not supported: change it |
| `cancelled` | 130 | interrupted (Ctrl+C): nothing half written; run again |
| `terminated` | 143 | ended by SIGTERM: nothing half written; run again |

## Command index

One line per command: name, `operation_id`, summary.

### domain: The configuration of a domain
- `domain validate` (`koga_domain_validate`): Check a domain configuration (koga-domain/1) and return it
### fields: The model fields Koga fetches
- `fields download` (`koga_fields_download`): Fetch a model field (ERA5, CERRA, GTSM, Copernicus Marine, E-HYPE)
### store: Koga's store
- `store init` (`koga_store_init`): Make a directory Koga's store: check it and write koga-store.json
- `store versions` (`koga_store_versions`): Name the current version of every file in Koga's store
### config: Effective settings
- `config show` (`koga_config_show`): Show the effective settings of the tool and the source of each.
### commands: The command catalog and this guide
- `commands batch` (`koga_commands_batch`): Run catalog calls (a JSON Lines file or inline) in one process.
- `commands guide` (`koga_commands_guide`): Render the agent guide (AGENTS.md, llms.txt, block) from the catalog.
- `commands list` (`koga_commands_list`): List the catalog commands: name, operation id and summary.
- `commands schema` (`koga_commands_schema`): Return options, result and rules of one command or a catalog page.

## Typical flows

CLI lines; in MCP call the tool `operation_id` with the same options as arguments. Paths under `/srv/data/` are examples: give your own (absolute, inside an allowed directory).

### 1. Check the configuration of a domain
A domain is a koga-domain/1 YAML file (`configs/baltic.yaml` in Koga's repository): its extent, open boundaries, meshes, system of heights and output points.
1. `koga domain validate --config-file /srv/data/koga/baltic.yaml` - the configuration as read with its `sha256`, or every problem in `details.errors`.
### 2. Plan the forcing of a month, then fetch it
ERA5's wind and pressure over the domain's extent, a file per month; the run, without check, needs the key files of CDSAPI_URL and CDSAPI_KEY and the extra cds.
1. `koga fields download --product era5 --start 2023-10-01 --end 2023-10-31 --domain-file /srv/data/koga/baltic.yaml --check` - each file with its request and estimated size (`units`, `estimated_size_bytes`) and what the run needs (`credentials`, `dependency`).
### 3. Plan the boundary levels of GTSM-ERA5
GTSM-ERA5 is served by whole months at every output location (about 44,734 points worldwide), so a month is large; the baseline and the Skagerrak boundary read it.
1. `koga fields download --product gtsm --start 2017-01-01 --end 2017-01-31 --check` - the months fetched (`units`) and their size (`estimated_size_bytes`).
### 4. Prepare the store
The store root comes from KOGA_ROOT, `[koga] root` of nogat.toml or `<data_dir>/koga`; a first download creates it, `store init` prepares it ahead.
1. `koga store init --root /srv/data/koga --check` - the marker to write (`targets`).

## Things not to do

- Do not fetch without planning: a month of GTSM-ERA5 at 10 minutes is over a gigabyte, a CERRA month about 10 GB and a day of the wave hindcast's native files about 210 MB; read `estimated_size_bytes` first.
- Do not put credentials in options, files of a call, logs or the environment (`CDSAPI_URL` or `CDSAPI_KEY` set there stops the command), and do not open the user's key files or `~/.cdsapirc`: Koga reads `~/.config/nogat/keys/koga-cdsapi-url.key` and `koga-cdsapi-key.key` itself.
- Do not mix water levels on different datums: GTSM-ERA5 refers to the mean sea level of 1986-2005, a tide gauge to its national datum.
- Do not repeat a call unchanged after `validation_error`, `data_error` or `no_data`, and do not parse `message` or `hint`: decide by `code`, `details.option`, `details.reason` or the exit code.

## Working on this repository

Gate: `scripts/gate.sh`. To add a command:

1. Write the operation in `src/koga/operations/<group>.py` as `<group>_<verb>`.
2. Declare `Command` and `Option` in `src/koga/catalog/<group>.py` (`function="koga.operations.<group>.<group>_<verb>"`); a new group goes into `groups` in `src/koga/tool.py` and its title into `group_titles` in `src/koga/guide.py`.
3. Regenerate the guides: `koga commands guide --format agents --output AGENTS.md --force` and `koga commands guide --format llms --output llms.txt --force`.

Developing this repository? Read CLAUDE.md.
