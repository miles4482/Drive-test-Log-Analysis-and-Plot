# Drive-test Log Analysis and Plot

LTE **IDLE Mode scanner** and **Active Mode UE** logs from **Bogura** (Robi). Idle source is `Borga_Idle_V2.0.7z` and is unchanged. Active source is `Data_active_session ID_Bogra.zip.001/.002/.003` → `Data_active_session ID_Bogra.xlsb` (includes **Raw Session Id** for L3 join). The report draws **Robi** only.

## What these files are

| File(s) | Role | After extract |
| --- | --- | --- |
| `Borga_Idle_V2.0.7z` | IDLE Mode scanner export | `extracted/Borga_Idle_V2.0/1.csv` … `15.csv` |
| `Data_active_session ID_Bogra.zip.001` … `.003` | Active Mode UE export with Session ID (split zip) | `Data_active_session ID_Bogra.xlsb` → `output/Bogura_active_merged.csv.gz` |
| `System DUMP.xlsb` | Cell-level site dump. Several EUtranCellId values share one Sector name | Sector name on every arm, plus the distance line, on the individual bad-spot maps only |
| `Physical_Site_Database_V2.0.xlsx` | Earlier physical site database | Not used on the current maps |
| `Layer 3_Active Mode_Data_Robi_v1.7z` | Decoded Active Mode L3 (LTE-RRC) for Robi / GP / Banglalink | `output/L3_REPORT_FOR_BOGRA.xlsx` |
| `Call dropped & failed_Bogra.xlsx` + `Layer 3_*_Bogra.zip` (under `data/volte_rca/`) | VoLTE Drop/Fail sessions + L3 A/B | Sheet **Call Drop_Fail RCA** in Excel v2.24 |

Idle scanner columns include `Time`, `Longitude`, `Latitude`, `Cell Id`, `DL EARFCN`, `NB RSRP`, `NB RSRQ`, `NB RS SINR` (mapped to RSRP / RSRQ / SINR). Campaign is **Scanner**. Files 1–15 cover 11–21 May 2026.

Active columns are named `RSRP`, `RSRQ`, `SINR`, plus `Operator`, `Data Technology`, `DL EARFCN`, `CGI`, `Cell Id`, and **`Raw Session Id`**. The Session-ID xlsb covers 12 May 2026 08:09 through 21 May 2026 14:07. `Operator` contains Robi and Grameenphone. `Type` is M-PCell, M-SCell1 or M-SCell2. The report keeps rows whose operator is exactly **Robi** and whose Type is exactly **M-PCell**. Every Grameenphone row is dropped before a map, a histogram, or a bad spot, including its M-PCell rows. Robi secondary cells are dropped the same way. Cell Id is the Cell Id column, which is the E-UTRAN cell identity. An older export that only has `Home Operator` and `CGI` still loads: Cell Id is then the last number of the CGI.

Active auto mode keeps **one band at each latitude and longitude**: the strongest RSRP. RSRQ and SINR come from that row. Idle still collapses rows that share a latitude, longitude and timestamp, then keeps the strongest band in each scanner sweep (at most 4 s and 40 m).

```
Borga_Idle_V2.0.7z     -->  1.csv … 15.csv               -->  output/Bogura_merged.csv.gz
Data_active_session ID_Bogra.xlsb (d1…d15)  -->  output/Bogura_active_merged.csv.gz
```


## L3 REPORT FOR BOGRA (Robi vs GP)

Current file is **v11**. Each publish is a new version. Previous workbooks stay in the repo.

| Version | File | Contents |
| --- | --- | --- |
| v1 | `output/L3_REPORT_FOR_BOGRA_v1.xlsx` | Full parameter list. Sections: Mobility, Power, Idle mode, Others. |
| v2 | `output/L3_REPORT_FOR_BOGRA_v2.xlsx` | Stable settings and the idle-search finding. |
| v3 | `output/L3_REPORT_FOR_BOGRA_v3.xlsx` | Full list, named sections, one sheet per section, and a difference sheet per section. |
| v4 | `output/L3_REPORT_FOR_BOGRA_v4.xlsx` | v3, with TDD frame-structure parameters in their own section. |
| v5 | `output/L3_REPORT_FOR_BOGRA_v5.xlsx` | v4, with the mapped meaning inside the Robi value and GP value cells. |
| v6 | `output/L3_REPORT_FOR_BOGRA_v6.xlsx` | v5, with Power first on the Comparison sheet. |
| v7 | `output/L3_REPORT_FOR_BOGRA_v7.xlsx` | v6 plus on-net VoLTE call setup time for Robi, Grameenphone, and Banglalink. |
| v8 | `output/L3_REPORT_FOR_BOGRA_v8.xlsx` | Call setup split into segments. The slow Robi step is the caller voice bearer. |
| v9 | `output/L3_REPORT_FOR_BOGRA_v9.xlsx` | SIB7 GERAN kept out of the LTE idle rows. |
| v10 | `output/L3_REPORT_FOR_BOGRA_v10.xlsx` | Robi Band value and GP Band Value beside each operator value. |
| v11 | `output/L3_REPORT_FOR_BOGRA_v11.xlsx` | Each band line matches the value line beside it. |

`output/L3_REPORT_FOR_BOGRA.xlsx` is a copy of v11.

Mymensingh data Robi vs GP, current workbook: `output/L3_REPORT_FOR_MYMENSINGH_DATA_v3.xlsx`. Each band line matches the value line beside it. Earlier data workbooks remain `output/L3_REPORT_FOR_MYMENSINGH_DATA_v2.xlsx` and `output/L3_REPORT_FOR_MYMENSINGH_DATA.xlsx`.

## VoLTE call flow chart

Current file is **v16**. Previous charts stay in the repo. `output/L3_VOLTE_CALL_FLOW.html` is a copy of the current version.

