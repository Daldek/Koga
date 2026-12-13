# Koga: a model of a sea on Hydraulik's engines, the Baltic first

Koga prepares a sea model's domain and downloads forcing fields into its store.
Its phase 0 is for researchers and engineers preparing a Baltic model; it does not
yet build or run the model.

## Install

1. Install Python 3.12 or newer, Git and [uv](https://docs.astral.sh/uv/getting-started/installation/).
2. Koga has no release tag yet. Install the current `develop` branch:

   ```sh
   uv tool install "git+https://github.com/Daldek/Koga.git@develop"
   ```

3. Check the installed tool:

   ```sh
   koga --version
   koga commands list
   ```

ERA5, CERRA and GTSM downloads additionally need the `cds` extra and Climate Data
Store credentials; see the [usage guide](docs/USAGE.md).

## First use

```sh
git clone --depth 1 --branch develop https://github.com/Daldek/Koga.git koga-source
koga domain validate --config-file koga-source/configs/baltic.yaml --json
koga fields download --source era5 --domain-file koga-source/configs/baltic.yaml \
  --start 2023-10-01 --end 2023-10-31 --check
```

`--check` plans the download offline without credentials. For the actual download,
the store and data-source requirements, see the [usage guide](docs/USAGE.md).

## More

- [Usage guide](docs/USAGE.md) · [Changelog](CHANGELOG.md) · [MIT licence](LICENSE)
- [Specification](docs/SPEC.md) · [Decisions](docs/DECISIONS.md)

Author: Piotr de Bever ([Daldek](https://github.com/Daldek)).
