# Geography sources

## Ward boundaries (verified 14 December 2026)

| Item | Value |
| --- | --- |
| Source organisation | Office for National Statistics (ONS), Open Geography Portal |
| Dataset | **Wards (December 2025) Boundaries UK BGC** |
| Portal item | https://geoportal.statistics.gov.uk/ (item id `5cc0a7e3aa194a1080026eb13ce48dbe`, owner `ONSGeography_data`) |
| Service URL | https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/WD_DEC_2025_UK_BGC/FeatureServer/0 |
| Boundary vintage | December 2025 (matches the 31 December 2025 synthetic snapshot) |
| Resolution | BGC = generalised (20 m), clipped to the coastline. Suitable for thematic mapping, not for precise measurement. |
| Filter applied | `LAD25CD = 'E08000003'` (Manchester), applied by the ONS server at download |
| Records | 32 wards, `E05011350` to `E05011381` |
| Attributes kept | `WD25CD`, `WD25NM`, `LAD25CD`, `LAD25NM`, `BNG_E`, `BNG_N`, `LONG`, `LAT` |
| Native CRS | EPSG:27700 (British National Grid) |
| CRS of downloaded GeoJSON | EPSG:4326 (WGS 84 longitude/latitude). GeoJSON is defined in this CRS, and the download requested `outSR=4326`. |
| Access date | 14 December 2026 (file timestamps 23:56 UK time) |
| Licence | Open Government Licence v3.0, per the ONS geography licences page (https://www.ons.gov.uk/methodology/geography/licences, page last updated 26 April 2022) |

### Required attribution (must appear on every map and in the README)

> Source: Office for National Statistics licensed under the Open Government Licence v.3.0.
> Contains OS data © Crown copyright and database right 2025.

The licence page asks for `[year]` in the OS statement. 2025 is used here, the boundary
vintage year. Confirm this against the dataset's own metadata page when you build the map, and
change it if the page states otherwise.

### Files

| File | What it is |
| --- | --- |
| `data/geography/source/manchester_wards_dec2025_bgc.geojson` | Official boundaries as downloaded (unaltered). SHA-256 `42f56ca70ac6ffcad896da482bbf6bb8b1d81a1be6ffe5ed9c225e557bb24ddc` |
| `data/geography/source/manchester_wards_dec2025_attributes.json` | Official attributes as downloaded (unaltered). SHA-256 `0c4d802ebf7212c8c944a387f2ca76fb5f48f6ff83f40f4a0d470139483c12fc` |
| `data/geography/manchester_wards_dec2025.csv` | Ward reference table made from the attributes by `src/prepare_geography.py`, which also checks the count (32), uniqueness, the LAD code and that the attribute and boundary files agree |
| `data/processed/gis/ward_case_summary.csv` | Synthetic case aggregates per ward, keyed on `ward_code` = `WD25CD`, for the QGIS join |

### Download commands used (reproducible)

```bash
B="https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/WD_DEC_2025_UK_BGC/FeatureServer/0/query"
curl -G "$B" --data-urlencode "where=LAD25CD='E08000003'" \
  --data-urlencode "outFields=WD25CD,WD25NM,LAD25CD,LAD25NM,BNG_E,BNG_N,LONG,LAT" \
  --data-urlencode "outSR=4326" --data-urlencode "f=geojson" \
  -o data/geography/source/manchester_wards_dec2025_bgc.geojson
curl -G "$B" --data-urlencode "where=LAD25CD='E08000003'" \
  --data-urlencode "outFields=WD25CD,WD25NM,LAD25CD,LAD25NM,BNG_E,BNG_N,LONG,LAT" \
  --data-urlencode "returnGeometry=false" --data-urlencode "orderByFields=WD25CD" \
  --data-urlencode "f=json" -o data/geography/source/manchester_wards_dec2025_attributes.json
```

## Why this vintage

Ward boundaries change after boundary reviews. The synthetic snapshot is 31 Dec 2025, so the
December 2025 boundaries are the ones in force at that date. For later boundary sets, check
the ward codes before reusing this join.

## Important caveats for any map

- Case counts are **synthetic** and assigned to wards **at random**. They say nothing about real Manchester wards.
- Counts are **not adjusted** for population, area, number of businesses or housing stock. A higher count does not mean higher risk, worse compliance or poorer service.
- The project is independent and is not commissioned by or affiliated with Manchester City Council.

## Status

- Official boundaries obtained and verified: **done** (automated check: `tests/test_generation.py::test_ward_reference_matches_official_source`).
- Join keys prepared, and every one of the 32 summary rows matches a boundary (`tests/test_pipeline.py::test_gis_export_covers_every_ward_and_reconciles`): **done**.
- QGIS import, join, choropleth, export and project file: **PENDING**. QGIS 3.44.16 LTR is installed (15 Dec 2026). The candidate must perform the join and styling personally (Phase 5).