| Version | File | Contents |
| --- | --- | --- |
| v1 | `output/L3_VOLTE_CALL_FLOW_v1.html` | First downloadable chart. |
| v2 | `output/L3_VOLTE_CALL_FLOW_v2.html` | Robi, Grameenphone, and Banglalink side by side. |
| v3 | `output/L3_VOLTE_CALL_FLOW_v3.html` | Colored-box call flow, three operators. |
| v4 | `output/L3_VOLTE_CALL_FLOW_v4.html` | Three colored-box ladders, one per operator. |
| v5 | `output/L3_VOLTE_CALL_FLOW_v5.html` | Full ladder, UE-A to UE-B. Good-RSRP sample (about −75 to −85 dBm). |
| v6 | `output/L3_VOLTE_CALL_FLOW_v6.html` | Same ladder. Strongest call of each operator. Nothing in the drive is above −50 dBm. |
| v7 | `output/L3_VOLTE_CALL_FLOW_v7.html` | v6, with a brace on the IMS core and the time that block takes. |
| v8 | `output/L3_VOLTE_CALL_FLOW_v8.html` | v7, with a brace on every step and the direction of that step. |
| v9 | `output/L3_VOLTE_CALL_FLOW_v9.html` | Idle calls compared with idle calls, and connected calls with connected calls. |
| v10 | `output/L3_VOLTE_CALL_FLOW_v10.html` | v9, with a ladder for UE-B idle and a ladder for UE-B connected. |
| v11 | `output/L3_VOLTE_CALL_FLOW_v11.html` | Idle and connected on one page. Strongest-coverage call per operator, tables at −90 dBm or better. |
| v12 | `output/L3_VOLTE_CALL_FLOW_v12_idle.html` and `…_v12_connected.html` | Same good-coverage ladders as v11, but idle and connected are separate pages. |
| v13 | `output/L3_VOLTE_CALL_FLOW_v13.html` | Idle then connected on one page. Each case has its own All three / Robi / BL / GP toolbar. |
| v14 | `output/L3_VOLTE_CALL_FLOW_v14.html` | Same layout as v13. Coverage target better than −60 dBm for idle and connected; strongest available call per case. |
| v15 | `output/L3_VOLTE_CALL_FLOW_v15.html` | V6 step table with Robi−BL gaps in red, Gap 1 / Gap 2 notes, and the same notes on the Robi flow chart. Idle then connected toolbars kept. |
| v16 | `output/L3_VOLTE_CALL_FLOW_v16.html` | Title: VoLTE Call Setup Benchmark with Competitor. Short summary notes only. |

## VoLTE call flow — Dhaka

Source: `Layer 3 Dhaka.7z` (Robi / Banglalink / Grameenphone, 21 A+B pairs). Current chart: **v8**.

| Version | File | Contents |
| --- | --- | --- |
| v1 | `output/L3_VOLTE_CALL_FLOW_DHAKA_v1.html` | Idle / connected sections with session pickers. |
| v2 | `output/L3_VOLTE_CALL_FLOW_DHAKA_v2.html` | All 21 calls one after another. Header per call: Session ID + RSRP for A and B. |
| v3 | `output/L3_VOLTE_CALL_FLOW_DHAKA_v3.html` | 8 wall-clock dial rounds (GP missing R1; Robi/BL missing R8). |
| v4 | `output/L3_VOLTE_CALL_FLOW_DHAKA_v4.html` | 7 paired rounds: every round has Robi+BL+GP by call order (GP ~125 s later OK). v15 format. |
| v5 | `output/L3_VOLTE_CALL_FLOW_DHAKA_v5.html` | Overall tab = v4. Category tab = idle/connected with all close-RSRP pairs (Δ≤8 dB). |
| v6 | `output/L3_VOLTE_CALL_FLOW_DHAKA_v6.html` | Same as v5 plus Notes (RCA) on each pair: which step/domain raised Robi CST. |
| v7 | `output/L3_VOLTE_CALL_FLOW_DHAKA_v7.html` | RCA notes as bullet points (Main / also / QCI1 / Domain). |
| v8 | `output/L3_VOLTE_CALL_FLOW_DHAKA_v8.html` | Category focus-point summary: late QCI1/183 return + INVITE outliers. |

`output/L3_VOLTE_CALL_FLOW_DHAKA.html` is a copy of v8.

```bash
python3 -c "import py7zr; py7zr.SevenZipFile('Layer 3_Active Mode_Data_Robi_v1.7z').extractall('extracted/l3')"
python3 build_l3_report_bogra.py
```


## How to rebuild the final file and plots

Needs `p7zip-full` plus Python packages in `requirements.txt`.

```bash
sudo apt-get install p7zip-full
pip install -r requirements.txt
python merge_and_analyze.py
```

The script:

1. Extracts `Borga_Idle_V2.0.7z` into `extracted/Borga_Idle_V2.0/`
2. Merges the 15 idle CSVs into `output/Bogura_merged.csv.gz`
3. Loads `Data_active_session ID_Bogra.xlsb` (or joins the `.zip.001/.002/.003` parts) and merges sheets d1–d15 into `output/Bogura_active_merged.csv.gz` (keeps `Raw Session Id`)
4. Writes KPI plots under `output/plots/` and a text summary in `output/analysis_summary.md`
5. Writes `output/Bogura_DriveTest_Report.xlsx` — freeze panes off and gridlines off on every sheet

You can rebuild only the Excel report from the merged CSV:

```bash
python generate_excel_report.py
```

The same program is also in one Jupyter notebook, `Bogura_DriveTest_Complete.ipynb`. Each section has a note. Run the cells from the top. The last cell builds the workbook, the web map, and the summary deck.

## Plots

After a successful run:

- `output/plots/01_route_rsrp.png` — best-server route colored by RSRP
- `output/plots/01_route_rsrq.png` — best-server route colored by RSRQ
- `output/plots/01_route_sinr.png` — best-server route colored by SINR
- `output/plots/02_kpi_histograms.png` — RSRP / RSRQ / SINR histograms
- `output/plots/03_kpi_vs_time.png` — KPIs over time
- `output/plots/04_rsrp_quality_bins.png` — coverage quality bins
- `output/plots/05_band_counts.png` — LTE band from DL EARFCN
- `output/plots/06_top_cells.png` — most-seen Cell Ids
- `output/plots/07_csv_counts.png` — sample counts by CSV file (`1.csv` … `15.csv`)
- `output/plots/08_bad_spots_rsrp.png` / `_rsrq.png` / `_sinr.png` — bad-spot maps (no site pies)

If `output/Bogura_merged.csv.gz` already exists, skip extract with:

```bash
python merge_and_analyze.py --from-merged
```

## Merged-log snapshot

