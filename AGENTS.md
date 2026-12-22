# Bogura Drive-Test Agent Rules

Apply these rules to every Bogura Excel, PowerPoint, and web report.
Use only the Bogura logs in this repository.

## Bogura source files

- Idle: `Borga_Idle_V2.0.7z`
- Active: `Data_active_session ID_Bogra.xlsb`, including **Raw Session Id**
- CST: `Call Setup Time_CST dial to alert_Bogra.xlsx`
- System dump: `System DUMP.xlsb`
- Voice Layer 3: `Layer 3_Voice_Robi_v1.zip`
- Data Layer 3: `Layer 3_Active Mode_Data_Robi_v1.7z`

## Overlap check (mandatory — every report)

**ALWAYS check for overlap issues in EVERY Excel / PPT / Web report before finishing. Set this rule blindly — do not skip.**

1. After building or updating Drop/Fail (or any dense) slides, verify that **Root cause**, **Solution**, and **Key L3** (and any stacked text/boxes) **do not overlap**.
2. Build must call `assert_drop_fail_panel_no_overlap` (in `build_summary_ppt.py`) so overlap **fails the build**.
3. **Also** export Drop/Fail slides to PDF/PNG and visually confirm: text spilling past its box into the next section counts as overlap (shape bounds alone are not enough).
4. Drop/Fail layout: **Drop/fail side UP** (under title); **full Root cause under chart|map**; right panel = When / Solution / Key L3 only.
5. **Never ellipsis-truncate Solution, Root, or L3** (`…` / `...`). Finish every sentence. If it does not fit, add another slide. Drop/Fail L3 is **A party left, B party right, one shared time order**, small font so each message fits on one row. Slide count is adaptive.
6. Do **not** leave bare `YES` tokens in Root (write full sentences: “HO to GSM completed…”, “Dropped AFTER call already on GSM…”).
7. Right-panel bands must not overlap; Root lives in the left under-map band. Full Solution + full Root also on the dedicated full-text slide.
8. Same discipline for Excel (full Root Cause + full Solution text; no picture over text) and web cards.
9. Spot-check **every** Drop/Fail RCA slide set (all 9), not only Drop 1.

Also export and visually check overview summary slides and every other dense slide for overlap before finishing.

## Versions

- Excel / PPT / Web stay one version unless the change is explicitly PPT-only (layout) or Excel-only.
- Bump `REPORT` / `SUMMARY_VERSION` on every publish. Each published Excel, PowerPoint, and web download uses a new version number and new filenames. Do not reuse the previous version.
- Run `validate_xlsx_package.py` on every Excel publish.
- Sheet banners do not include the file version. The filename carries the version when the report is updated.
- Give a direct download link for every published Excel, PowerPoint, web zip, and installer.
- Do not resave the full Excel workbook with openpyxl. Graft changed sheets into the package.

## Excel workbook

- Freeze panes off on every sheet.
- Worksheet gridlines off, on screen and in print.
- Charts are native Excel objects, not only pictures.
- Do not put a version name inside the file.
- No picture over text. Full Root Cause and full Solution stay readable.

## Operator, modes, and bands

- Draw **Robi** only, unless a later Bogura instruction names another operator.
- Active Mode keeps rows whose operator is exactly **Robi** and whose Type is exactly **M-PCell**. Drop every other operator row, including that operator’s M-PCell rows. Drop Robi secondary cells the same way.
- Keep **Raw Session Id** in the Active merged log for the Layer 3 join.
- Band comes from **DL EARFCN** (3GPP), not from a Technology Band text column. Report layers are L900, L1800, L2100, and L2600 when those EARFCNs are present.
- Idle: collapse rows that share a latitude, longitude, and timestamp to the strongest RSRP, then keep the strongest band in each scanner sweep (at most 4 s and 40 m).
- Active: keep **one band at each latitude and longitude**, the strongest RSRP. RSRQ and SINR come from that same row.
- On each new Active Mode update, refresh the web report with `python build_web_map.py --active-only` so Idle maps stay as published. Then bump the web version.

## Coverage legends

RSRP / RSRQ / SINR coverage maps, Cover histograms, and the matching legends use these bins.

