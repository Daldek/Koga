# Koga

> A Python library, CLI, MCP server and REST server for a model of a sea on Hydraulik's engines, the Baltic Sea first: the configuration of its domain (koga-domain/1) and the model fields it fetches into its store, ERA5 and CERRA wind and pressure, GTSM-ERA5 water levels and the Baltic reanalyses of Copernicus Marine.

Koga does not serve observations, which Obserwator syncs, nor bathymetry, which Kartograf fetches from EMODnet; the engines (D-Flow FM, SFINCS) are Hydraulik's. Times are UTC, positions longitude and latitude in degrees (EPSG:4326); credentials come from the user's key files only.

Interfaces: Python (<!-- koga:python_example -->), the CLI (`koga <group> <verb> --option value --json`), the MCP server (`koga mcp --allow-dir DIR`; a tool is an `operation_id`) and the REST server (`koga server`, `/api/v1/<group>/<verb>`). Install with `pip install "koga @ git+https://github.com/Daldek/Koga.git@d34da08cfc5b102cd033558175054d8c9c981707"`; the extras are `cds`, `mcp`, `server` and `all`.

Work in four steps: discover (`koga commands list`, `koga commands schema --command NAME`), check (`--check` plans a download offline, with each file's request and estimated size), run, read (`result`, `notices`). A result is a `koga-result/1` envelope with the command's `computation_version`; an error is a `koga-error/1` document whose `code` is one of: <!-- koga:error_codes -->.

Command groups: <!-- koga:group_names -->.

## Documentation

- [AGENTS.md](https://raw.githubusercontent.com/Daldek/Koga/main/AGENTS.md): the full guide for agents: interfaces, envelope, error codes, command index, typical flows
- [README.md](https://raw.githubusercontent.com/Daldek/Koga/main/README.md): what Koga is for, installation and first use
- [Usage](https://raw.githubusercontent.com/Daldek/Koga/main/docs/USAGE.md): task-oriented guide to the domain configuration, the fields and the store
- [Specification](https://raw.githubusercontent.com/Daldek/Koga/main/docs/SPEC.md): what each command does, its inputs, results, notices and errors
- [Changelog](https://raw.githubusercontent.com/Daldek/Koga/main/CHANGELOG.md): changes per release

## Optional

- [Decisions](https://raw.githubusercontent.com/Daldek/Koga/main/docs/DECISIONS.md): architecture decision records