| Item | Value |
| --- | --- |
| Archive | Borga_Idle_V2.0.7z (15 CSVs) |
| Scanner detections | 1,178,276 (11–21 May 2026) |
| Operator | Robi |
| Layers | L900 / L1800 / L2100 / L2600 |
| Dominant bands | B8 900 (28.4%), B1 2100 (25.4%), B3 1800 (23.5%), B41 2500 (22.7%) |
| Unique Cell Ids | 5,132 |

Active log (`Data_active_session ID_Bogra.xlsb`, sheets d1–d15, with `Raw Session Id`): 2,167,684 rows, 2,164,666 after exact duplicates are dropped. Robi 1,067,162, Grameenphone 1,100,522. The drawn set is Robi and M-PCell: 545,620 rows. At each latitude and longitude one band remains, the strongest RSRP: 269,268 plotted rows. The drive runs 2026-05-12 08:09 through 2026-05-21 14:07. Campaign is AUTO DATA. Idle is still `Borga_Idle_V2.0` and its charts are not retuned.

The Idle all-band coverage maps show the **best server per scanner sweep**. Rows that already share a latitude, longitude and timestamp are reduced to the strongest RSRP first (395,121 of 1,178,276). The scanner still writes the bands at their own millisecond timestamps and revisits each band about every 3 s, so the remaining rows are grouped into sweep windows (at most 4 s and 40 m of the same pass) before the strongest band is taken. Idle band maps are built from those surviving rows, then the same sweep.

RSRP / RSRQ / SINR coverage maps use the Page 1 legend:

**RSRP (dBm):** `-95 to 0` dark green, `-110 to -95` green, `-115 to -110` yellow, `-120 to -115` light red (light red from −115, and −115 and −120 are light red), `-150 to -120` red.

**RSRQ (dB):** `-10 to 0` green, `-17 to -10` yellow, `-30 to -17` red.

**SINR (dB):** `15 <= X < Max` blue, `10 <= X < 15` dark green, `5 <= X < 10` cyan, `0 <= X < 5` yellow, `-5 <= X < 0` orange, `Min < X < -5` red. SINR is unchanged. The RSRP and RSRQ coverage maps, their Cover histograms, and the RSRP and RSRQ bad-spot sheets use the four-colour and three-colour legends above. Each bad-spot legend sits inside the map on the left and shows that sheet's own sample count. SINR bad-spot sheets keep the previous SINR colours.

Throughput (PDCP DL) and CQI are on the same legend sheet but are not in these IDLE logs, so those maps are not drawn yet.

**RSRP / RSRQ / SINR sheets** show the **combined all-band IDLE map on the left**, then band-wise IDLE maps for L900, L1800, L2100 and L2600. The right side is the same view for **Active Mode (Robi UE)**. These sheets have no bad-spot circles. Every map sits on satellite imagery. Those maps do not overlay site pies.

**Bad Spot RSRP / RSRQ / SINR** are the Idle sheets. **Bad Spot RSRP_Active / RSRQ_Active / SINR_Active** apply the same rules to the Active Robi track. Each sheet puts the **combined all-band view on top with no circles**, then the bad spots one under another: Bad Spot 1, Bad Spot 2, and so on. Each of those maps is large and sits on the left. The columns on the right are a suggestion table for that spot. A blank stretch with no plot inside the circle is counted with the bad spot. Map numbers are omitted.

Active Mode plots **one band per latitude and longitude** (Robi only): the strongest RSRP, and the Cell Id that carried it. RSRQ and SINR follow that row, so L1800 and L2100 are not drawn on top of each other at the same coordinate. Idle collapses the same timestamp first, then keeps the strongest band per scanner sweep.

- Poor is **RSRP < −120 dBm** (red only; −120 is yellow and is not a bad spot), **RSRQ ≤ −20 dB** (inside the red bin; red above −20 is not poor), **SINR ≤ 0 dB** (orange and red)
- Maps and rules read the same **50 m road bins**: a bin is coloured by the median of the samples measured in it and counts as poor only when that median meets the rule above, and poor bins are drawn on top of good ones — so a circle can only sit on colour the map actually shows
- **Every poor run is covered by a circle.** Runs within 2 km join one circle when the poor road inside it spans at most 7 km, so the drawn circle stays within 10 km and covers that road. A longer poor road is split into several circles. Pockets more than 2 km apart stay separate circles even inside the same 10 km neighbourhood
- **The combined view has no circles**, on the Bad Spot sheet and on the RSRP, RSRQ and SINR sheets. Each of the 16 longest bad spots has its own large map, in that same order, and **one orange Excel shape** on that map (named Circle 1, Circle 2, …). The shape is not painted into the picture, so it can be dragged. The columns to the right of each map are the suggestion table. A driven stretch with no plot inside the circle is counted with that bad spot
- **Sector marks are only on those individual bad-spot maps.** Cells in `System DUMP.xlsb` are rolled up by the Sector column: one sector name covers many EUtranCellId values. If any sector of a site falls in the view, every sector of that site is drawn. The mark is a transparent cyan outline with no fill, and the Sector name is written at the end of each arm. A yellow dashed line starts at the end of the serving sector, not at the middle of the site, and runs to each red sample inside the orange circle. That cell is the Cell Id on the sample, and it has to be an L900, L1800, L2100 or L2600 cell in the dump. Every serving cell is drawn. The length beside the red is the full red stretch, and a short gap of good coverage stays in that length.
- **Discrete area:** leftover poor bins covering at least 1 km² where that area is at least half poor (dotted circle). With every run already covered, this drive has none
- Each sheet draws the 16 longest circles as separate maps and lists up to 300 in the table, longest first, and states the full count
- Published circle counts, with 0 discrete areas: Idle RSRP 26, RSRQ 45, SINR 204; Active Robi M-PCell on `Data_active_session ID_Bogra.xlsb` RSRP 97. These rules are locked in `LOGIC_LOCK`. `verify_report` fails if a rebuild moves a threshold, a colour, the circle size, or a count

### Cover shows the Active histograms and the DT route (v1.45)

The Cover sheet keeps the Idle dataset, KPI table, and Idle histograms. Under Active Mode it adds three native histograms (RSRP, RSRQ, SINR) for the plotted Robi rows, using the same legend colours as the Idle charts. Below that, drive details are on the left and the DT route is on the right. The route is only the road on satellite imagery: one colour, no legend, and no mode title. RSRP, RSRQ, SINR, bad-spot, and vs-KPI sheets are unchanged from v1.43, including the 96 movable circles.

