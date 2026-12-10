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
| `fields download` | done | six sources; offline `--check`; store and plain modes; no real download yet (no credentials in the session) |
| `store init`, store | done | versions, sidecars, nested-store refusals |
| `config show` with the store root | blocked | Szkarpawa#4 (store hook); deviation DEV-18.6 |
| E-HYPE | blocked | [intake](intake/ehype.md): the author chooses the route |
| Trial model (`domain build`, `model build`, `model run`) | planned | waits for K1 (EMODnet) and H0 (Hydraulik's engines) |
| Baseline report | planned | GTSM-ERA5 and the reanalysis against Obserwator's gauges |

## Next

1. A first real download of each source with the author's accounts, each under
   200 MB (`era5` one month of the Baltic, `cmems-phy` one month, `gtsm` refused by
   size: one month is 1.6 GB, so a user unit).
2. The adapters of Obserwator (library), Kartograf (program) and Hydraulik (library)
   and the baseline report.
3. The trial model once K1 and H0 are released.
4. Pin Szkarpawa's release with the store hook, drop the DEV-18.6 deviation.

## Open questions

- The copyleft toolbox `copernicusmarine` (EUPL-1.2) as the extra `cmems` (ADR-001,
  decision 6): the author's confirmation.
- E-HYPE: FLOWS2C-EH (CC BY 4.0, open from 2026-12-31) and the 1961–2019 set, or
  HypeWeb (CC BY-SA 4.0)?
- Nogat step N: DEV §20 lines for C3S, Copernicus Marine's models and E-HYPE;
  `koga-store.json` in DEV-19.12's list of markers (and in Szkarpawa's).
