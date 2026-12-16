# QGIS build guide (Phase 5)

**The case counts are synthetic** and were assigned to wards at random. The ward boundaries and
codes are official ONS data (see `gis/GEOGRAPHY_SOURCES.md`). A map made from them shows the
simulation only, and says nothing about real Manchester wards or services.

## What already exists, and what is yours to do

| Part | Who | Status |
| --- | --- | --- |
| Official boundaries downloaded, verified and hashed; ward reference table; ward aggregates keyed on the official code; automated join-key check (all 32 match) | AI implementation | Done (`gis/GEOGRAPHY_SOURCES.md`) |
| QGIS 3.44.16 LTR installed | Done 15 Dec 2026 (D27) | Not yet opened |
| Import boundaries and aggregates, attribute join, join reconciliation, choropleth, print layout with legend, title and attribution, PNG/PDF export, portable project file | **Elvis** (the specification says you do the import, join and styling yourself) | **PENDING** (P5-1 to P5-5) |

No map, screenshot or QGIS project exists yet. Don't describe one as built until you've made it.

## Files you will use

| File | Role |
| --- | --- |
| `data/geography/source/manchester_wards_dec2025_bgc.geojson` | 32 ward polygons, in EPSG:4326. Join field `WD25CD` |
| `data/processed/gis/ward_case_summary.csv` | One row per ward of synthetic counts. Join field `ward_code` |

What you save:

| File | What it is |
| --- | --- |
| `gis/civicinsight_wards.qgz` | Your QGIS project, saved with **relative** paths |
| `outputs/visuals/ward_received_choropleth.png` and `.pdf` | Your exported map |

---

## Session 7 (about 75 minutes): P5-1 to P5-3

### P5-1: Open QGIS and set the project CRS (10 min)

1. Open **QGIS 3.44** from Applications. The first time, macOS may ask you to confirm you want
   to open an app downloaded from the internet. It's the official, notarised build, so click
   **Open**.
2. **Project > New**.
3. **Project > Properties… > CRS**. Search for `27700`, select **OSGB36 / British National
   Grid (EPSG:27700)** and click **OK**.
4. **Project > Properties… > General**: set **Save paths** to **Relative**.
5. Save straight away with **Project > Save As…** to `gis/civicinsight_wards.qgz` inside the
   repository.

Learning point: the GeoJSON is stored in longitude and latitude (EPSG:4326), but you've told
the project to *display* in British National Grid, which uses metres. QGIS reprojects on the
fly. Write two sentences in the learning log: what a CRS is, and why British National Grid
suits a UK ward map (distances and areas in metres, and less distortion for Great Britain).

### P5-2: Import both layers (15 min)

**Boundaries**

1. **Layer > Add Layer > Add Vector Layer…**. For **Source**, browse to
   `data/geography/source/manchester_wards_dec2025_bgc.geojson`. Click **Add**, then **Close**.
2. Right-click the layer, choose **Open Attribute Table** and check there are **32** features
   and a `WD25CD` column. In the layer's **Properties > Information**, confirm its CRS is
   EPSG:4326.

**Case aggregates**

3. **Layer > Add Layer > Add Delimited Text Layer…**.
   - File name: `data/processed/gis/ward_case_summary.csv`
   - File format: **CSV (comma separated values)**
   - Record and Fields Options: **First record has field names** ticked, and **Detect field
     types** ticked
   - Geometry definition: **No geometry (attribute only table)**
4. Click **Add**, then **Close**. Open its attribute table. You should see 32 rows.
5. Check the field types in **Properties > Fields**. `received` must be an **integer**, not a
   string. If it's a string, the choropleth will sort it as text ("100" before "20"). Fix it by
   removing the layer and re-adding it with **Detect field types** ticked.

### P5-3: Join on the official ward code and reconcile (50 min)

**The join**

1. Right-click the boundary layer > **Properties… > Joins**. Click the green **+**.
2. Join layer: `ward_case_summary`. Join field: `ward_code`. Target field: `WD25CD`.
3. Tick **Custom field name prefix** and type `cases_`. Click **OK**, then **OK** again.
4. Open the boundary layer's attribute table. The `cases_…` columns should now sit alongside
   `WD25CD`.

**Reconcile the join (this is the important bit)**

5. *Unmatched boundaries.* In the attribute table, click **Select features using an
   expression** (the ε icon) and enter `"cases_ward_code" IS NULL`. How many are selected?
   What would a non-zero result mean?
6. *Unmatched case rows.* The join can also fail the other way: a summary row whose code
   isn't on the map. Compare the number of joined boundaries with the number of rows in
   `ward_case_summary`. Why does an attribute join in QGIS hide this kind of failure, and how
   would you detect it?