### Maps are satellite, and each bad-spot circle is its own shape (v1.43)

Every coverage map and bad-spot map is drawn on Esri World Imagery. The combined view is the satellite route only: no circle is painted into it and no circle shape is placed on it. Bad Spot 1, Bad Spot 2, and the rest follow down the left side of the sheet, each a larger map with one movable circle. A site that falls in that view is drawn as a transparent cyan outline, one arm per sector, with the Sector name at the end of the arm and no fill. A circle is at most 10 km across. Where the poor road is in separate pockets, several circles sit inside that 10 km neighbourhood.

## Web coverage map (v1.69)

Download, unzip, and open `Bogura_DriveTest_Web_v1.69.html`. Site names are white with a dark edge so they stay readable on the satellite picture. Sector names on this map stay small. The larger sector names are on the bad-spot maps only. With KPI set to Blank, turn on Info and click a sector or the site centre to open the cell table. The coverage dots are unchanged from v1.67. This publish only moves the version.

**v1.69 web:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v1.69.zip

Previous: https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v1.67.zip

Previous web: https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v1.63.zip

The page opens as one window. Windows can be 1, 2, 3 or 4. One, two and three windows sit in a single row, each with its own controls. Four windows are two by two. The top row keeps the full control bar. The bottom row keeps Map, KPI, Mode and Band, so those maps can be set for the comparison. Map chooses Satellite, Google map, Google satellite, Terrain, Topographic or Street. The coloured plot marks are smaller than on v1.56. For now the comparison is RSRP; a window can still show RSRQ. Pan and zoom stay together. A spot click marks that place in every window and does not open a popup. Turn on Info, then click a spot, and that window alone shows a small Field and Value table. The table includes E_tilt, M_tilt, BW (dlChannelBandwidth, shown in MHz), Tx (noOfTxAntennas) and Rx (noOfRxAntennas). KPI can be Blank, which leaves the satellite map clear for general use. It has Idle and Active, all bands, and L900 / L1800 / L2100 / L2600. SINR and the bad-spot sheets are not on this page. It needs a network connection: the default picture is Esri World Imagery, the other map choices come from Google, OpenTopoMap and OpenStreetMap, and the zoom buttons come from Leaflet. Zooming moves the satellite picture and the coloured drive together. Click a spot and the popup shows **CellID** and **CellName** for that spot, plus the RSRP and RSRQ of its 50 m bin. A CellName that is not in the system dump is left blank. The Layer control is a dropdown. Tick more than one band, for example L900 and L1800, and the map draws one coverage trace for those bands, keeping the stronger RSRP in each 50 m bin. Pie widget draws every site from `System DUMP.xlsb` whose centre is inside the chart. Sector level shows the sector name as plain light text at the end of each arm, a little smaller than before, with no filled background. Site level shows the site name in white with a dark edge, at the centre, so it stays readable on the satellite picture. With KPI set to Blank, Info plus a click on a sector or on the site centre opens the same cell table used for a plotted spot: CellID, CellName, azimuth, height, E_tilt, M_tilt, BW, Tx, Rx and RS Power. RSRP and RSRQ stay blank because Blank draws no samples. Ruler follows the pointer after each click. A double-click ends that line and leaves the distances on the map, so the next line does not erase it. Click Ruler to clear every line, or double-click one line to remove only that line. Search finds a site or sector name and moves the map to it. Lat-long, beside Search, moves the map to a typed latitude and longitude, and the box shows the position after each move. A click also shows Azimuth, Height, E_tilt, M_tilt, BW, Tx, Rx and RS Power(dBm) from the system dump for that cell.

CellID and CellName come from the drive log and `System DUMP.xlsb`:

- Idle: CellID is the Sector Id column. CellName is the dump column EUtranCellId on the row whose eNBId and cellId match the idle eNB-Id and Sector Id. If several dump rows share that pair, the row with the same DL EARFCN is used.
- Active: CellID is Cell Id mod 256. The eNB id is Cell Id divided by 256, rounded down. CellName is the dump EUtranCellId for that eNBId and cellId, again preferring the matching EARFCN.

Colours match the sheets. RSRP is −95 to 0, −110 to −95, −120 to −110, and −150 to −120. RSRQ is −10 to 0, −17 to −10, and −30 to −17. A spot is one 50 m bin, coloured by the median. Rebuild the page data with `python3 build_web_map.py` after the merged logs or the system dump change. When only the Active Mode log changes, use `python3 build_web_map.py --active-only` so Idle maps stay as published, then bump the version in `web/index.html`.

GitHub shows `index.html` as a file, not as a running map. Download the `web` folder and open `index.html`, or serve that folder with any static file server.

## Download Excel report (v2.30) / Summary PPT (v2.23)

**v2.30 Excel (current):** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v2.30.xlsx

Summary PPT **v2.23 (current):** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v2.23.pptx

Web **v2.14:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v2.14.zip

Excel **v2.30** adds sheets **L3 parameter report** (Robi vs GP L3 diffs) and **Volte Call Analysis** (CST segments / timings / call list) from the L3 Bogura workstream, plus Call Drop_Fail RCA. PPT **v2.23**. Web **v2.14**. Check with `python3 validate_xlsx_package.py output/Bogura_DriveTest_Report_v2.30.xlsx`.

Rebuild L3 sheets into Excel: `python3 publish_report_v230.py` (needs `output/L3_REPORT_FOR_BOGRA_v8.xlsx`). Rebuild VoLTE Drop/Fail RCA: `python3 publish_report_v229.py`.

**v2.29 Excel:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v2.29.xlsx

**v2.28 Excel:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v2.28.xlsx

**v2.27 Excel:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v2.27.xlsx

**v2.26 Excel:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v2.26.xlsx

**v2.25 Excel:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v2.25.xlsx

**v2.24 Excel:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v2.24.xlsx

**v2.14 Excel:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v2.14.xlsx

Summary PPT **v2.22:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v2.22.pptx

Summary PPT **v2.21:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v2.21.pptx

Summary PPT **v2.20:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v2.20.pptx

Summary PPT **v2.19:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v2.19.pptx

Summary PPT **v2.18:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v2.18.pptx

