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
| `cmems-phy` (Baltic) | a month | 73 MB |
| `cmems-wav` (Baltic) | a month | 7.0 GB |

Then run without `--check` after setting the credentials: `CDSAPI_URL`
(`https://cds.climate.copernicus.eu/api`) and `CDSAPI_KEY` (your personal access
token; accept each dataset's licence in your CDS profile), or
`COPERNICUSMARINE_SERVICE_USERNAME` and `COPERNICUSMARINE_SERVICE_PASSWORD`. A long
download runs as a user unit: `systemd-run --user --unit=koga-fields --collect
-p StandardOutput=file:/data/koga/fields.log koga fields download ...` (DEV-17.6).

The store keeps each file under `fields/<source>/<area>/versions/<label>_<sha8>/`
with its sidecar; `fields/<source>/<area>/<file>` is the current version. A second
run skips what is stored; `--force` fetches again and keeps the old version.
`--output-dir DIR` writes plain files instead.

## 3. The store

`koga store init [--root DIR]` prepares a root; the first download creates it
anyway. The root comes from `--root`, `KOGA_ROOT`, `[koga] root` of `nogat.toml` or
`<data_dir>/koga`; `config show` does not show it yet (Szkarpawa#4), every download
result does (`root`, `root_source`).
