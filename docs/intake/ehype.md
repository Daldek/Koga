# Intake: E-HYPE, SMHI's European hydrological model (checked 2026-12-10)

Nogat plan `2026-12-09-koga`, decision 8: E-HYPE fills the rivers that no plan of
Obserwator covers (DE, RU with the Neva, BY, UA), its licence checked in F0. Verdict:
**not implemented in F0**; the access is not settled.

| Route | Licence | Access | Fit for Koga |
|---|---|---|---|
| HypeWeb, interactive maps ([hypeweb.smhi.se](https://hypeweb.smhi.se/explore-water/historical-data/)) | CC BY-SA 4.0 ([Data Quality page](https://hypeweb.smhi.se/water-services/data-quality/)): share-alike would bind products adapted from it | Excel files per catchment, clicked in a map; no documented API | no automation; share-alike unclear for model results |
| HypeWeb standard package „Historical Data, Europe-HYPE” | as above | NetCDF by order, price „Ask us”, a non-binding form ([page](https://hypeweb.smhi.se/water-services/data-delivery-services/standard-historical-e-hype/)) | paid, by contract |
| Zenodo [10.5281/zenodo.21874531](https://doi.org/10.5281/zenodo.21874531), FLOWS2C-EH, E-HYPE v4.3.2, 2000–2024 daily, 5302 coastal outlets of Europe (discharge, nutrients, sediment, water temperature) | CC BY 4.0 | embargoed until 2026-12-31 (FOCCUS, Horizon Europe 101133911); no files listed | the best fit after the embargo |
| Zenodo [10.5281/zenodo.17882392](https://doi.org/10.5281/zenodo.17882392), FOCCUS D5.1, the same data | CC BY 4.0 | embargoed until 2026-12-31, „available for the project members” | as above |
| Zenodo [10.5281/zenodo.10185658](https://doi.org/10.5281/zenodo.10185658), E-HYPE v3.1.8 runoff and nutrient loads 1961–2019, North Sea and Baltic, adapted to NEMO-Nordic (Ruvalcaba Baroni, SMHI, 2024) | CC BY 4.0 | open; one archive of 902 MB plus the grid and a PDF | a long record on an ocean model's grid; above this session's download limit |

For the author: choose the route (proposed: FLOWS2C-EH once its embargo ends,
10185658 for the years before 2000) and approve the DEV §20 line and the registry
source `ehype` (Nogat step N) before Koga fetches E-HYPE.