Summary PPT **v2.17:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v2.17.pptx

Summary PPT **v2.16:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v2.16.pptx

Summary PPT **v2.15:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v2.15.pptx

Summary PPT **v2.14:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v2.14.pptx

**v2.13:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v2.13.xlsx

Summary PPT **v2.13:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v2.13.pptx

Web **v2.13:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v2.13.zip

**v2.12:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v2.12.xlsx

Summary PPT **v2.12:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v2.12.pptx

Web **v2.12:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v2.12.zip

**v2.11:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v2.11.xlsx

Summary PPT **v2.11:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v2.11.pptx

Web **v2.11:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v2.11.zip

**v2.10:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v2.10.xlsx

Summary PPT **v2.10:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v2.10.pptx

Web **v2.10:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v2.10.zip

**v2.09:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v2.09.xlsx

Summary PPT **v2.09:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v2.09.pptx

Web **v2.09:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v2.09.zip

**v2.08:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v2.08.xlsx

Summary PPT **v2.08:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v2.08.pptx

Web **v2.08:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v2.08.zip

**v2.07:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v2.07.xlsx

Summary PPT **v2.07:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v2.07.pptx

Web **v2.07:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v2.07.zip

**v2.06:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v2.06.xlsx

Summary PPT **v2.06:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v2.06.pptx

Web **v2.06:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v2.06.zip

**v2.05 (corrupt Excel — do not use):** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v2.05.xlsx

**v2.04 (corrupt Excel — do not use):** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v2.04.xlsx

**v2.03 (corrupt Excel — do not use):** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v2.03.xlsx

**v1.98 (corrupt Excel — do not use):** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v1.98.xlsx

Summary PPT **v2.05:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v2.05.pptx

Summary PPT **v2.02:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v2.02.pptx

Summary PPT **v2.01:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v2.01.pptx

Active source: `Data_active_session ID_Bogra.xlsb` (Raw Session Id). Active RSRP bad spots: **97**.

**v1.97:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v1.97.xlsx

**v1.96:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v1.96.xlsx

Active bad-spot maps: every red/blank run inside the area gets a circle and a solution; proposed azimuth arms are dotted with a minimum 45° sector gap. Idle-area maps under each Active spot draw the same yellow active serving lines (plus blue idle serving) so gaps are easy to compare. Built surgically from the openable v1.95 package. The web map stays v1.89.

## Download summary presentation (v1.96)

**v1.96 summary:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v1.96.pptx

Footer reads Excel v1.96 and Web v1.89. The web map stays v1.89.

## Download Excel report (v1.95)

**v1.95:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v1.95.xlsx

Fixes the Cover / Active RSRP histogram bars that showed two legend colours in one column (for example −116 dBm was yellow and light-red together). Each bar is one colour. Built surgically from the openable v1.94 package; charts and drawings stay unchanged. The web map stays v1.89.

## Download summary presentation (v1.95)

**v1.95 summary:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v1.95.pptx

Footer reads Excel v1.95 and Web v1.89. The web map stays v1.89.

## Download Excel report (v1.94)

**v1.94:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v1.94.xlsx

Excel-openable Neon pass. Built from the last known-good v1.90 package: navy / teal colours in styles, instruction clutter removed, charts and drawings left unchanged. Do not use v1.91–v1.93 (Excel rejects those). The web map stays v1.89.

## Download summary presentation (v1.94)

**v1.94 summary:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v1.94.pptx

Rebuilt from Excel v1.94. Footer reads Excel v1.94 and Web v1.89. The web map stays v1.89.

**v1.93 summary:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v1.93.pptx

**v1.89 summary:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v1.89.pptx

## Download Excel report (v1.93)

**v1.93:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v1.93.xlsx

Full ElementTree Neon rewrite — Excel may report the file as corrupt. Use v1.94 instead.

## Download Excel report (v1.92)

**v1.92:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v1.92.xlsx

Same Neon restyle as v1.91, with a chart XML fix. Overlapping banner merges still blocked Excel on some machines — use v1.93.

## Download Excel report (v1.91)

**v1.91:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v1.91.xlsx

Every sheet is restyled for a cleaner executive look. Instruction notes such as “How to read this workbook”, “Gridlines off”, and the long bad-spot methodology paragraphs are removed. Section bars, table headers, parameter cards, and solution badges use a navy / slate / teal palette. Maps, movable circles, and the 0.40 inch active-to-idle gap stay as they were. The summary stays v1.89 and the web map stays v1.89.

## Download Excel report (v1.90)

**v1.90:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v1.90.xlsx

On Bad Spot RSRP_Active the idle map sits 0.40 inch under the active map, the same clearance the text has beside the map. The active legend stays visible. Every other sheet is unchanged. The summary stays v1.89 and the web map stays v1.89.

## Download Excel report (v1.89)

**v1.89:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v1.89.xlsx

The Feeder swap sheet adds BOSDR02. Its three sectors are a rotation: A is heard on C, C on B, and B on A. All three arms are coloured. The five two-sector swaps stay red and cyan, with the third arm yellow. The other sheets are unchanged.

**v1.89 summary:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v1.89.pptx

**v2.06 web (current):** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v2.06.zip

**v2.05 web:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v2.05.zip

**v2.04 web:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v2.04.zip

**v2.03 web:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v2.03.zip

**v1.90 web:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v1.90.zip

**v1.89 web:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v1.89.zip

The web map has a Feeder button. It draws these idle swaps. Click a site for the sectors.

## Download Excel report (v1.88)

**v1.88:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v1.88.xlsx

On Bad Spot RSRP_Active a short gap sits under each active map so the legend on that map stays visible. The circle on every idle map is the same dashed orange as the circle on the active map. The other sheets are unchanged. The web map stays v1.73.

**v1.88 summary:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v1.88.pptx

The web map stays v1.73: https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v1.73.zip

## Download Excel report (v1.87)

**v1.87:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v1.87.xlsx

On Active Bad Spot 4 the circle shifts east so the blank just past the intersection is inside it. The green road beyond that blank stays outside. The idle map under that spot uses the same dashed orange circle. The other sheets are unchanged. The web map stays v1.73.

**v1.87 summary:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v1.87.pptx

The web map stays v1.73: https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v1.73.zip

## Download Excel report (v1.86)

