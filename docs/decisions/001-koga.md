# 001. Koga 0.1.0 (phase 0): names, store, domain configuration, credentials, engines

- Status: accepted; amended by its errata of 2026-12-10, 2026-12-23 and
  2026-12-24
- Date: 2026-12-10
- Deciders: the maintainer

## Context

Koga is the model of a sea built on Hydraulik's engines, the Baltic first. Phase 0
starts the repository on Szkarpawa before Kartograf's EMODnet (K1) and Hydraulik's
engines (H0) exist, so the trial model waits for them. The skeleton fixes the names,
the store, the configuration of a domain, the credentials and the line to Hydraulik,
and it fetches the model fields that Koga owns.

## Options considered

- Commands: the card's flat verbs (`fetch`, `build`, `run`, `validate`, `export`)
  against AGI-3.1's `<group> <verb>`; the standard wins.
- Data location: a directory in the YAML (the card) or DVC, against Koga's own store
  (DEV §19); Koga's own store is chosen.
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
   `nogat.toml` and `<data_dir>/koga` (DEV-19.2). Marker `koga-store.json`
   (`koga-store/1`); layout `fields/<source>/<area>/`, `domains/<id>/`,
   `models/<config>/`, `runs/<run-id>/`,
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
  month of GTSM-ERA5 or CERRA. Real downloads need the user's accounts; none ran
  while 0.1.0 was built (no credentials in its environment).
- DEV §20 has no line for C3S, Copernicus Marine's models or E-HYPE yet:
  sidecars carry the providers' own credit and the envelope carries no
  `attribution` until those lines exist.
- E-HYPE is not implemented: [docs/intake/ehype.md](../intake/ehype.md).
- Other tools recognise Koga's store only when they know `koga-store.json` (Nogat
  DEV-19.12, Szkarpawa's `STORE_MARKERS`).

## Errata

