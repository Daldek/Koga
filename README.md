# Koga: the domain and forcing fields of a Baltic Sea model

## What it is

Koga checks the domain configuration of a sea model and downloads the fields that
force it (ERA5, CERRA, GTSM, Copernicus Marine and E-HYPE) into a store that keeps
every version with its source and licence. It does not build or run the model.
Researchers and engineers preparing a model of the Baltic use it through its CLI,
its Python library or its MCP and REST servers.

## Installation

Prerequisites: Git and [uv](https://docs.astral.sh/uv/getting-started/installation/).

```sh
uv tool install "git+https://github.com/Daldek/Koga.git@d34da08cfc5b102cd033558175054d8c9c981707"
koga --version
```

## First use

1. List the commands: `koga commands list`.
2. Get the Baltic domain configuration from the repository:

   ```sh
   git clone --depth 1 --branch develop https://github.com/Daldek/Koga.git koga-source
   ```

3. Check the domain:
   `koga domain validate --config-file koga-source/configs/baltic.yaml --json`.
4. Plan a month of ERA5 wind and pressure, offline and without credentials:

   ```sh
   koga fields download --product era5 --domain-file koga-source/configs/baltic.yaml \
     --start 2023-10-01 --end 2023-10-31 --check
   ```

## More

- [Usage guide](https://github.com/Daldek/Koga/blob/main/docs/USAGE.md)
- [Changelog](https://github.com/Daldek/Koga/blob/main/CHANGELOG.md)
- [Licence](https://github.com/Daldek/Koga/blob/main/LICENSE)

MIT licence · Author: Piotr de Bever ([Daldek](https://github.com/Daldek))
