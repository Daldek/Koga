# Koga: usage guide

## 1. A domain

A domain is a `koga-domain/1` YAML file; [configs/baltic.yaml](../configs/baltic.yaml)
is the Baltic (variant B, the open boundary Hanstholm–Lindesnes). Check it:

```bash
koga domain validate --config-file configs/baltic.yaml
```

Every problem comes at once in `details.errors`, each with its `location`
(`open_boundaries[0].points[1]`). Quote values YAML would read otherwise: a country
code `'NO'` (YAML reads `NO` as false), dates.

## 2. Fields

Plan first; the plan is offline and needs neither credentials nor extras:

```bash
koga fields download --source gtsm --start 2017-01-01 --end 2017-01-31 --check
```

| Source | Unit | About one month |
|---|---|---|
| `era5` (Baltic extent) | a month | 46 MB |
| `cerra` | a month, two files | 10.2 GB (whole grid) |
| `gtsm` | a whole month | 1.6 GB (every output location) |
| `cmems-phy` | a day's native file of the whole Baltic, about 46 MB | 1.4 GB |
| `cmems-wav` | a day's native file of the whole Baltic, about 210 MB | 6.5 GB |
| `cmems-mdt` | one static file | 2.4 MB |
| `ehype` | the files of a record, whole | v3.1.8: 905 MB once; FLOWS2C-EH: unknown until 2027 |

`ehype` takes SMHI's v3.1.8 record (1961–2019) for the days before 2000 and
FLOWS2C-EH (2000–2024) from 2000. FLOWS2C-EH is under embargo on Zenodo until
2026-12-31: until then the days to 2019 come from v3.1.8 (notice `record_embargoed`)
and a period reaching 2020–2024 is refused (`no_data`, reason `embargoed`).

The Climate Data Store needs `CDSAPI_URL` (`https://cds.climate.copernicus.eu/api`)
and `CDSAPI_KEY` (your personal access token; accept each dataset's licence in your
CDS profile) in the environment and the extra `cds`; Copernicus Marine's public bucket
and Zenodo need nothing. Keep the two variables in a file only you can read,
`~/.config/nogat/secrets/koga.env` (chmod 600), and run a download as a user unit that
loads it (DEV-17.6):

```bash
systemd-run --user --unit=koga-fields --collect \
  -p EnvironmentFile=$HOME/.config/nogat/secrets/koga.env -p MemoryMax=3G \
  -p StandardOutput=file:/data/koga/fields.log -p StandardError=file:/data/koga/fields.err \
  koga fields download --source era5 --domain-file configs/baltic.yaml \
  --start 2023-10-01 --end 2023-10-31
```

Koga reads no file with keys and passes both values to cdsapi, so `~/.cdsapirc` is
neither read nor created.

The store keeps each file under `fields/<source>/<area>/versions/<label>_<sha8>/`
(`whole` for a source served whole, the record's name for E-HYPE) with its sidecar;
`fields/<source>/<area>/<file>` is the current version. A second run skips what is
stored; `--force` fetches again and keeps the old version. `--output-dir DIR` writes
plain files instead.

## 3. The store

`koga store init [--root DIR]` prepares a root; the first download creates it
anyway. The root comes from `--root`, `KOGA_ROOT`, `[koga] root` of `nogat.toml` or
`<data_dir>/koga`; `config show` does not show it yet (Szkarpawa#4), every download
result does (`root`, `root_source`).