**v1.86:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v1.86.xlsx

On the Feeder swap maps the yellow arm stays. The other two arms are bright red and bright cyan, with a dark edge, so they stay visible on the satellite photo. On Bad Spot RSRP_Active the idle map sits directly under the active map. Both circles stay orange. The other sheets are unchanged. The web map stays v1.73.

**v1.86 summary:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v1.86.pptx

The web map stays v1.73: https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v1.73.zip

## Download Excel report (v1.85)

**v1.85:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v1.85.xlsx

On the Feeder swap maps, each PCI is repeated along the dashed lines until that cell stops serving, about every 500 m, including behind the azimuth. The three arms, the matching dash colours, and the summary at the top stay as in v1.84. The other sheets are unchanged. The web map stays v1.73.

**v1.85 summary:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v1.85.pptx

The web map stays v1.73: https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v1.73.zip

## Download Excel report (v1.84)

**v1.84:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v1.84.xlsx

The Feeder swap sheet now starts with a summary of the five swaps. Each map keeps all three sector arms. The two swapped sectors are red and blue, the third arm is gold, and the dashed serving lines use that same colour. The lines run out to the samples that sector serves, including behind the azimuth, so the reach is visible. The arm label is the sector name and its PCI values, and those PCI numbers are also drawn on the RSRP map. The other sheets are unchanged. The web map stays v1.73.

**v1.84 summary:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v1.84.pptx

The web map stays v1.73: https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v1.73.zip

## Download Excel report (v1.83)

**v1.83:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v1.83.xlsx

Each bad-spot map is smaller, and the active map and the idle map under it stay the same size. The description, the parameter table and the comparison note start just to the right of that map, with a short gap. Three rows stay clear under the picture so the next bad-spot name is still visible. The circle, the suggestions and the Feeder swap sheet are unchanged. The web map stays v1.73.

**v1.83 summary:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v1.83.pptx

The web map stays v1.73: https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v1.73.zip

## Download Excel report (v1.82)

**v1.82:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v1.82.xlsx

The orange circle on each bad spot covers the red samples only, with a small margin, so green road outside the bad spot is left out. The idle map under each Active bad spot is the same size and the same window as the active map. Eight rows stay clear under that picture so the next bad-spot name is not covered by the legend. The description, the parameter table and the idle-versus-active note start further right, with a gap after the map. A new Feeder swap sheet uses the idle log only: two sectors of one site, each heard in the other's forward area, with a dashed line for each serving cell. A sample within 500 m is left out. The web map stays v1.73.

**v1.82 summary:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v1.82.pptx

The web map stays v1.73: https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v1.73.zip

## Download Excel report (v1.81)

**v1.81:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v1.81.xlsx

The idle map under each Active bad spot uses the same scale as the active map, with a little more road. The yellow dashed lines are the same serving-cell lines as the active map. A blue dash is an idle serving cell that is different. The web map stays v1.73.

**v1.81 summary:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v1.81.pptx

The web map stays v1.73: https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v1.73.zip

## Download Excel report (v1.80)

**v1.80:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v1.80.xlsx

The idle map under each Active bad spot is a bit smaller than the active map. It keeps the same orange circle, and it now shows the existing sites in that area and a yellow dashed line from each idle serving cell. A note to the right of the idle map compares idle and active coverage, and names the serving cells when they differ. The web map stays v1.73.

**v1.80 summary:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v1.80.pptx

The web map stays v1.73: https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v1.73.zip

## Download Excel report (v1.79)

**v1.79:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v1.79.xlsx

Each Active bad spot has two maps. The active map is on its own again. Under it, an idle coverage map shows only that bad-spot area, with the same RSRP colours. Idle bad spots, the KPI sheets, and the web map are unchanged.

**v1.79 summary:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v1.79.pptx

The web map stays v1.73: https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v1.73.zip

## Download Excel report (v1.78)

**v1.78:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v1.78.xlsx

The Active bad-spot sheet draws idle RSRP beside the red and blank road, and a short way past that road. The active colours stay on the road. The same RSRP colours on the side line show whether idle is healthy there. Every other sheet is unchanged. The summary deck uses those same maps. The web map stays v1.73.

**v1.78 summary:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v1.78.pptx

The web map stays v1.73: https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v1.73.zip

## Download Excel report (v1.77)

**v1.77:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v1.77.xlsx

Every red run is checked again. A downtilt of a far cell only controls overshoot. It counts as cover when an L900 neighbor inside 2 km already faces the red samples and the beam reaches them. Where that neighbor is missing, the spot gets an uptilt, an azimuth turn, or a 4th L900. Active Bad Spot 11 keeps the SGSDR03 4th sector at 258° and SGKMK01A at 25° with E_tilt 2° to 1° for the southern red samples. SGKMK07A turns from 0° to 24° and E_tilt goes from 4° to 1° for the western red samples. At 4° that beam lands at 479 m. At 1° it lands at 1,919 m, and those samples are 3.2 km away.

**v1.77 summary:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v1.77.pptx

The web map stays v1.73: https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v1.73.zip

## Download Excel report (v1.76)

**v1.76:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v1.76.xlsx

Active Bad Spot 11 keeps the SGSDR03 4th sector at 258°. SGKMK01A still turns from 0° to 25° toward the red samples on the other side of the circle, and E_tilt goes from 2° to 1° so the beam lands on those samples. At 2° the beam from the 34 m antenna lands at 974 m, and the red samples are 1.6 km away.

**v1.76 summary:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v1.76.pptx

The web map stays v1.73: https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v1.73.zip

## Download Excel report (v1.75)

**v1.75:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v1.75.xlsx

Active Mode is on the left of the RSRP, RSRQ and SINR sheets. Idle is on the right. The Cover summary lists Active, then Idle. A red run and a blank that sit off the first beam get their own sector. Active Bad Spot 11 keeps the SGSDR03 4th sector at 258° and turns SGKMK01A from 0° to 25° for the other side of the circle.

**v1.75 summary:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v1.75.pptx

The web map stays v1.73: https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v1.73.zip

## Download Excel report (v1.74)

**v1.74:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v1.74.xlsx

Each bad-spot map uses the sample header, legend, and dashed circle, and the PPT uses that same picture. Under the four text blocks, a parameter table lists every azimuth or tilt change. Existing is blank for a new site. New Plan is filled.

