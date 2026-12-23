# Koga: instructions for agents developing the project

Koga is the model of a sea on Hydraulik's engines, the Baltic first: the configuration
of a domain, the model fields it fetches into its own store and, later, its models,
runs, reports and boundary exports. Profile `tool` (DEV-1.1), on the framework
Szkarpawa (pinned by its tag `v0.4.0`): Koga declares `koga.tool.TOOL` and Szkarpawa
makes its Python API, CLI (`koga`), MCP server and REST server and the agent guides.
Phase F0 (ADR-001). User documentation:
[README.md](README.md). Nogat standard 1.8:
[DEVELOPMENT_STANDARDS](https://github.com/Daldek/Nogat/blob/main/standards/DEVELOPMENT_STANDARDS.md),
[AGENT_INTERFACE](https://github.com/Daldek/Nogat/blob/main/standards/AGENT_INTERFACE.md),
[COMPUTATIONS](https://github.com/Daldek/Nogat/blob/main/standards/COMPUTATIONS.md).

## Critical rules

- Work on a topic branch `<type>/<topic>` from `develop`; Conventional Commits in English
  (DEV-4.1); no AI attribution (DEV-4.3); git identity set per repository (DEV-4.2).
- Without the author's approval in the session never merge into `main`, tag, publish
  or rewrite shared history (DEV-3.3).
- Run `scripts/gate.sh` before every commit and do not commit while it fails (DEV-7.6).
  On the shared machine run it as `systemd-run --user --scope -p MemoryMax=3G
  -p MemorySwapMax=0 -- scripts/gate.sh`; long downloads and runs are user units
  (DEV-17.6).
- The catalog (`src/koga/catalog/<group>.py`) is the single source of every interface
  (AGI-1.1). A change of a command, option, result schema or error code is a
  public-interface change: plan it (DEV-17.4) and record it as an ADR.
- Generated files are never edited by hand (DEV-10.4): `AGENTS.md`, `llms.txt`,
  `interface/` (the snapshot, Nogat AGI-4.5; `tests/contract/test_interface_snapshot.py`
  fails while it is stale).
- Engines are Hydraulik's: never bundle, install or pull one (Hydraulik ADR-0003).
  No copyleft library in the code (decided 2026-12-10): no `dfm_tools`, no
  `hydromt_sfincs`, no `copernicusmarine` (EUPL-1.2); Copernicus Marine's native
  files and Zenodo are read over HTTPS with the standard library (ADR-001, erratum 1).
- The CDS credentials come from key files only (`src/koga/_keys.py`, DEV-13.1,
  DEV-18.4): `<config>/nogat/keys/koga-cdsapi-url.key` and `koga-cdsapi-key.key`, then
  the files `CDSAPI_URL_FILE` and `CDSAPI_KEY_FILE` name; `CDSAPI_URL` or `CDSAPI_KEY`
  set in the environment stops the command. Never log or echo a value; never open or
  create the user's key files (tests write their own under `tmp_path`).
- No real download in tests (DEV-10.2): the clients are the fakes of `tests/conftest.py`.
- Documentation is English; Polish only in user output.

## Environment and commands

```bash
uv venv --python 3.12 && uv sync --locked --all-extras   # .venv (DEV-6.2, DEV-6.3)
scripts/gate.sh                      # ruff format, ruff check, mypy, pytest + coverage, commits
uv run pytest tests/unit -q          # a part of the tests
uv run koga --help                   # the CLI
uv run koga fields download --source era5 --domain-file configs/baltic.yaml \
  --start 2023-10-01 --end 2023-10-31 --check     # a plan, offline
# regenerate the guides after changing the catalog, src/koga/guide.py or the templates:
uv run koga commands guide --format agents --output AGENTS.md --force
uv run koga commands guide --format llms --output llms.txt --force
# the interface snapshot after changing the catalog, the CLI, the server or __all__:
uv run python -m szkarpawa.testing.interface write --tool koga.tool:TOOL --directory interface
```

Python 3.12 or newer. Tests never read the developer's settings or `nogat.toml`
(`tests/conftest.py`). Coverage floor 80 %.

## Code map

```
src/koga/
├── tool.py, cli.py, __init__.py   # TOOL, the console script, the public API (AGI-2.1)
├── catalog/        # domain.py, fields.py, store.py (Command, Option); notices.py
├── operations/     # one function per command; _common.py
├── domain.py       # koga-domain/1: YAML, JSON Schema, rules beyond it
├── store.py        # root (DEV-19.2), marker, inspection, staging, versions, sidecars
├── _install.py     # the exact install command of an extra (hints)
├── _keys.py        # credentials from key files (DEV-13.1)
├── fields/         # sources.py (seven sources), planning.py (units, sizes), fetchers.py
├── _render.py      # human output of Koga's documents (pl, en)
├── guide.py, _data/agents/        # the guide's texts and templates
└── schemas/        # JSON Schemas of the documents
configs/baltic.yaml  tests/{unit,contract}  scripts/  docs/intake/
```

## Documentation map

| For | Read |
|---|---|
| What each command does | [docs/SPEC.md](docs/SPEC.md) |
| Using it | [docs/USAGE.md](docs/USAGE.md), [README.md](README.md) |
| Why it is the way it is | [docs/DECISIONS.md](docs/DECISIONS.md) |
| E-HYPE | [docs/intake/ehype.md](docs/intake/ehype.md) |
| Changes for users | [CHANGELOG.md](CHANGELOG.md) |

## Session workflow

Start (DEV-17.1): read this file and the progress note, run `git status` and
`git log --oneline -10`, confirm the branch, list the open GitHub issues labelled
`request`. The progress note and the plans are kept outside the repository (ECO-116);
the host's local agent configuration says where. Work on a topic branch from `develop`
(DEV-3.1). End: update the progress note (DEV-17.3) and the CHANGELOG (DOC-7.2) before
the last commit. Change only this repository (DEV-17.5); a need in another project is a
`request` issue there.

## Cross-project context

Registry entry: [ecosystem.yaml](https://github.com/Daldek/Nogat/blob/main/ecosystem.yaml)
(Koga). Producers: Szkarpawa (framework), Hydraulik (engines, `hydraulik-boundary/1`;
its step H0 released in `v0.1.0`), Kartograf (EMODnet, its group `sea` of step K1
released in `v0.12.0`), Obserwator (tide gauges, rivers), Oceanolog (validation).
Neither Hydraulik nor Kartograf is a dependency of Koga yet.

## Deviations

- DEV-18.6 (temporary): `koga config show` reports `store: null`, because Szkarpawa
  `v0.4.0` has no store hook; removed when Koga pins the Szkarpawa release that closes
  [Szkarpawa#4](https://github.com/Daldek/Szkarpawa/issues/4) (ADR-001, decision 8).
  Until then every `fields download` reports its root and the root's source.
- DEV-18.6 (temporary): `koga config show` lists `CDSAPI_URL_FILE` and
  `CDSAPI_KEY_FILE` with `present` (the variable is set), not each credential with
  `state`, `files`, `source` and `hidden`, because the command and its form are
  Szkarpawa's; removed when Koga pins the Szkarpawa release that lists a credential's
  files (then `Tool.credentials` names `CDSAPI_URL` and `CDSAPI_KEY`; ADR-001,
  erratum 2). Until then the plan of `fields download` gives `present` and `files`.
- DEV-7.3: the tests have one relaxed mypy override (untyped test functions); `src/` is
  `strict`.
