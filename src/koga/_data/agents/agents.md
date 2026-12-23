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

- Python: <!-- koga:python_example --> (keyword arguments are the options). Also `check_command`, `validate_command`, `list_commands`, `command_schema`, `format_command` and `parse_command` of `koga`. `run_command` returns the envelope (`to_dict()`, `to_json()`); errors raise `koga.SzkarpawaError` subclasses (`code`, `hint`, `details`).
- CLI: `koga <group> <verb> --option value --json`, e.g. <!-- koga:cli_example -->. A flag is `--` and the option name with `-` for `_`; lists are comma-separated (`--bbox 14,53.9,15,54.5`), objects JSON text. `--json` prints the envelope on one line of stdout; `--lang pl|en` only changes human output.
- MCP: `koga mcp --allow-dir DIR [--allow-writes] [--tools FAMILIES]`. `--allow-dir` can be repeated; without `--allow-writes` every download is a plan. A tool is named like the `operation_id`, its arguments are the options.
- REST: `koga server [--host HOST] [--port PORT]` (127.0.0.1:8074): `GET|POST /api/v1/<group>/<verb>`, `GET /api/v1/server` (`nogat-server/1`) and `GET /api/v1/openapi.json`. The server takes no file path and does not serve `fields download` or `store init`; give `domain validate` its `config` inline.
- Settings: `koga config show` prints each setting with its source and which file each credential comes from, never its value; a plan of `fields download` says whether the credentials of its source are there and which files they are read from.

## Workflow rules

Discover (`koga commands list`, then `koga commands schema --command "<name>"`), check (`--check` first for a call that writes: `fields download`, `store init`), run, read `result` and `notices`.

Rules:

<!-- koga:rules -->

## Result envelope

A command returns `koga-result/1`: `schema`, `tool` (`koga`), `version`, `command`, `check` (true for a `--check` plan), `status` (`ok`; `partial` or `failed`, with `items`, for a batch with failed calls; a failing command raises an error), `result`, `computation_version`, `notices` and `inputs`.

- `result`: the values of the command with its own `schema` (`koga-<group>-<verb>/1`, a plan `koga-plan/1`); sizes are bytes (`estimated_size_bytes`), positions degrees.
- `notices`: non-fatal `{level, code, message}` entries, values in `details`.
- `inputs`: the options after normalization (defaults filled in, paths absolute).
- A file in the store has a sidecar `<file>.meta.json` (`koga-meta/1`): the request, the licence with its credit, the SHA-256 and the download's time.

## Error codes

Errors are `koga-error/1` documents (`schema`, `code`, `title`, `message`, `hint`, `details`, `exit_code`, `command`; with `--json` the last line of stderr). The code is the same in Python, the CLI exit code, MCP and REST. Registry: https://github.com/Daldek/Nogat/blob/main/standards/ERROR_REGISTRY.md

<!-- koga:errors -->

## Command index

One line per command: name, `operation_id`, summary.

<!-- koga:index -->

## Typical flows

CLI lines; in MCP call the tool `operation_id` with the same options as arguments. Paths under `/srv/data/` are examples: give your own (absolute, inside an allowed directory).

<!-- koga:flows -->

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
