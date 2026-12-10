# 001. Koga 0.1.0 (phase 0): names, store, domain configuration, credentials, engines

- Status: accepted
- Date: 2026-12-10
- Deciders: the author, through Nogat's plan approved on 2026-12-10
- Builds on: Nogat's plan
  [`2026-12-09-koga`](https://github.com/Daldek/Nogat/blob/main/docs/plans/2026-12-09-koga.md)
  (approved 2026-12-10, revision „Koga's place”), step F0, skeleton part; its
  Decisions 1 to 14

## Context

Koga is the model of a sea built on Hydraulik's engines, the Baltic first. Phase 0
starts the repository on Szkarpawa before Kartograf's EMODnet (K1) and Hydraulik's
engines (H0) exist, so the trial model waits for them. The skeleton fixes the names,
the store, the configuration of a domain, the credentials and the line to Hydraulik,
and it fetches the model fields that Koga owns (the plan's decision 12).

## Options considered

- Commands: the card's flat verbs (`fetch`, `build`, `run`, `validate`, `export`)
  against AGI-3.1's `<group> <verb>`; the standard wins.
- Data location: a directory in the YAML (the card) or DVC, against Koga's own store
  (DEV §19); the plan's decision 7 chose the store.
- Copernicus Marine access: its toolbox (EUPL-1.2) as an extra, the public S3 files
  without a login (as Obserwator reads in situ data), or no access; the toolbox keeps
  the account the licence asks for.
- `config show` with the store root: a subclass of Szkarpawa's `Tool` swapping in
  Koga's own command, or Szkarpawa's command with a temporary deviation until
  Szkarpawa has a hook; a subclass would be a second convention.

## Decision

1. **Names.** The program `koga`, profile `tool`, declared once in `koga.tool.TOOL` on
   Szkarpawa `v0.4.0` (REL-5.1). Commands by group:

   | Command | State | Notes |
   |---|---|---|
   | `domain validate` | 0.1.0 | checks a `koga-domain/1` file or inline document |
   | `fields download` | 0.1.0 | ERA5, CERRA, GTSM-ERA5, Copernicus Marine; `--check` |
   | `store init` | 0.1.0 | the marker of a root (DEV-19.13) |
   | `domain build` | with K1 and H0 | mesh and bathymetry of a domain (EMODnet through Kartograf, mesh through Hydraulik) |
   | `model build`, `model run` | with H0 | a model of a domain for an engine of Hydraulik; runs as `nogat-job/1` user units |
   | `baseline report` | F0, later | GTSM-ERA5 and the reanalysis against Obserwator's tide gauges, on anomalies until O2 |
   | `validation report` | F3 | Koga against the gauges |
   | `boundary export` | F2 | `hydraulik-boundary/1` from Koga's curtain |

   Operation ids `koga_<group>_<verb>`, result schemas `koga-<group>-<verb>/1`,
   `computation_version` 1. `config show` and `commands list|schema|guide|batch` are
   Szkarpawa's.
2. **Time and space.** Times are UTC; a position is `[longitude, latitude]` in
   degrees (EPSG:4326); sizes are bytes; a water level names its datum and epoch.
3. **Store.** The root is the first of `--root`, `KOGA_ROOT`, `[koga] root` of
   `nogat.toml` and `<data_dir>/koga` (DEV-19.2); on this machine a disk under
   `/data`, never the NAS. Marker `koga-store.json` (`koga-store/1`); layout
   `fields/<source>/<area>/`, `domains/<id>/`, `models/<config>/`, `runs/<run-id>/`,
   `exports/`, staging `.incoming/`. A file is a version in
   `versions/<label>_<sha8>/<file>` with `<file>.meta.json` (`koga-meta/1`, the fields
   of DEV-19.16), published by hard links, the sidecar last; the standard path
   `<area>/<file>` links the newest. A field's sidecar holds the request, the licence
   with its credit, the domain and the client in `extra`; a model's or export's will
   add the configuration, the code, Hydraulik's and the engine's versions, the forcing
   variant, the datum with its epoch, waves „with setup” or „without setup” and UTC.
   `--output-dir` writes plain files without sidecars. A store never nests in another.
4. **Domain configuration** `koga-domain/1` (YAML or JSON, its JSON Schema in the
   package): `schema`, `id`, `title`, `model_crs`, `extent`, `open_boundaries` (lines
   of positions, `quantity` `water_level`, `source` `gtsm`), `meshes` by name
   (`cell_size_m`, `target_cells`, `refinements` with polygons), `tide.potential`,
   `datum` (`name`, `epoch`), `output` (`interval_min`, `points`, `curtain` with
   `coast` and `isobath_m`). It names no path. Unknown keys are refused, a key given
   twice too; every problem is reported at once with its location.
5. **Credentials** from the environment only (DEV-18.4), passed to the clients so
   that no credentials file is read: `CDSAPI_URL` and `CDSAPI_KEY` (cdsapi 0.7.7 reads
   these names), `COPERNICUSMARINE_SERVICE_USERNAME` and
   `COPERNICUSMARINE_SERVICE_PASSWORD` (the toolbox's documented names, checked on
   2026-12-10). Missing ones are `forbidden` (`missing_credentials`) before any request.
6. **Fields.** Sources `era5` (hourly u10, v10, msl, 0.25°), `cerra` (10 m wind speed
   and direction and msl, the 3-hourly analyses and their 1 h and 2 h forecasts:
   hourly; the whole grid, CERRA has no area cutting), `gtsm` (reanalysis v3,
   `total_water_level` and `storm_surge_residual`, 10 minutes, whole months, every
   output location, a ZIP of NetCDF), `cmems-phy` (`cmems_mod_bal_phy_my_P1D-m`
   `202303`, daily `sla`), `cmems-wav` (`cmems_mod_bal_wav_my_PT1H-i` `202411`,
   VHM0, VTPK, VTM10, VMDR), `cmems-mdt` (static MDT). One file per month. A plan
   counts values (points x steps x variables) and estimates 4 B per value. The
   extras `cds` (cdsapi, Apache-2.0) and `cmems` (copernicusmarine, EUPL-1.2, a
   copyleft licence the user installs) are never base dependencies.
7. **Engines via Hydraulik.** Koga never finds, builds or runs an engine (Hydraulik
   ADR-0003); a Koga command that needs Hydraulik reports `missing_dependency` naming
   Hydraulik's install and `hydraulik engines check --require <command>`. No such
   command is declared before Hydraulik's API exists (H0).
8. **`config show`.** Szkarpawa's (settings and the four credentials); it reports
   `store: null` until Szkarpawa has a store hook
   ([Szkarpawa#4](https://github.com/Daldek/Szkarpawa/issues/4)), a temporary
   deviation of DEV-18.6 in CLAUDE.md; meanwhile every download reports its root and
   the root's source.

## Consequences

- `fields download --check` plans offline, so agents see sizes before a gigabyte
  month of GTSM-ERA5 or CERRA. Real downloads need the user's accounts; none ran in
  the skeleton's session (no credentials in its environment).
- DEV §20 has no line for C3S, Copernicus Marine's models or E-HYPE yet (Nogat step
  N): sidecars carry the providers' own credit and the envelope carries no
  `attribution` until those lines exist.
- E-HYPE is not implemented: [docs/intake/ehype.md](../intake/ehype.md).
- Other tools recognise Koga's store only when they know `koga-store.json` (Nogat
  DEV-19.12, Szkarpawa's `STORE_MARKERS`).
