# Koga: progress

Phase 0 (step F0 of Nogat's plan `2026-12-09-koga`, approved by the author on
2026-12-10), skeleton part, on `develop`; nothing released (`0.1.0.dev0`).
[ADR-001](decisions/001-koga.md) records the names, the store, the domain
configuration, the credentials and the line to Hydraulik.

## Status

| Component | State | Note |
|---|---|---|
| Repository, gate, CI, docs | done | from Oceanolog and Nogat's `standards/ci`; rulesets on GitHub not set yet |
| `domain validate`, `koga-domain/1` | done | `configs/baltic.yaml` |
| `fields download` | done | seven sources: the CDS (extra `cds`), Copernicus Marine's public bucket and Zenodo (no library, no account); offline `--check`; store and plain modes; no real download yet |
| `store init`, store | done | versions, sidecars, nested-store refusals |
| `config show` with the store root | blocked | Szkarpawa#4 (store hook); deviation DEV-18.6 |
| E-HYPE (`ehype`) | done | v3.1.8 (1961–2019) and FLOWS2C-EH (2000–2024, open from 2027-01-01) on Zenodo, CC BY 4.0; [intake](intake/ehype.md) |
| Trial model (`domain build`, `model build`, `model run`) | planned | its prerequisites are released: K1 (Kartograf `v0.12.0`, 2026-12-11, the group `sea` with EMODnet's bathymetry and coastline) and H0 (Hydraulik `v0.1.0`, 2026-12-12, `hydraulik-boundary/1` and `engines check`); not started |
| Baseline report | planned | GTSM-ERA5 and the reanalysis against Obserwator's gauges |

## Next

1. A first real download of each source, each under 200 MB: `era5` one month of the
   Baltic with the author's CDS credentials (`~/.config/nogat/secrets/koga.env`, a
   user unit with `EnvironmentFile`), `cmems-mdt` and a day of `cmems-phy` without an
   account; `gtsm` (1.6 GB a month), `cmems-wav` (210 MB a day) and `ehype` v3.1.8
   (905 MB) only as user units with the author's approval.
2. The adapters of Obserwator (library), Kartograf (program) and Hydraulik (library)
   and the baseline report.
3. The trial model on Kartograf `v0.12.0` (K1) and Hydraulik `v0.1.0` (H0), both
   released.
4. Pin Szkarpawa's release with the store hook, drop the DEV-18.6 deviation.

## Open questions

- Copernicus Marine through its native files costs bandwidth: a day of `sla` comes in
  a 46 MB file of every variable, a day of waves in 210 MB. Its ARCO Zarr stores are
  open too (`sla` in chunks of 2 days of the grid, Blosc LZ4): reading them would need
  a Zarr/Blosc reader (zarr, numcodecs: MIT), about thirty times less data. The
  author's choice when the hindcast's volumes come.
- Nogat step N, done in standard 1.8 (2026-12-12): the lines OM, CS, CD, EH and EP
  for Copernicus Marine's models, the Climate Data Store and E-HYPE (DEV-20.15,
  DEV-20.16, ECO-112) and the registry's sources `c3s`, `cmems-models`, `ehype` and
  `emodnet` (ECO-111). Koga does not use the lines yet: a sidecar carries its
  provider's own credit and the envelope no `attribution` ([ADR-001](decisions/001-koga.md#consequences), Consequences).
  Still open: `koga-store.json` in DEV-19.12's list of markers (and in Szkarpawa's
  `STORE_MARKERS`).
- Standard 1.9 (2026-12-13) names Koga's store `koga` under `[nogat] data_dir`
  (DEV-18.2, DEV-18.7); the default root `<data_dir>/koga` already follows it.