**RSRP (dBm):** `-95 to 0` dark green, `-110 to -95` green, `-115 to -110` yellow, `-120 to -115` light red (light red from −115; −115 and −120 are light red), `-150 to -120` red.

**RSRQ (dB):** `-10 to 0` green, `-17 to -10` yellow, `-30 to -17` red.

**SINR (dB):** `15 <= X < Max` blue, `10 <= X < 15` dark green, `5 <= X < 10` cyan, `0 <= X < 5` yellow, `-5 <= X < 0` orange, `Min < X < -5` red.

Each histogram bar is one colour. Throughput (PDCP DL) and CQI maps are drawn only when those columns are in the logs.

## Maps

- Every coverage map, DT route, and bad-spot map sits on satellite imagery and has a scale bar.
- RSRP, RSRQ, and SINR sheets: **Active Mode on the left**, Idle on the right. Combined all-band map, then L900, L1800, L2100, and L2600. These sheets have no bad-spot circles and no site pies.
- Cover lists Active, then Idle. Cover keeps the dataset, KPI tables, histograms, drive details, and the DT route. The route is the road on satellite imagery: one colour, no legend, and no mode title.
- Site pies stay off the KPI maps.

## Poor segments

Call a bad stretch a **Poor segment** on description text and map titles.

- Poor is **RSRP < −120 dBm** (red only; −120 is light red and is not a poor segment), **RSRQ ≤ −20 dB**, **SINR ≤ 0 dB**.
- Maps and rules read the same **50 m road bins**. A bin is coloured by the median of the samples in it and counts as poor only when that median meets the rule. Poor bins are drawn on top of good ones, so a circle can sit only on colour the map shows.
- Every poor run is covered by a circle. Runs within 2 km join one circle when the poor road inside it spans at most 7 km, so the drawn circle stays within 10 km. A longer poor road is split. Pockets more than 2 km apart stay separate.
- The combined view has **no circles**. Each poor segment has its own large map, longest first, with one orange Excel shape that can be dragged. The shape is not painted into the picture.
- A blank stretch with no plot inside the circle is counted with that poor segment. Map numbers are omitted.
- Sector marks are only on the individual poor-segment maps. Cells in the system dump are rolled up by Sector. If any sector of a site falls in the view, every sector of that site is drawn. The mark is a transparent cyan outline with no fill, and the Sector name is written at the end of each arm.
- A yellow dashed line starts at the end of the serving sector and runs to each red sample inside the orange circle. The cell is the Cell Id on the sample, and it has to be an L900, L1800, L2100, or L2600 cell in the dump. Every serving cell is drawn. The length beside the red is the full red stretch; a short gap of good coverage stays in that length.
- Discrete area: leftover poor bins covering at least 1 km² where that area is at least half poor (dotted circle).
- The workbook keeps Bad Spot RSRP_Active. RSRQ and SINR rules still colour the KPI maps. Do not restore RSRQ or SINR bad-spot sheets unless asked.
- Each poor-segment map is paired with Serving Cells, Bad Spot Details, Root Cause Analysis, and Suggestions. The summary deck and the web info panel use the same four blocks.
- Lock thresholds, colours, circle size, and published counts in `LOGIC_LOCK`. `verify_report` fails if a rebuild moves a threshold, a colour, the circle size, or a count.

## Solutions

