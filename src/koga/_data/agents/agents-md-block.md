<!-- BEGIN koga -->
## Koga

Koga is the model of a sea on Hydraulik's engines, the Baltic first: it checks a domain's configuration (koga-domain/1) and fetches the model fields into its store (ERA5, CERRA, GTSM-ERA5 from the Climate Data Store; the Baltic reanalyses of Copernicus Marine). Times are UTC, positions longitude and latitude in degrees. Not for observations (use Obserwator) or bathymetry (use Kartograf).

Rule: discover, check, run, read.

1. Discover: `koga commands list`, then `koga commands schema --command NAME`; do not guess options.
2. Check: add `--check` to `fields download` and `store init`; the plan is offline and gives each file's request and estimated size.
3. Run with `--json`: the result is a `koga-result/1` envelope, an error a `koga-error/1` document (decide by `code`). Credentials come from the user's key files only.
4. Read `result` and `notices`; pass the notices on.

<!-- koga:block_commands -->

Update this block: `koga commands guide --format agents-md-block --inject AGENTS.md`.
Full guide: https://raw.githubusercontent.com/Daldek/Koga/main/AGENTS.md
<!-- END koga -->
