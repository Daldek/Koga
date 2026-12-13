# Intake: E-HYPE, SMHI's European hydrological model (checked 2026-12-10)

Nogat plan `2026-12-09-koga`, decision 8: E-HYPE fills the rivers that no plan of
Obserwator covers (DE, RU with the Neva, BY, UA), its licence checked in F0.

**Decision of the author, 2026-12-10:** only the CC BY 4.0 records on Zenodo, never
HypeWeb (CC BY-SA 4.0). Implemented as the source `ehype` of `fields download`
([ADR-001](../decisions/001-koga.md), erratum 1): v3.1.8 before 2000, FLOWS2C-EH from
2000 once its embargo ends; until then the days to 2019 come from v3.1.8 and later days
are refused (`no_data`, reason `embargoed`).

| Route | Licence | Access | In Koga |
|---|---|---|---|
| HypeWeb, interactive maps ([hypeweb.smhi.se](https://hypeweb.smhi.se/explore-water/historical-data/)) | CC BY-SA 4.0 ([Data Quality page](https://hypeweb.smhi.se/water-services/data-quality/)): share-alike would bind products adapted from it | Excel files per catchment, clicked in a map; no documented API | not used |
| HypeWeb standard package „Historical Data, Europe-HYPE” | as above | NetCDF by order, price „Ask us” ([page](https://hypeweb.smhi.se/water-services/data-delivery-services/standard-historical-e-hype/)) | not used |
| Zenodo [10.5281/zenodo.21874531](https://doi.org/10.5281/zenodo.21874531), FLOWS2C-EH, E-HYPE v4.3.2, 2000–2024 daily, 5302 coastal outlets of Europe (discharge, nutrients, sediment, water temperature) | CC BY 4.0 | embargoed until 2026-12-31 (FOCCUS, Horizon Europe 101133911); no files listed, so Koga fetches the record's archive (`files-archive`) and its size is unknown until it opens | `ehype`, from 2000 |
| Zenodo [10.5281/zenodo.17882392](https://doi.org/10.5281/zenodo.17882392), FOCCUS D5.1, the same data | CC BY 4.0 | embargoed until 2026-12-31, „available for the project members” | not used (FLOWS2C-EH is its public release) |
| Zenodo [10.5281/zenodo.10185658](https://doi.org/10.5281/zenodo.10185658), E-HYPE v3.1.8 runoff and nutrient loads 1961–2019, North Sea and Baltic, on the NEMO-Nordic grid (Ruvalcaba Baroni, SMHI, 2024) | CC BY 4.0 | open: `zip_eypeDecVar.zip` (902,198,171 B), `area_NEMO-Nordic.nc` (2,590,772 B) | `ehype`, before 2000 (and to 2019 under the embargo) |

Not fetched in the session of 2026-12-10: the archive is 902 MB, above the session's
download limit; `koga fields download --source ehype --start 1961-01-01 --end
1999-12-31 --check` plans it. Nogat step N, which Koga's first release needed, is done
in standard 1.8 (2026-12-12): the lines EH and EP of E-HYPE (DEV-20.16, ECO-112) and
the registry source `ehype` (ECO-111).