**v1.74 summary:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v1.74.pptx

The web map stays v1.73: https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v1.73.zip

## Download Excel report (v1.73)

**v1.73:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v1.73.xlsx

Each bad-spot map is paired with Serving Cells details, Bad Spot Details, Root Cause Analysis, and Suggestions. The summary deck and the web info panel use the same four blocks. The web map is v1.73.

**v1.73 summary:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v1.73.pptx

**v1.73 web:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Web_v1.73.zip

## Download Excel report (v1.72)

**v1.72:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v1.72.xlsx

Latest copy: https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report.xlsx

GitHub file page: https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/blob/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v1.72.xlsx

Previous: https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Report_v1.71.xlsx

The web map stays v1.69. The summary presentation is v1.72.

## Summary presentation (v1.72)

The example box on each bad-spot slide shows only the serving cell, the cell that served the red samples. A sector whose azimuth is turned keeps its current arm in the normal colour. The proposed azimuth is a blue dashed arm, labeled with the new degree and the size of the turn.

**v1.72 summary:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v1.72.pptx

Previous: https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v1.71.pptx

## Summary presentation (v1.71)

The first slide is a report page: the DT route table, then RSRP, RSRQ and SINR each as a short table and a share chart. The bad-spot summary is the second slide. The geographic RSRP, RSRQ and SINR maps follow. Each solution group shows every spot when there are 5 or fewer, and the first 5 otherwise. The example header reads "Proposed Solutions :" and the serving-cell line is the cell that served the red samples. Each cell action is its own numbered line. One slide named Annex follows the last example. The first annex slide draws the 12° angle on Idle Bad Spot 2 and records that this spot is an on-site EP check. The slides after it hold the rounding rule, how a solution is chosen, the map key, and the check that every red sample inside the circle is included.

Proposed azimuth, E_tilt and M_tilt are the nearest whole degree in the workbook and on the slides. Half a degree rounds up. The dump value stays as measured. An on-site EP check leaves the proposed azimuth blank.

**v1.71 summary:** https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v1.71.pptx

Previous: https://github.com/miles4482/Drive-test-Log-Analysis-and-Plot/raw/cursor/active-mode-11nov26-6bd5/output/Bogura_DriveTest_Summary_v1.70.pptx

## Excel report

`output/Bogura_DriveTest_Report_v1.72.xlsx` (also saved as `output/Bogura_DriveTest_Report.xlsx`)

### What changed in v1.72

A turned sector keeps the arm that is in the dump, in the same colour as the other sectors. The proposed azimuth is a blue dashed arm beside it, labeled with the new degree and the turn, for example 270° (+25°). The Cover sheet is unchanged. The web map stays v1.69.

### What changed in v1.71

Counts stay 26 idle and 99 active. Idle is 10 tilt-and-azimuth, 11 fourth-sector, 3 new-site and 2 on-site EP checks. Active is 42 tilt-and-azimuth, 45 fourth-sector, 12 new-site and 0 on-site EP checks. Inside the idle tilt-and-azimuth group, 6 spots turn an azimuth and 4 leave it.

- On site EP Check replaces a retune when the nearest site already faces the red road, within 12°, and that sector is missing from the log while another sector of the same site is on air. Idle Bad Spot 2 checks BOSDR07C, dump azimuth 350°. Idle Bad Spot 15 checks GBSGT03B, dump azimuth 150°. The serving cell on Idle Bad Spot 2 stays BOSDR96L21C. No active spot has this pattern.
- A new site still puts one sector on the bad spot. The other two sectors aim at the higher population around the site, and every pair of sectors is at least 40° apart. The bad-spot sector is 180° because the site sits just north of the spot.
- The Cover serving-cell column, and the same line on the example slides, is the cell that served the red samples. The sector column stays the sector in the solution.
- Two or more cell actions are numbered, one action on each line, in the Cover sheet and on the slides.

### What changed in v1.69

Counts stay 26 idle and 99 active: idle 11 tune, 12 fourth, 3 new; active 42 tune, 45 fourth, 12 new. Inside the tune group the idle split moved. Idle azimuth turns are now 7, and idle tilt-only spots are 4, because a far L2600 cell is no longer downtilted and the nearest site is tuned instead.

- A 4th sector turns the closest existing sector when the gap is under 30°, until the gap is about 45° and at least 30°. Active Bad Spot 1 turns BOSRK11C from 310° to 284°. The turned arm is drawn in gold.
- A far cell on the piece that new sector already covers is seen and left in place. Active Bad Spot 5 leaves GBSGT12C. The separate 50 m sample on Idle Bad Spot 12 is still downtilted: BOSBG03A L2100, E_tilt 2° to 4°.
- Idle L2600 is not downtilted. Idle Bad Spot 1 leaves BOSDR56A and uptilts BOGBT18C from 3° to 2°. Its azimuth already faces the road.
- A blank of at least 1.5 km can also turn the nearest other sector toward the far end. Active Bad Spot 5 turns GBGBD15A from 25° to 41°.
- Two or more cell actions are numbered. Active Bad Spot 7 has three points.
- Every bad-spot map keeps at least the nearest site in the frame. Active Bad Spot 27 shows JYPBB01.
- Proposed degrees in the workbook are whole numbers, the same rule as the slides.

### Every red piece in the circle (v1.67)

A far cell is downtilted when it serves any red sample inside the orange circle, including a short piece that is not the longest run. Idle Bad Spot 12 is the example: BOSBG03A L2100 serves the separate 50 m sample from 6,238 m and is pulled back, E_tilt 2° to 4°, as well as BOSBG26B on the 123 m piece. The same check adds the missed far cell on Idle 5 and on Active bad spots 4, 5, 6, 7, 9, 19, 25 and 31. The dashed line for that cell carries the tilt change. Later report builds keep this check on every red bin in the circle.

### Overshoot first, and clearer bad-spot labels (v1.66)

A cell that serves the red road from more than 4 km, and much farther than the nearest site, is downtilted by at most 2° so it stops overshooting. The nearest sector is left unchanged unless its own beam misses the road. On a bad-spot map the sector names are larger, every new-site sector shows its azimuth, and the distance and solution text has no filled box and sits beside the line rather than on the red samples. A dashed line to a sector that is outside the map carries that sector's name.