- Proposed azimuth, E_tilt, and M_tilt are the nearest whole degree. Half a degree rounds up. The dump value stays as measured.
- Two or more cell actions are numbered, one action on each line.
- The serving-cell line is the cell that served the red samples. The sector column is the sector in the solution.
- The solution comes from the nearest site that can cover the poor segment. A farther site, and a site behind the nearest site, is not used while the nearest site can be tilted or turned.
- When the nearest L900 is more than 50° off the road, that nearest sector is turned onto the road. The turn is the full offset, up to 90°. A 4th sector is not used in its place.
- A nearby L900 within 1 km that already faces the road is kept when the nearest site is more than 60° off the road. The suggestion then adjusts that facing sector.
- A 4th sector is not used when a nearby sector already serves near the poor segment, or when that sector can be tilted or turned onto it. The suggestion then states the impact of that tilt or azimuth change.
- A serving cell on a layer other than L900 is an overshooter. A cell that serves the red road from more than 4 km, and much farther than the nearest site, is also an overshooter. Each overshooter is downtilted by 1° only, together with the nearest-site action.
- A far cell is downtilted when it serves any red sample inside the orange circle, including a short piece that is not the longest run.
- Downtilt of a near sector that is not an overshooter stays within 2°. Uptilt is unchanged.
- A 4th L900 sector is used only when no nearby sector can be tilted or turned onto the spot. The host is the nearest site inside 3 km. Past 3 km the final step is a new 3-sector site.
- A 4th sector turns the closest existing sector when the gap is under 30°, until the gap is about 45° and at least 30°.
- A red run and a blank that sit off the first beam get their own sector.
- On site EP Check replaces a retune when the nearest site already faces the red road, within 12°, and that sector is missing from the log while another sector of the same site is on air. An on-site EP check leaves the proposed azimuth blank.
- A new site puts one sector on the poor segment. The other two sectors aim at the higher population around the site, and every pair of sectors is at least 40° apart.
- A turned sector keeps the dump arm in the normal colour. The proposed azimuth is a blue dashed arm, labeled with the new degree and the turn.
- Every poor-segment map keeps at least the nearest site in the frame.
- The solution is aimed at the red samples. A blank inside the circle is still part of the spot and does not steer the tilt onto a sector that faces the blank.

## Drop/Fail, CST, CSFB, and Layer 3

- Analyse Robi calls whose Call Status is Dropped or Failed. Other operators stay out of the Drop/Fail section.
- Drop/Fail L3 is A party left, B party right, one shared time order. A red box marks where the call dropped or failed.
- Keep Layer 3 in original time order. Do not regroup by colour.
- VoLTE CST ANALYSIS lists every Robi completed VoLTE or SRVCC setup of 5 seconds or more, shortest setup to longest.
- The PowerPoint VoLTE CST section uses that same order. Show the 5 longest from 5 s to 10 s, every call from 10 s to 15 s, and the 5 longest of 15 s and above.
- CSFB Call Analysis follows the VoLTE call-analysis layout. CSFB CST Analysis covers every Robi A-party CSFB setup over 8 seconds. If CSFB Layer 3 is not in the Layer 3 files, say that the SIP ladder is unavailable.
- Summary slides sit after the bad-spot summary. Each summary slide links to its analysis. The overview summary highlights the coverage finding and the root cause, in the same style as the bad-spot summary.
- The annex includes the look-down slide: look-down = tan⁻¹ (height ÷ distance).
- A serving cell outside the main beam ends at “The sample is outside the main beam.”

## Web report

- The page opens as one window. Windows can be 1, 2, 3, or 4.
- Map choices: Satellite, Google map, Google satellite, Terrain, Topographic, Street.
- KPI can be Blank, Idle, or Active, with all bands and L900 / L1800 / L2100 / L2600.
- Site names are white with a dark edge. Sector names on the coverage map stay small. Larger sector names are on the poor-segment maps only.
- With KPI set to Blank, Info plus a click on a sector or the site centre opens the cell table.
- Rebuild page data with `python build_web_map.py` after the merged logs or the system dump change.

## Drive Test AI folders

When the files are arranged for the desktop tool, accept one `DriveTestReport` folder:

- Idle Mode Log File
- Active Mode Log File
- Layer 3 / Layer 3_Data
- Layer 3 / Layer 3_voice, named `{session}_A` and `{session}_B`
- Call Drop and Failed, with columns Call Status, Session Id A, Session Id B
- CST
- System Dump

Read csv, xlsb, xlsx, xls, txt, xml, log, sqz, and rar/zip/7z archives. A folder added later stays as Later task. Do not bundle UnRAR.exe in the installer. A RAR is opened with WinRAR or 7-Zip on the PC.

The tool writes `DriveTest_Report.xlsx`, `DriveTest_Summary.pptx`, and `DriveTest_Web.html` inside `DriveTestReport\output`.
