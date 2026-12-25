# Decisions

Architecture decision records (DOC-8.1). One file per decision in
[decisions/](decisions/), numbered with three digits (`ADR-001`); new records get the
next number. Hydraulik's records (its ADR-0003: engines are never bundled) are read in
its repository.

| ID | Title | Status | Date |
|---|---|---|---|
| [001](decisions/001-koga.md) | Koga 0.1.0 (phase 0): names of the commands, the store `[koga] root` with `koga-meta/1`, the domain configuration `koga-domain/1`, credentials from the environment, the six field sources, engines through Hydraulik, `config show` until Szkarpawa's store hook; erratum 1: no copyleft library, Copernicus Marine's public bucket over HTTPS, E-HYPE from Zenodo (the seventh source), the CDS credentials from a user unit's `EnvironmentFile`, no key file read; erratum 2: the CDS credentials from key files, never from an environment value; erratum 3: Szkarpawa reads and reports them | accepted, amended by errata 1 to 3 | 2026-12-10 |