### Connected sector marks, summary beside the route (v1.63)

Sector marks are the connected Y again. On the Cover sheet, Bad Spot Summary across Mode sits to the right of the DT route, with Idle and Active counts together. The count table is no longer on the bad-spot sheets.

### Every bad spot, one cover table (v1.62)

Idle and Active each draw a map for every bad spot: 26 idle maps and 97 active maps. The Cover sheet has one BAD Spot Summary table for both modes, with the sector and the serving cell on each row. Sector marks are transparent and the arms no longer meet at the centre.

### 3 km fourth-sector reach, cover summary, and EP Details (v1.61)

A 4th L900 sector replaces a new site only when a host is inside 3 km. Past 3 km the final step is a new 3-sector site. The Cover sheet lists the Idle and Active bad-spot counts and the final solution for every spot. The EP Details sheet is the engineering-parameter tracker: one row per sector or cell, with the existing height, azimuth, E_tilt and M_tilt beside the proposed values. Sector marks on the map are lighter, and the sector and site names have no filled background.

### Fewer new sites, and downtilt limited to 2° (v1.60)

A new 3-sector site was kept only when the nearest existing site was farther than 4 km. Inside 4 km, a 4th L900 sector was aimed at the bad spot instead. Downtilt of an existing sector is limited to 2°. When the spot needs more downtilt, the final step is a 4th sector on a site within 1 km. Uptilt is unchanged. The web map adds Satellite, Google map, Google satellite, Terrain, Topographic and Street, and the plot marks are smaller.

### Scale bar, and the solution aimed at the red road (v1.59)

Every coverage map, the DT route, and every bad-spot map has a scale bar. The sector choice is aimed at the red samples. A blank inside the circle is still counted with that spot, and it no longer steers the tilt onto a sector that faces the blank instead of the red road. The findings name the serving cells on those red samples.

### Proposed site on the map, and a solution count (v1.58)

Each RSRP bad-spot map labels the yellow dashed line from a serving sector to the bad spot with that distance in metres. When the final solution is a new 3-sector site, that site is drawn in purple, and the sector toward the bad spot is long enough to reach it. When the final solution is a 4th L900 sector, that sector is drawn in orange from the existing site to the bad spot. Above the identified-spots table, one summary counts tilt and azimuth, 4th sector, and new site.

### RSRP bad spots only, with a final solution on every row (v1.57)

The workbook no longer has Bad Spot RSRQ, Bad Spot SINR, Bad Spot RSRQ_Active, or Bad Spot SINR_Active. Idle and Active each keep the RSRP bad-spot sheet. Every bad spot is listed, not only the 16 maps. The table adds Site, Population, and Final solution on the right.

A blank with no plot inside the circle is still part of that bad spot. The final step follows the distance. Inside about 2.5 km, azimuth and tilt of a facing sector can cover the spot, and the turn is kept only when WorldPop 2020 still serves the customers on the old bearing. A spot in the null between two sectors and within 1.5 km gets a new L900 sector aimed through that null. One or two sites inside 2.5 km use that 4th sector when the spot is in their null and the site is inside 2 km. Several nearby sites are tuned when one of them already faces the spot; otherwise a 4th sector inside 2 km is used. A 4th sector past 2 km is not proposed. If none of those cover the spot, the final step is a new 3-sector L900 site with an azimuth, E_tilt, and M_tilt for each sector.

### Serving-cell lines on the bad-spot maps (v1.53)

Each bad-spot map draws a yellow dashed line from the end of the serving sector to the red samples inside the orange circle. The cell is the Cell Id on L900, L1800, L2100 or L2600 in `System DUMP.xlsb`. The length beside the red is the full red stretch, and a short gap of good coverage stays in that length. Coverage sheets are the v1.52 maps.

### Active Mode uses the 11 Nov 2026 log (v1.52)

The Active maps, histograms and bad spots read `Data_active_session ID_Bogra.xlsb`, keeping operator **Robi** and Type **M-PCell**, and retaining `Raw Session Id` in the merged Active CSV for L3 join. Idle stays on `Borga_Idle_V2.0` with the same charts and the same circle counts (RSRP 26). Active bad-spot circles are RSRP 97.

### RSRP legend has light red from −115 (v1.51)

RSRP colours are −95 to 0 dark green, −110 to −95 green, −115 to −110 yellow, −120 to −115 light red, and −150 to −120 red. −115 and −120 are light red. A bad spot is still only the red bin, below −120 dBm.

### Active Mode uses Robi M-PCell rows (v1.50)

The v1.50 Active maps read `Borga_Active_mode.csv`, keeping Home Operator **Robi** and Type **M-PCell**. That short log is replaced in v1.52. Idle stays on `Borga_Idle_V2.0`. The v1.50 Active bad-spot circles were RSRP 2, RSRQ 0 and SINR 6.

### Bad-spot RSRP and RSRQ sit on satellite imagery (v1.48)

Bad Spot RSRP, Bad Spot RSRQ, and the two Active copies use the same Esri satellite basemap as the RSRP sheet. The legend stays inside the combined view, on the left, with that sheet's sample count in parentheses. An RSRP bad spot is only where the 50 m median is below −120 dBm. Light red, from −115 through −120, is not a bad spot. RSRQ and SINR rules are unchanged. SINR bad-spot pictures stay as published.

Sheet banners do not include the file version. The filename still carries the version when the report is updated.

| Sheet | Contents |
| --- | --- |
| Cover | Idle dataset, KPI tables, and histograms on top. Active Mode dataset, RSRP / RSRQ / SINR histograms, DT route, and drive details below |
| RSRP / RSRQ / SINR | Idle combined and L900 / L1800 / L2100 / L2600 maps on the left; Active Robi maps on the right |
| Bad Spot RSRP | Idle RSRP bad spots, with Site, Population and Final solution for every spot |
| Bad Spot RSRP_Active | Active Robi RSRP bad spots, same columns |
| RSRP vs KPIs | Idle: RSRP vs SINR, RSRP vs RSRQ, dual-axis chart, scatter with trend |
| RSRP vs KPIs_Active | The same chart set for the Active Robi UE |
| Sample Log | Evenly spaced subset of the Idle samples |

Every sheet has freeze panes disabled and worksheet gridlines turned off (screen and print). Charts are native Excel objects, not just pictures.