1. **2026-12-10, decisions on the fields and the credentials** (after the review of
   the skeleton). They replace decision 5's Copernicus Marine credentials,
   decision 6's Copernicus Marine sources and extra `cmems`, and the Consequences'
   E-HYPE line.
   - **No copyleft library in the code:** the toolbox `copernicusmarine` (EUPL-1.2)
     and the extra `cmems` are removed. Koga reads Copernicus Marine's public bucket
     anonymously over HTTPS with the standard library, as Obserwator reads its in situ
     files. Checked live on 2026-12-10 with small anonymous requests:
     `BALTICSEA_MULTIYEAR_PHY_003_011` (native listing HTTP 200, daily files
     `2017/01/BAL-MYP-NEMO_PHY-DailyMeans-20170101.nc` of about 46 MB),
     `BALTICSEA_MULTIYEAR_WAV_003_015` (listing HTTP 200, daily files
     `CMEMS_BAL_WAV_MY_2017010101.nc` of about 210 MB) and the MDT
     (`cmems_mod_bal_phy_my_static_202303/BAL-MFC_003_011_mdt.nc`, 2,390,163 B, a
     ranged GET answered 206 with the HDF5 signature) are all open without a login;
     their ARCO Zarr stores answer too (`.zmetadata` HTTP 200; `sla` and `VHM0` in
     chunks of 2 steps of the whole grid, Blosc LZ4). `cmems-phy` and `cmems-wav` are
     a native file per day of the whole Baltic, `cmems-mdt` the one static file; the
     area is not cut, and the sizes in a plan are a native file's typical size.
   - **E-HYPE** (`ehype`): only CC BY 4.0 records on Zenodo, never HypeWeb (CC
     BY-SA 4.0). SMHI's v3.1.8 set
     ([10.5281/zenodo.10185658](https://doi.org/10.5281/zenodo.10185658), 1961–2019,
     `zip_eypeDecVar.zip` of 902,198,171 B and the grid `area_NEMO-Nordic.nc`) for
     the days before 2000, FLOWS2C-EH
     ([10.5281/zenodo.21874531](https://doi.org/10.5281/zenodo.21874531), v4.3.2,
     2000–2024, its files open on 2027-01-01, fetched as the record's archive) from
     2000. Under the embargo the days to 2019 come from v3.1.8 (notice
     `record_embargoed`) and a period reaching 2020–2024 is `no_data` (reason
     `embargoed`, `available_from` 2027-01-01). A record is fetched whole (notice
     `record_whole`); its sidecar carries its own dataset key and citation.
   - **Credentials:** `CDSAPI_URL` and `CDSAPI_KEY` come from the environment, such
     as a file of mode 600 loaded by a user unit
     (`systemd-run --user -p EnvironmentFile=...`). Koga reads no file with keys:
     it passes both values to `cdsapi`, which then reads no `~/.cdsapirc` (nor the
     datastores client's `~/.ecmwfdatastoresrc`) and writes none; a test makes both
     files unreadable and builds the real client.
2. **2026-12-23, the CDS credentials from key files** (Nogat DEV-13.1, DEV-18.4,
   ECO-121, ECO-125). It replaces the Credentials of decision 5 and of erratum 1.
   - `CDSAPI_URL` and `CDSAPI_KEY` are read from
     `<config>/nogat/keys/koga-cdsapi-url.key` and `koga-cdsapi-key.key`, each without
     its file from the one `CDSAPI_URL_FILE` or `CDSAPI_KEY_FILE` names. The names stay
     those of `cdsapi`; Koga still passes both values to it, so it reads neither its
     own variables nor `~/.cdsapirc`.
   - A value in the environment stops the run and the plan (`validation_error`, reason
     `credential_in_environment`): an ignored variable would hide which account is
     used. A key file that is unreadable, open to every account, empty or of several
     values is `io_error` or `data_error`, never a missing credential.
   - The plan's `credentials` gain `files`, the two places in order. `config show`
     (decision 8) is Szkarpawa's and reports only whether a variable is set, so it
     lists `CDSAPI_URL_FILE` and `CDSAPI_KEY_FILE`; the state, files and source of each
     credential (DEV-18.6) wait for Szkarpawa's form, a temporary deviation in
     CLAUDE.md.
3. **2026-12-24, Szkarpawa reads and reports the CDS credentials** (Nogat DEV-18.6). It
   ends the deviation of erratum 2. Koga has no reader of its own any more: the files,
   their order and the errors of `szkarpawa.credential` are those of erratum 2.
   `config show` lists `CDSAPI_URL` and `CDSAPI_KEY`, each with `state`, `files`,
   `source` and `hidden`. New: a `*_FILE` variable that is set and blank is an error
   (`key_file_unnamed`), and so is a key file its group can write.
4. **2026-12-24, `config show` reports the store** (Nogat DEV-18.6). It ends the
   deviation of decision 8: Koga declares its store to Szkarpawa (`Tool.store`), which
   resolves the root and reports it; `root_source` is `env` where it was
   `environment`. The option `source` of `fields download` is `product` (Nogat AGI-3.15); a
   result keeps the field `source`. No release carried the old names.
5. **2026-12-24, the names of Nogat's data model** (DAT-5.2).
   In decision 4 `datum` (`name`, `epoch`) is now `vertical_crs`, a key such as
   `BSCD2000` or `EPSG:9651`, and `vertical_epoch`, which `MSL` needs. A file with
   `datum` is read as before, and `domain validate` returns it in the new names; one that
   has both and says two things is refused. An
   unknown key is refused, as decided.
6. **2026-12-24, the years of E-HYPE v3.1.8 are 1960 to 2018.** Its archive on Zenodo has a file
   for each of these years and none for 2019, though the title and the description say
   1961 to 2019. Erratum 1 took the description. Under the embargo of FLOWS2C-EH the days
   to 2018 come from v3.1.8, and a period reaching 2019–2024 is `no_data` (reason
   `embargoed`, `available_from` 2027-01-01).
7. **2026-12-24, the store and the requests by Nogat's data model** (DAT-8.1, DAT-8.2,
   DAT-9.3). It refines decision 3.
   - The current version of a file is the one downloaded last, by its sidecar, and `store
     versions` names it. The path `fields/<source>/<area>/<file>` is a link that Koga
     checks and mends. When older bytes are fetched again, their version takes the new
     sidecar and is the current one again.
   - A broken current version is `data_error`; `--force` mends it.
   - `koga-replica.json` marks a copy of a store, which no command writes.
   - A sidecar has the provider's lines in `attribution` and the label in
     `extra.version`; `downloaded_at` ends in `Z`. A result has the lines in its envelope.
   - `nogat_http.py`, copied from Nogat, decides which request is sent again, so a 429
     is.
