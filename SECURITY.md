# Security policy

## Supported versions

Security fixes go into the latest release of Koga and the development branch
`develop`. Nothing is released yet: fixes go into `develop`.

## Reporting a vulnerability

Please do not report vulnerabilities in public issues or pull requests. Use GitHub's
private vulnerability reporting: open the **Security** tab of
<https://github.com/Daldek/Koga>, choose **Report a vulnerability** and describe the
problem, the affected version and, if possible, how to reproduce it.

## Scope

Koga downloads files with the user's credentials (the Copernicus Climate Data Store,
Copernicus Marine) and writes a store. Reports about credential handling (they must
come from the environment only and never be logged), path handling (the store root,
`--output-dir`, the MCP sandbox `--allow-dir`), parsing of domain configurations
(YAML), files fetched from providers (Copernicus Marine's bucket, Zenodo), or the
supply chain (Szkarpawa, cdsapi, PyYAML, jsonschema) are in scope.