7. *Totals.* Open **View > Panels > Statistics**. Choose the boundary layer and the field
   `cases_received`. Note the **Sum**, and compare it with *Cases received* on the Excel
   Reconciliation sheet or in `outputs/tables/rpt_kpi_summary.csv`. Do the same for
   `cases_outstanding_at_snapshot`.
8. Record the three checks (unmatched boundaries, unmatched case rows, totals) in the learning
   log as a short reconciliation note: check, expected, actual, pass or fail.

Learning point: be ready to explain the difference between an *attribute join* (matching on a
shared key, as here) and a *spatial join* (matching on location). Why is joining on an official
code safer than joining on ward names? Look at the names containing `&`.

---

## Session 8 (about 60 minutes): P5-4 and P5-5

### P5-4: Choropleth of synthetic received counts (25 min)

1. Boundary layer **Properties… > Symbology**. Change **Single Symbol** to **Graduated**.
2. Value: `cases_received`. Colour ramp: a single-hue sequential ramp, such as **Blues**.
3. Mode: try **Natural Breaks (Jenks)** and then **Equal Count (Quantile)**, both with 5
   classes. Click **Classify** each time. Write down how the map's story changes between the
   two. Which would you use, and why?
4. Set the legend labels to whole numbers: click **Legend format** (or the **…** next to the
   classes), set precision to **0** and tick **Trim**.
5. Optional labels: **Labels > Single Labels**, value `WD25NM`, size 7. Turn them off again if
   the map gets cluttered.
6. Save the project (**Ctrl+S** / **⌘S**).

The caveat that must go on the map, and that you must be able to explain: these are **raw
counts** of **synthetic** cases. They're not adjusted for population, area, businesses or
housing stock, so a darker ward doesn't mean higher risk, poorer compliance or worse service.
How would you make a fairer comparison if this were real data? Name one denominator you would
use, and one data-protection issue that small counts can create.

### P5-5: Print layout, export and a portable project (35 min)

1. **Project > New Print Layout…**, name it `Ward map`.
2. **Add Item > Add Map**, then drag a rectangle over most of the page.
3. **Add Item > Add Label** for the title:
   `Cases received by ward, 2025 (SYNTHETIC DATA)`
4. **Add Item > Add Legend**. In its properties, rename the layer entry to
   `Cases received (synthetic, unadjusted)`.
5. **Add Item > Add Scale Bar** and **Add Item > Add North Arrow**.
6. **Add Item > Add Label** for the source and caveat. It must include, word for word:
   > Source: Office for National Statistics licensed under the Open Government Licence v.3.0.
   > Contains OS data © Crown copyright and database right 2025.

   and also: `Case counts are synthetic and randomly assigned. Not Manchester City Council data. Counts are not adjusted for population.`
   Check the OS year against the dataset's own metadata page, as `gis/GEOGRAPHY_SOURCES.md` asks.
7. **Layout > Export as Image…** to `outputs/visuals/ward_received_choropleth.png` (300 dpi),
   then **Layout > Export as PDF…** to the same name with `.pdf`. Create the `outputs/visuals`
   folder if it doesn't exist.
8. Save the project. **Portability test:** close QGIS, reopen `gis/civicinsight_wards.qgz` and
   check both layers load without a "handle unavailable layers" dialog. That shows the relative
   paths work.
9. Run `.venv/bin/python -m src.run_pipeline` again, then reopen the project. The map still
   works because the pipeline rewrites the CSV with the same name and the same content.

## Interview explanation (about 45 seconds, in your own words)

Cover: where the boundaries came from and their licence; why you chose the December 2025
vintage; what a CRS is and which one you used; the attribute join on `WD25CD`, and how you
proved no ward or case row was lost; why the map uses raw counts and what that does and
doesn't tell a manager.

## When you've finished

1. Update P5 in `docs/USER_EXERCISES.md` and add your entries to `docs/LEARNING_LOG.md`.
2. Tell Claude. It can then check the `.qgz` paths and the exported map, and update
   `docs/PROJECT_STATUS.md` and the acceptance checklist on the basis of the files you made.

## Troubleshooting

| Symptom | Likely cause |
| --- | --- |
| Map is blank after adding the layer | Right-click the layer and choose **Zoom to Layer(s)**. |
| Graduated classes look wrong ("100" < "20") | `received` was loaded as text. Re-add the CSV with **Detect field types** ticked. |
| All `cases_` fields are NULL | Join fields are the wrong way round, or a field type mismatch. Both codes must be text. |
| Terminal `qgis_process` warns `Cannot find proj.db` | Only affects command-line use. Set `PROJ_DATA=/Applications/QGIS.app/Contents/Resources/qgis/proj` (D27). The QGIS window is not affected. |
