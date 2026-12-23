# Email — L3 Report for Bogura

**Subject:** Bogura Drive Test — Layer-3 differences, Robi vs GP, with the band of the higher value

---

Dear Sir / Madam,

Please find the Layer-3 comparison between Robi and Grameenphone from the Bogura Active Mode drive test.

**Purpose:** find where Robi and GP settings differ. The target is the difference itself.

**Source:** `Layer 3_Active Mode_Data_Robi_v1.7z`  
GP is the Operator field `Grameenphone`. Robi 20,251 messages. GP 23,465 messages.  
**Report:** `L3_REPORT_FOR_BOGRA_v11.xlsx`  
**Scope:** 250 parameters. **64** rows are not the same dominant value.

## 1. Summary

**Power.** No dominant difference. Uplink open-loop power and RS power match (`p0-NominalPUSCH` −67 dBm, RS power 18 dBm). Robi’s −67 dBm is mostly B3. GP’s −67 dBm is mostly B1.

**Idle mode.** This is the main policy gap. Robi `s-NonIntraSearch` is **54 dB** and GP is **10 dB**. Robi `t300` is **1000 ms** and GP dominant `t300` is **200 ms**. Robi keeps measuring other layers until serving coverage is strong. GP leaves that search much earlier. The higher Robi idle values are on **B3**. The lower GP idle values are on **B1**. Robi’s camped band is mostly B3. GP’s camped band is mostly B1.

**Mobility.** The dominant A3 offset is the same: **1 dB** on both networks. Robi’s 1 dB is mostly B3. GP’s 1 dB is mostly B1. Event A4 differs: Robi dominant A4 is **−124 dBm**, mostly B3. GP dominant A4 is **−116 dBm**, split, with B1 the largest share.

**Frame structure.** Both are TDD **sa2** on **B41**. The difference is special subframe **ssp7 (Robi)** versus **ssp5 (GP)**, also on B41.

**Other sections.** DRX is longer on Robi. Antenna is 2Tx on Robi and 4Tx on GP. Security algorithms match (**eea2 / eia2**). q-RxLevMin is **−128 dBm** on both. Paging is **rf128** on both.

## 2. Section table

Order: Power, then Idle, Mobility, Frame, then the other sections.

| Section | Parameters | Different | Robi only | GP only | Same |
| --- | ---: | ---: | ---: | ---: | ---: |
| Power | 28 | 0 | 0 | 0 | 28 |
| Idle mode | 73 | 19 | 9 | 0 | 45 |
| Mobility | 76 | 14 | 5 | 2 | 55 |
| Frame structure | 9 | 2 | 0 | 0 | 7 |
| Connected DRX | 6 | 2 | 0 | 0 | 4 |
| MAC | 5 | 1 | 0 | 0 | 4 |
| Scheduling request | 2 | 1 | 0 | 0 | 1 |
| Logical channel | 4 | 0 | 0 | 0 | 4 |
| RLC and PDCP | 11 | 0 | 0 | 0 | 11 |
| CQI and MIMO | 9 | 2 | 0 | 0 | 7 |
| Carrier Aggregation | 4 | 2 | 0 | 0 | 2 |
| RACH and PRACH | 3 | 1 | 0 | 0 | 2 |
| SRS | 10 | 3 | 0 | 0 | 7 |
| Security | 5 | 1 | 0 | 0 | 4 |
| RRC release | 3 | 0 | 0 | 0 | 3 |
| Others | 2 | 0 | 0 | 0 | 2 |

## 3. Major differences

| Parameter | Robi | GP |
| --- | --- | --- |
| s-NonIntraSearch | 54 dB | 10 dB |
| threshServingLow | 12 dB | 6 dB |
| s-IntraSearch | 62 dB | 58 dB |
| t300 | 1000 ms | 200 ms |
| Serving priority | 5 | 6 |
| Inter-frequency threshX-High | 14 dB | 22 dB |
| Inter-frequency threshX-Low | 14 dB | 12 dB |
| Event A4 RSRP | −124 dBm | −116 dBm |
| Special subframe | ssp7 | ssp5 |
| Antenna ports | 2Tx | 4Tx |

## 4. Section comparison

Every section, with every value line from the comparison sheet. The comment uses the dominant value and names the band of the higher value, or mix when the bands are split.

<div style="font-size:10px; line-height:1.25;">
<table style="font-size:10px; border-collapse:collapse; width:100%;">
<thead><tr>
<th style="border:1px solid #ccc; padding:2px 4px; text-align:left; font-size:10px;">Section</th>
<th style="border:1px solid #ccc; padding:2px 4px; text-align:left; font-size:10px;">Group</th>
<th style="border:1px solid #ccc; padding:2px 4px; text-align:left; font-size:10px;">Parameter</th>
<th style="border:1px solid #ccc; padding:2px 4px; text-align:left; font-size:10px;">Robi value</th>
<th style="border:1px solid #ccc; padding:2px 4px; text-align:left; font-size:10px;">GP value</th>
<th style="border:1px solid #ccc; padding:2px 4px; text-align:left; font-size:10px;">Comments</th>
</tr></thead>
<tbody>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PDSCH / RS Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">nomPDSCH_RS_EPRE_Offset</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0 → 0 dB [556, 48%]<br>5 → 5 dB [141, 12%]<br>1 → 1 dB [113, 10%]<br>2 → 2 dB [94, 8%]<br>-1 → -1 dB [85, 7%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0 → 0 dB [456, 35%]<br>2 → 2 dB [226, 18%]<br>3 → 3 dB [223, 17%]<br>1 → 1 dB [186, 14%]<br>-1 → -1 dB [127, 10%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B41.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PDSCH / RS Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">nomPDSCH_RS_EPRE_Offset_r10</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0 [222, 47%]<br>2 [121, 26%]<br>1 [50, 11%]<br>-1 [33, 7%]<br>3 [29, 6%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0 [402, 44%]<br>3 [131, 14%]<br>2 [125, 14%]<br>-1 [96, 11%]<br>1 [67, 7%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Both mostly B41.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PDSCH / RS Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">p_a</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dB_3 [425, 88%]<br>dB0 [42, 9%]<br>dB_1dot77 [15, 3%]<br>dB2 [2, 0%]<br>dB1 [1, 0%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dB_3 [397, 63%]<br>dB0 [229, 37%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi mix, B1 (44%) and B41 (28%). GP B3 (60%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PDSCH / RS Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">p_b</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1 [653, 82%]<br>0 [77, 10%]<br>2 [63, 8%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1 [774, 74%]<br>0 [279, 26%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi mix, B3 (42%) and B1 (38%). GP mix, B3 (51%) and B1 (49%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PDSCH / RS Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">referenceSignalPower</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">18 dBm [694, 88%]<br>15 dBm [76, 10%]<br>17 dBm [19, 2%]<br>20 dBm [2, 0%]<br>21 dBm [2, 0%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">18 dBm [774, 74%]<br>14 dBm [185, 18%]<br>11 dBm [91, 9%]<br>16 dBm [3, 0%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi mix, B3 (47%) and B1 (41%). GP mix, B3 (51%) and B1 (49%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PHR</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dl_PathlossChange</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dB1 [344, 89%]<br>dB3 [42, 11%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dB1 [336, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi B3 (42%). GP mix, band not seen (37%) and B1 (34%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PHR</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">periodicPHR_Timer</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf100 [344, 89%]<br>sf1000 [42, 11%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf100 [336, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi B3 (42%). GP mix, band not seen (37%) and B1 (34%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PHR</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">prohibitPHR_Timer</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf100 [386, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf100 [336, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi B3 (42%). GP mix, band not seen (37%) and B1 (34%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RACH Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaPreambleMsg3</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">4 → 8 dB [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">4 → 8 dB [486, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RACH Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">messagePowerOffsetGroupB</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dB10 [383, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dB10 [536, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RACH Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">powerRampingStep</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dB2 [383, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dB2 [536, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RACH Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">preambleInitialReceivedTargetPower</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dBm_104 [375, 98%]<br>dBm_110 [8, 2%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dBm_104 [536, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TPC (group)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">tpc_PDCCH_ConfigPUCCH</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">release [71, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">release [68, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi band not seen. GP band not seen.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TPC (group)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">tpc_PDCCH_ConfigPUSCH</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">release [71, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">release [68, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi band not seen. GP band not seen.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UL Power Control</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">accumulationEnabled</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TRUE [75, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TRUE [166, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi band not seen. GP mix, band not seen (60%) and B41 (32%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UL Power Control</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">alpha</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">al07 [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">al07 [484, 100%]<br>al08 [2, 0%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UL Power Control</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaF_PUCCH_Format1</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaF0 [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaF0 [486, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UL Power Control</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaF_PUCCH_Format1b</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaF3 [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaF3 [486, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UL Power Control</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaF_PUCCH_Format2</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaF1 [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaF1 [486, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UL Power Control</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaF_PUCCH_Format2a</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaF2 [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaF2 [486, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UL Power Control</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaF_PUCCH_Format2b</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaF2 [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaF2 [486, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UL Power Control</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaMCS_Enabled</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">en0 [75, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">en0 [166, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi band not seen. GP mix, band not seen (60%) and B41 (32%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UL Power Control</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">filterCoefficient</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">fc6 [88, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">fc6 [168, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi band not seen. GP mix, band not seen (60%) and B41 (32%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UL Power Control</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">p0_NominalPUCCH</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">-115 dBm [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">-115 dBm [486, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UL Power Control</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">p0_NominalPUSCH</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">-67 dBm [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">-67 dBm [484, 100%]<br>-87 dBm [2, 0%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UL Power Control</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">p0_UE_PUCCH</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0 dBm [75, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0 dBm [166, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi band not seen. GP mix, band not seen (60%) and B41 (32%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UL Power Control</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">p0_UE_PUSCH</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0 dBm [75, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0 dBm [166, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi band not seen. GP mix, band not seen (60%) and B41 (32%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UL Power Control</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">pSRS_Offset</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">5 [73, 97%]<br>1 [1, 1%]<br>2 [1, 1%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">5 [102, 61%]<br>9 [13, 8%]<br>13 [9, 5%]<br>2 [8, 5%]<br>11 [7, 4%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi band not seen. GP band not seen.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">IRAT GERAN Reselection</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">bandIndicator</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dcs1800 [54, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dcs1800 [1328, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Both mostly GERAN.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">IRAT GERAN Reselection</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">cellReselectionPriority</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1 [54, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">3 [1328, 96%]<br>5 [24, 2%]<br>4 [13, 1%]<br>6 [12, 1%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Higher value is GP 3, GERAN (100%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">IRAT GERAN Reselection</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">q_RxLevMin</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0 → -115 dBm [52, 96%]<br>6 → -103 dBm [2, 4%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0 → -115 dBm [1328, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Both mostly GERAN.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">IRAT GERAN Reselection</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">startingARFCN</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">51 [56, 78%]<br>52 [16, 22%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">89 [362, 26%]<br>662 [337, 24%]<br>90 [336, 24%]<br>746 [333, 24%]<br>751 [5, 0%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Different. Robi GERAN (100%). GP GERAN (100%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">IRAT GERAN Reselection</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">t_ReselectionGERAN</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1 [52, 96%]<br>2 [2, 4%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1 [332, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Both mostly GERAN.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">IRAT GERAN Reselection</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">threshX_High</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">7 → 14 dB [54, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">6 → 12 dB [1328, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Higher value is Robi 7 → 14 dB, GERAN (100%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">IRAT GERAN Reselection</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">threshX_Low</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">7 → 14 dB [52, 96%]<br>2 → 4 dB [2, 4%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1 → 2 dB [1328, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Higher value is Robi 7 → 14 dB, GERAN (100%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">IRAT UTRA Reselection</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">cellReselectionPriority</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">6 [77, 34%]<br>5 [65, 29%]<br>4 [40, 18%]<br>7 [38, 17%]<br>3 [5, 2%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">6 [67, 41%]<br>7 [54, 33%]<br>5 [42, 26%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi mix, band not seen (44%) and B3 (44%). GP band not seen.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">IRAT UTRA Reselection</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf_High</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">oDot75 [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">oDot75 [485, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">IRAT UTRA Reselection</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf_Medium</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">lDot0 [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">lDot0 [485, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle / SIB Common</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">additionalSpectrumEmission</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1 [75, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1 [111, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi B3 (79%). GP mix, B41 (37%) and B1 (34%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle / SIB Common</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">allowedMeasBandwidth</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">mbw75 [35, 35%]<br>mbw50 [33, 33%]<br>mbw25 [19, 19%]<br>mbw100 [12, 12%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">mbw100 [152, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Different. Robi B3 (100%). GP B3 (100%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle / SIB Common</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">freqBandIndicator</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">3 [373, 68%]<br>1 [129, 23%]<br>41 [31, 6%]<br>8 [17, 3%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1 [301, 54%]<br>3 [166, 30%]<br>41 [93, 17%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Different. Robi B3 (100%). GP B1 (100%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle / SIB Common</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">presenceAntennaPort1</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE [485, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle Redirect / Priority (t320)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">t320</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">min10 [37, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">min10 [44, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi mix, band not seen (43%) and B3 (35%). GP mix, band not seen (55%) and B1 (25%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">allowedMeasBandwidth</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">mbw100 [1277, 62%]<br>mbw25 [327, 16%]<br>mbw15 [189, 9%]<br>mbw75 [141, 7%]<br>mbw50 [116, 6%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">mbw100 [1016, 80%]<br>mbw75 [172, 14%]<br>mbw50 [76, 6%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Both mostly B41.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">allowedMeasBandwidth_r12</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">mbw100 [217, 97%]<br>mbw25 [7, 3%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Robi only, B41 (100%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">cellReselectionPriority</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">6 [1012, 57%]<br>5 [402, 23%]<br>3 [361, 20%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">7 [723, 57%]<br>6 [541, 43%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Higher value is GP 7, B41 (100%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">cellReselectionPriority_r12</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">6 [212, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Robi only, B41 (100%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dl_CarrierFreq</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">40940 [373, 18%]<br>3690 [361, 18%]<br>426 [288, 14%]<br>41138 [272, 13%]<br>40742 [268, 13%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1600 [327, 26%]<br>40142 [242, 19%]<br>40340 [238, 19%]<br>40538 [229, 18%]<br>250 [214, 17%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Different. Robi B41 (100%). GP B3 (100%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dl_CarrierFreq_r12</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">40742 [99, 44%]<br>41138 [97, 43%]<br>41336 [9, 4%]<br>40892 [6, 3%]<br>41288 [6, 3%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Robi only, B41 (100%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">presenceAntennaPort1</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE [2054, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE [1264, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Both mostly B41.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">presenceAntennaPort1_r12</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE [224, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Robi only, B41 (97%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">q_RxLevMin</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">-64 → -128 dBm [2042, 99%]<br>-60 → -120 dBm [12, 1%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">-64 → -128 dBm [1264, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Both mostly B41.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">q_RxLevMin_r12</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">-64 [224, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Robi only, B41 (97%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">reducedMeasPerformance_r12</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">true [224, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Robi only, B41 (97%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">t_ReselectionEUTRA</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1 [2042, 99%]<br>2 [12, 1%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1 [1264, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Both mostly B41.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">t_ReselectionEUTRA_r12</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1 [224, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Robi only, B41 (97%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">threshX_High</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">7 → 14 dB [1763, 86%]<br>11 → 22 dB [279, 14%]<br>9 → 18 dB [8, 0%]<br>2 → 4 dB [2, 0%]<br>6 → 12 dB [2, 0%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">11 → 22 dB [723, 57%]<br>5 → 10 dB [411, 33%]<br>8 → 16 dB [130, 10%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Higher value is GP 11 → 22 dB, B41 (100%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">threshX_High_r12</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">7 [212, 95%]<br>11 [12, 5%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Robi only, B41 (100%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">threshX_Low</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">7 → 14 dB [1763, 86%]<br>11 → 22 dB [279, 14%]<br>2 → 4 dB [12, 1%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">6 → 12 dB [716, 57%]<br>11 → 22 dB [411, 33%]<br>7 → 14 dB [137, 11%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Higher value is Robi 7 → 14 dB, B41 (57%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">threshX_Low_r12</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">7 [212, 95%]<br>11 [12, 5%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Robi only, B41 (100%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Intra-freq / Serving Reselection (SIB1/SIB3)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">cellBarred</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">notBarred [550, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">notBarred [560, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Intra-freq / Serving Reselection (SIB1/SIB3)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">cellReselectionPriority</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">5 [355, 94%]<br>3 [12, 3%]<br>6 [12, 3%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">6 [419, 86%]<br>7 [66, 14%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Higher value is GP 6, B1 (64%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Intra-freq / Serving Reselection (SIB1/SIB3)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">intraFreqReselection</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">allowed [550, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">allowed [560, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Intra-freq / Serving Reselection (SIB1/SIB3)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">q_Hyst</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dB4 [295, 78%]<br>dB6 [84, 22%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dB4 [485, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Intra-freq / Serving Reselection (SIB1/SIB3)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">q_QualMin_r9</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">-34 [4, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">-18 [52, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Higher value is GP -18, mix, B1 (52%) and B3 (48%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Intra-freq / Serving Reselection (SIB1/SIB3)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">q_RxLevMin</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">-64 → -128 dBm [919, 99%]<br>-60 → -120 dBm [10, 1%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">-64 → -128 dBm [1045, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Intra-freq / Serving Reselection (SIB1/SIB3)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">s_IntraSearch</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">31 → 62 dB [373, 98%]<br>22 → 44 dB [6, 2%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">29 → 58 dB [485, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Higher value is Robi 31 → 62 dB, B3 (71%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Intra-freq / Serving Reselection (SIB1/SIB3)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">s_NonIntraSearch</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">27 → 54 dB [349, 92%]<br>7 → 14 dB [24, 6%]<br>22 → 44 dB [6, 2%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">5 → 10 dB [419, 86%]<br>11 → 22 dB [66, 14%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Higher value is Robi 27 → 54 dB, B3 (76%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Intra-freq / Serving Reselection (SIB1/SIB3)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">t_ReselectionEUTRA</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1 [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1 [485, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Intra-freq / Serving Reselection (SIB1/SIB3)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">threshServingLow</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">6 → 12 dB [373, 98%]<br>1 → 2 dB [6, 2%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">3 → 6 dB [419, 86%]<br>9 → 18 dB [66, 14%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Higher value is Robi 6 → 12 dB, B3 (71%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PRACH / RACH Common (SIB2)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">highSpeedFlag</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE [485, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PRACH / RACH Common (SIB2)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">mac_ContentionResolutionTimer</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf64 [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf64 [485, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PRACH / RACH Common (SIB2)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">maxHARQ_Msg3Tx</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">5 [373, 98%]<br>4 [6, 2%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">8 [419, 86%]<br>5 [66, 14%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Higher value is GP 8, B1 (64%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PRACH / RACH Common (SIB2)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">messageSizeGroupA</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">b56 [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">b56 [485, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PRACH / RACH Common (SIB2)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">numberOfRA_Preambles</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n52 [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n52 [485, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PRACH / RACH Common (SIB2)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">preambleTransMax</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n10 [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n10 [485, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PRACH / RACH Common (SIB2)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ra_ResponseWindowSize</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf10 [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf10 [485, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PRACH / RACH Common (SIB2)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sizeOfRA_PreamblesGroupA</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n28 [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n28 [485, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PRACH / RACH Common (SIB2)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">zeroCorrelationZoneConfig</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">10 [365, 96%]<br>11 [14, 4%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">11 [485, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Different. Robi B3 (70%). GP B1 (55%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Paging / SI Scheduling</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">defaultPagingCycle</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">rf128 [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">rf128 [485, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Paging / SI Scheduling</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">modificationPeriodCoeff</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n2 [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n2 [485, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Paging / SI Scheduling</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">nB</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">oneT [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">oneT [485, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Paging / SI Scheduling</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">si_Periodicity</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">rf16 [550, 46%]<br>rf32 [550, 46%]<br>rf64 [93, 8%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">rf16 [560, 37%]<br>rf32 [560, 37%]<br>rf64 [405, 27%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Paging / SI Scheduling</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">si_WindowLength</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms40 [550, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms40 [560, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SIB2 Common Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">additionalSpectrumEmission</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1 [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1 [485, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SIB2 Common Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaPUCCH_Shift</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ds1 [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ds1 [485, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SIB2 Common Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">enable64QAM</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TRUE [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TRUE [485, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SIB2 Common Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">enable64QAM_v1270</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">true [27, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">true [452, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi mix, B41 (44%) and B3 (33%). GP B1 (55%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SIB2 Common Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">groupHoppingEnabled</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE [485, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SIB2 Common Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">hoppingMode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">interSubFrame [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">interSubFrame [485, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SIB2 Common Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n_SB</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">4 [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">4 [485, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SIB2 Common Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">pusch_HoppingOffset</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0 [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">22 [382, 79%]<br>0 [103, 21%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Different. Robi B3 (70%). GP B1 (60%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SIB2 Common Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sequenceHoppingEnabled</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE [485, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SIB2 Common Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">timeAlignmentTimerCommon</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">infinity [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">infinity [485, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SIB2 Common Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ul_Bandwidth</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n100 [269, 72%]<br>n75 [94, 25%]<br>n25 [12, 3%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n100 [419, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UE Timers &amp; Constants (SIB2)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n310</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n10 [373, 98%]<br>n20 [6, 2%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n10 [485, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UE Timers &amp; Constants (SIB2)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n311</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n1 [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n1 [485, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UE Timers &amp; Constants (SIB2)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">t300</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms1000 [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms200 [351, 72%]<br>ms1000 [134, 28%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Higher value is Robi ms1000, B3 (70%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UE Timers &amp; Constants (SIB2)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">t301</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms200 [373, 98%]<br>ms1000 [6, 2%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms200 [485, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UE Timers &amp; Constants (SIB2)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">t310</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms1000 [373, 98%]<br>ms2000 [6, 2%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms1000 [485, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UE Timers &amp; Constants (SIB2)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">t311</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms10000 [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms10000 [485, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Cell Individual Offset</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">cellIndividualOffset</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dB0 [526, 98%]<br>dB5 [11, 2%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dB0 [641, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi B3 (69%). GP mix, B1 (49%) and B3 (29%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Event A1</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">threshold_RSRP</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">24 → -116 dBm [254, 32%]<br>22 → -118 dBm [244, 31%]<br>30 → -110 dBm [127, 16%]<br>28 → -112 dBm [123, 15%]<br>55 → -85 dBm [21, 3%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">24 → -116 dBm [278, 24%]<br>21 → -119 dBm [227, 19%]<br>23 → -117 dBm [161, 14%]<br>0 → -140 dBm [131, 11%]<br>55 → -85 dBm [122, 10%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Event A2</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">threshold_RSRP</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">22 → -118 dBm [476, 34%]<br>15 → -125 dBm [326, 23%]<br>20 → -120 dBm [314, 22%]<br>24 → -116 dBm [134, 9%]<br>26 → -114 dBm [128, 9%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">21 → -119 dBm [631, 37%]<br>16 → -124 dBm [300, 17%]<br>17 → -123 dBm [218, 13%]<br>20 → -120 dBm [139, 8%]<br>53 → -87 dBm [94, 5%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Higher value is Robi 22 → -118 dBm, B3 (56%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Event A3 (HO)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">a3_Offset</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">2 → 1 dB [314, 46%]<br>-20 → -10 dB [257, 38%]<br>-30 → -15 dB [87, 13%]<br>-13 → -6.5 dB [19, 3%]<br>6 → 3 dB [2, 0%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">2 → 1 dB [360, 35%]<br>-20 → -10 dB [323, 31%]<br>-30 → -15 dB [313, 30%]<br>10 → 5 dB [29, 3%]<br>-13 → -6.5 dB [9, 1%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Event A3 (HO)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">reportOnLeave</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE [400, 59%]<br>TRUE [279, 41%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE [646, 62%]<br>TRUE [388, 38%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Event A4</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">threshold_RSRP</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">16 → -124 dBm [190, 88%]<br>6 → -134 dBm [12, 6%]<br>26 → -114 dBm [10, 5%]<br>32 → -108 dBm [2, 1%]<br>30 → -110 dBm [2, 1%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">24 → -116 dBm [67, 74%]<br>4 → -136 dBm [12, 13%]<br>26 → -114 dBm [8, 9%]<br>22 → -118 dBm [4, 4%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Higher value is GP 24 → -116 dBm, mix, B1 (39%) and B3 (31%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Event A5</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">threshold_RSRP</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">97 → -43 dBm [105, 48%]<br>6 → -134 dBm [69, 32%]<br>26 → -114 dBm [14, 6%]<br>0 → -140 dBm [11, 5%]<br>30 → -110 dBm [6, 3%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">97 → -43 dBm [217, 47%]<br>0 → -140 dBm [126, 27%]<br>4 → -136 dBm [53, 12%]<br>24 → -116 dBm [38, 8%]<br>31 → -109 dBm [13, 3%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Event A6 (SCell)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">a6_Offset_r10</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">2 → 1 dB [326, 86%]<br>-12 → -6 dB [43, 11%]<br>-30 → -15 dB [12, 3%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">2 → 1 dB [460, 79%]<br>-30 → -15 dB [123, 21%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Event A6 (SCell)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">a6_ReportOnLeave_r10</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE [338, 89%]<br>TRUE [43, 11%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE [583, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Event B1 (IRAT)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">b1_Threshold</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">b1_ThresholdGERAN [1, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">GP only, B3 (100%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Event B2 (IRAT)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">b2_Threshold1</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">threshold_RSRP [13, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Robi only, mix, B1 (31%) and B3 (31%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Event B2 (IRAT)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">b2_Threshold2</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">b2_Threshold2GERAN [13, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Robi only, mix, B1 (31%) and B3 (31%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Event B2 (IRAT)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">threshold_RSRP</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">22 → -118 dBm [6, 46%]<br>24 → -116 dBm [5, 38%]<br>26 → -114 dBm [2, 15%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Robi only, B1 (50%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ackNackSRS_SimultaneousTransmission</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TRUE [4, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TRUE [35, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Both mostly B41.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">antennaPortsCount</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">an2 [44, 48%]<br>an4 [34, 37%]<br>an1 [13, 14%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">an4 [82, 52%]<br>an2 [76, 48%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Higher value is GP an4, B1 (52%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">bandIndicator</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dcs1800 [49, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">GP only, GERAN (100%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">carrierFreq</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">426 [37, 16%]<br>3690 [36, 16%]<br>40940 [36, 16%]<br>41138 [36, 16%]<br>40742 [36, 16%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">250 [44, 27%]<br>1600 [44, 27%]<br>40142 [25, 15%]<br>40538 [25, 15%]<br>40340 [25, 15%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Different. Robi B1 (100%). GP B1 (100%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaPUCCH_Shift</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ds1 [179, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ds1 [291, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dl_CarrierFreq</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1399 [232, 74%]<br>426 [71, 23%]<br>40742 [5, 2%]<br>3690 [4, 1%]<br>41138 [2, 1%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">250 [199, 55%]<br>1600 [103, 28%]<br>40538 [26, 7%]<br>40340 [18, 5%]<br>40142 [16, 4%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Different. Robi B3 (100%). GP B1 (100%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">enable64QAM</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TRUE [314, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TRUE [362, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">enable64QAM_v1270</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">true [17, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">true [337, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi mix, B3 (53%) and B41 (41%). GP B1 (55%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">groupHoppingEnabled</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE [314, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE [362, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">highSpeedFlag</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE [251, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE [312, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">hoppingMode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">interSubFrame [314, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">interSubFrame [362, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">mac_ContentionResolutionTimer</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf64 [4, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf64 [51, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B1, GP B41.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">maxHARQ_Msg3Tx</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">4 [2, 50%]<br>5 [2, 50%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">5 [28, 55%]<br>8 [23, 45%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Higher value is GP 5, B41 (100%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">messageSizeGroupA</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">b56 [4, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">b56 [51, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B1, GP B41.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n_SB</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">4 [314, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">4 [362, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">numberOfRA_Preambles</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n52 [4, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n52 [51, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B1, GP B41.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">prach_ConfigIndex</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">6 [203, 81%]<br>3 [29, 12%]<br>5 [19, 8%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">6 [255, 82%]<br>3 [49, 16%]<br>5 [8, 3%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">prach_FreqOffset</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">7 [234, 93%]<br>10 [7, 3%]<br>13 [6, 2%]<br>4 [3, 1%]<br>6 [1, 0%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">7 [161, 52%]<br>16 [77, 25%]<br>13 [43, 14%]<br>3 [14, 4%]<br>12 [12, 4%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">preambleTransMax</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n10 [4, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n10 [51, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B1, GP B41.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">pusch_HoppingOffset</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0 [314, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">22 [284, 78%]<br>0 [78, 22%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Different. Robi B3 (74%). GP B1 (64%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ra_ResponseWindowSize</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf10 [4, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf10 [51, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B1, GP B41.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">rootSequenceIndex</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">498 [29, 9%]<br>672 [26, 8%]<br>390 [14, 4%]<br>294 [14, 4%]<br>336 [12, 4%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">18 [35, 10%]<br>180 [26, 7%]<br>12 [23, 6%]<br>510 [22, 6%]<br>6 [21, 6%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Different. Robi mix, B3 (55%) and B1 (45%). GP mix, B1 (43%) and B41 (31%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sequenceHoppingEnabled</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE [314, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE [362, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sizeOfRA_PreamblesGroupA</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n28 [4, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n28 [51, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B1, GP B41.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">soundingRS_UL_ConfigCommon</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">setup [4, 57%]<br>release [3, 43%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">setup [35, 56%]<br>release [27, 44%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Both mostly B41.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">srs_BandwidthConfig</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">bw0 [4, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">bw0 [28, 80%]<br>bw3 [7, 20%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Both mostly B41.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">srs_MaxUpPts</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">true [4, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">true [28, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Both mostly B41.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">srs_SubframeConfig</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sc0 [4, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sc0 [28, 80%]<br>sc3 [7, 20%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Both mostly B41.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">t304</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms500 [314, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms500 [362, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">targetPhysCellId</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">61 [33, 11%]<br>109 [29, 9%]<br>49 [15, 5%]<br>430 [12, 4%]<br>161 [12, 4%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">30 [27, 7%]<br>385 [23, 6%]<br>13 [22, 6%]<br>404 [22, 6%]<br>384 [21, 6%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Different. Robi mix, B3 (52%) and B1 (48%). GP mix, B3 (52%) and B1 (48%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ul_CarrierFreq</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">19399 [232, 76%]<br>18426 [71, 23%]<br>21690 [4, 1%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">18250 [199, 66%]<br>19600 [103, 34%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Different. Robi B3 (100%). GP B1 (100%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">zeroCorrelationZoneConfig</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">10 [242, 96%]<br>11 [9, 4%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">11 [312, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Different. Robi B3 (72%). GP B1 (58%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Meas Gap</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">gapOffset</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">gp0 [348, 91%]<br>gp1 [34, 9%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">gp0 [305, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Meas Gap</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">gp0</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0 [47, 14%]<br>7 [42, 12%]<br>1 [35, 10%]<br>3 [28, 8%]<br>13 [27, 8%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">23 [34, 11%]<br>8 [28, 9%]<br>28 [25, 8%]<br>33 [21, 7%]<br>1 [17, 6%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Different. Robi B3 (57%). GP mix, band not seen (47%) and B41 (35%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Meas Gap</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">gp1</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">2 [14, 41%]<br>12 [6, 18%]<br>6 [5, 15%]<br>7 [3, 9%]<br>1 [2, 6%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Robi only, mix, B41 (43%) and B1 (29%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Meas Gap</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">measGapConfig</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">setup [382, 59%]<br>release [266, 41%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">setup [305, 64%]<br>release [175, 36%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Meas Object</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">allowedMeasBandwidth</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">mbw100 [705, 47%]<br>mbw75 [412, 27%]<br>mbw50 [230, 15%]<br>mbw25 [125, 8%]<br>mbw15 [35, 2%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">mbw100 [1713, 84%]<br>mbw75 [242, 12%]<br>mbw50 [93, 5%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi mix, B3 (51%) and B41 (49%). GP B41 (53%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Meas Object</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">bandIndicator</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dcs1800 [18, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dcs1800 [6, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Both mostly GERAN.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Meas Object</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">carrierFreq</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">426 [591, 39%]<br>1399 [505, 34%]<br>40742 [124, 8%]<br>41138 [113, 7%]<br>40940 [108, 7%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1600 [585, 29%]<br>250 [553, 27%]<br>40340 [311, 15%]<br>40538 [303, 15%]<br>40142 [285, 14%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Different. Robi B1 (100%). GP B3 (100%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Meas Object</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">measCycleSCell_r10</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf320 [708, 79%]<br>sf640 [185, 21%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf640 [71, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Higher value is GP sf640, B41 (69%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Meas Object</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">offsetFreq</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dB0 [1507, 99%]<br>0 [13, 1%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dB0 [1285, 63%]<br>dB_6 [763, 37%]<br>0 [5, 0%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi mix, B1 (39%) and B3 (34%). GP mix, B3 (46%) and B1 (43%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Meas Object</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">presenceAntennaPort1</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE [1507, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE [2048, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi mix, B1 (39%) and B3 (34%). GP mix, B41 (44%) and B3 (29%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Measurement / Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">altCQI_Table_r12</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">allSubframes [189, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">allSubframes [271, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi B3 (48%). GP mix, band not seen (29%) and B41 (27%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Measurement / Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">cqi_FormatIndicatorPeriodic</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">widebandCQI [215, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">widebandCQI [98, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi B3 (41%). GP band not seen.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Measurement / Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">cqi_FormatIndicatorPeriodic_r10</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">widebandCQI_r10 [842, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">widebandCQI_r10 [1175, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi mix, B3 (41%) and B1 (30%). GP B1 (44%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Measurement / Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">cqi_Mask_r9</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">setup [2, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">setup [214, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Measurement / Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">cqi_ReportModeAperiodic</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">rm31 [216, 76%]<br>rm30 [67, 24%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">rm31 [59, 55%]<br>rm30 [48, 45%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi mix, band not seen (43%) and B3 (37%). GP mix, band not seen (54%) and B3 (32%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Measurement / Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">cqi_ReportModeAperiodic_r10</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">rm31 [1225, 90%]<br>rm30 [132, 10%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">rm31 [1755, 84%]<br>rm30 [333, 16%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi mix, B3 (42%) and B1 (28%). GP mix, B1 (46%) and B3 (33%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Measurement / Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">hysteresis</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">2 → 1 dB [2616, 73%]<br>5 → 2.5 dB [636, 18%]<br>4 → 2 dB [320, 9%]<br>1 → 0.5 dB [32, 1%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">2 → 1 dB [4150, 86%]<br>4 → 2 dB [361, 7%]<br>1 → 0.5 dB [330, 7%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Measurement / Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">maxReportCells</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1 [2309, 56%]<br>4 [882, 22%]<br>8 [517, 13%]<br>6 [389, 9%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1 [2902, 55%]<br>4 [1444, 27%]<br>8 [498, 9%]<br>6 [453, 9%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Measurement / Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">purpose</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">reportStrongestCells [389, 78%]<br>reportCGI [104, 21%]<br>handover [5, 1%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">reportStrongestCells [456, 100%]<br>handover [1, 0%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi B3 (58%). GP mix, B1 (47%) and B3 (25%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Measurement / Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">reportAmount</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">r1 [2504, 61%]<br>infinity [866, 21%]<br>r16 [389, 9%]<br>r8 [338, 8%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">r1 [3065, 58%]<br>infinity [1193, 23%]<br>r8 [582, 11%]<br>r16 [453, 9%]<br>r4 [4, 0%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Measurement / Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">reportInterval</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms480 [1860, 45%]<br>ms5120 [945, 23%]<br>ms10240 [738, 18%]<br>ms240 [444, 11%]<br>ms640 [104, 3%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms480 [1865, 35%]<br>ms5120 [1470, 28%]<br>ms10240 [1164, 22%]<br>ms240 [735, 14%]<br>ms2048 [63, 1%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Measurement / Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">reportQuantity</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">both [2588, 63%]<br>sameAsTriggerQuantity [1496, 37%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">both [3087, 58%]<br>sameAsTriggerQuantity [2208, 42%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Measurement / Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">si_RequestForHO_r9</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">setup [8, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Robi only, mix, B3 (50%) and B1 (38%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Measurement / Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">simultaneousAckNackAndCQI</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE [678, 64%]<br>TRUE [379, 36%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE [762, 60%]<br>TRUE [511, 40%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi mix, B3 (33%) and B1 (27%). GP B1 (56%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Measurement / Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">timeToTrigger</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms640 [3063, 85%]<br>ms320 [397, 11%]<br>ms160 [99, 3%]<br>ms1024 [42, 1%]<br>ms480 [3, 0%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms640 [3844, 79%]<br>ms160 [435, 9%]<br>ms320 [426, 9%]<br>ms1024 [106, 2%]<br>ms480 [30, 1%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Measurement / Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">triggerQuantity</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">rsrp [4084, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">rsrp [5295, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Quantity Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">filterCoefficientRSRP</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">fc6 [350, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">fc6 [415, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi B3 (61%). GP mix, B1 (49%) and B3 (26%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Quantity Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">filterCoefficientRSRQ</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">fc6 [350, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">fc6 [415, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi B3 (61%). GP mix, B1 (49%) and B3 (26%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Report Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">reportAddNeighMeas_r10</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">setup [255, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">setup [911, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi B3 (69%). GP mix, B1 (46%) and B3 (25%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Report Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">triggerType</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">event [3604, 88%]<br>periodical [493, 12%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">event [4841, 91%]<br>periodical [456, 9%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">s-Measure</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">s_Measure</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0 → disabled (always measure) [301, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0 → disabled (always measure) [303, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Frame structure</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Cyclic prefix — SIB</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ul_CyclicPrefixLength</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">len1 [379, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">len1 [485, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Frame structure</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Cyclic prefix — handover</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ul_CyclicPrefixLength</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">len1 [314, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">len1 [362, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Frame structure</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Special subframe — SCell</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">specialSubframePatterns</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ssp7 [106, 90%]<br>ssp5 [12, 10%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ssp5 [146, 84%]<br>ssp7 [27, 16%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Higher value is Robi ssp7, B41 (100%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Frame structure</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Special subframe — SIB</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">specialSubframePatterns</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ssp7 [19, 61%]<br>ssp5 [12, 39%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ssp5 [68, 73%]<br>ssp7 [25, 27%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Higher value is Robi ssp7, B41 (100%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Frame structure</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Special subframe — handover</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">specialSubframePatterns</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ssp5 [4, 57%]<br>ssp7 [3, 43%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ssp5 [44, 73%]<br>ssp7 [16, 27%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Both mostly B41.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Frame structure</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TDD ACK/NACK — dedicated</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">tdd_AckNackFeedbackMode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">multiplexing [8, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">multiplexing [30, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi B8 (50%). GP band not seen.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Frame structure</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TDD UL/DL configuration — SCell</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">subframeAssignment</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sa2 [118, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sa2 [173, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Both mostly B41.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Frame structure</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TDD UL/DL configuration — SIB</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">subframeAssignment</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sa2 [31, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sa2 [93, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Both mostly B41.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Frame structure</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TDD UL/DL configuration — handover</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">subframeAssignment</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sa2 [7, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sa2 [60, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Both mostly B41.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Connected DRX</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Connected DRX</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">drxShortCycleTimer</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1 [33, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1 [302, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Connected DRX</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Connected DRX</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">drx_InactivityTimer</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">psf200 [95, 58%]<br>psf80 [33, 20%]<br>psf5 [28, 17%]<br>psf8 [6, 4%]<br>psf100 [1, 1%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">psf80 [309, 61%]<br>psf4 [191, 38%]<br>psf8 [8, 2%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Higher value is Robi psf200, mix, B3 (39%) and B1 (33%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Connected DRX</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Connected DRX</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">drx_RetransmissionTimer</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">psf8 [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">psf8 [508, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Connected DRX</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Connected DRX</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">longDRX_CycleStartOffset</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf320 [96, 59%]<br>sf20 [34, 21%]<br>sf40 [33, 20%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf320 [309, 61%]<br>sf40 [191, 38%]<br>sf20 [8, 2%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi mix, B3 (39%) and B1 (32%). GP B1 (64%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Connected DRX</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Connected DRX</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">onDurationTimer</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">psf200 [95, 58%]<br>psf10 [34, 21%]<br>psf2 [33, 20%]<br>psf100 [1, 1%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">psf2 [296, 58%]<br>psf4 [193, 38%]<br>psf10 [9, 2%]<br>psf20 [6, 1%]<br>psf8 [2, 0%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Higher value is Robi psf200, mix, B3 (39%) and B1 (33%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Connected DRX</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Connected DRX</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">shortDRX_Cycle</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf20 [33, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf20 [302, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">MAC</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">MAC Main Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">maxHARQ_Tx</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n8 [153, 62%]<br>n5 [71, 29%]<br>n24 [19, 8%]<br>n16 [2, 1%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n5 [177, 69%]<br>n8 [81, 31%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Higher value is Robi n8, mix, band not seen (48%) and B3 (33%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">MAC</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">MAC Main Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">periodicBSR_Timer</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf10 [147, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf10 [182, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi mix, band not seen (52%) and B3 (27%). GP band not seen.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">MAC</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">MAC Main Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">retxBSR_Timer</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf320 [245, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf320 [258, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi mix, band not seen (40%) and B3 (36%). GP band not seen.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">MAC</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">MAC Main Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">timeAlignmentTimerDedicated</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">infinity [669, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">infinity [1009, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi B3 (45%). GP mix, B1 (48%) and B3 (25%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">MAC</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">MAC Main Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ttiBundling</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE [224, 91%]<br>TRUE [21, 9%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE [258, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi mix, band not seen (42%) and B3 (33%). GP band not seen.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Scheduling request</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Scheduling Request</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dsr_TransMax</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n64 [401, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n64 [461, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Scheduling request</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Scheduling Request</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sr_ConfigIndex</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">5 [48, 12%]<br>11 [46, 11%]<br>12 [40, 10%]<br>6 [39, 10%]<br>10 [39, 10%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">12 [80, 17%]<br>7 [59, 13%]<br>5 [57, 12%]<br>10 [44, 10%]<br>14 [30, 7%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Different. Robi B3 (46%). GP mix, band not seen (30%) and B1 (26%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Logical channel</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Logical Channel</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">bucketSizeDuration</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms300 [355, 51%]<br>ms100 [335, 49%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms300 [288, 52%]<br>ms100 [265, 48%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi mix, band not seen (47%) and B3 (29%). GP mix, band not seen (51%) and B1 (31%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Logical channel</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Logical Channel</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">logicalChannelGroup</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0 [352, 51%]<br>3 [222, 32%]<br>1 [116, 17%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0 [289, 52%]<br>3 [167, 30%]<br>1 [97, 18%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi mix, band not seen (47%) and B3 (29%). GP mix, band not seen (51%) and B1 (31%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Logical channel</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Logical Channel</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">prioritisedBitRate</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">kBps8 [441, 64%]<br>infinity [133, 19%]<br>kBps16 [116, 17%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">kBps8 [335, 61%]<br>infinity [121, 22%]<br>kBps16 [97, 18%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Logical channel</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Logical Channel</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">priority</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">12 [124, 18%]<br>4 [124, 18%]<br>16 [96, 14%]<br>6 [95, 14%]<br>1 [71, 10%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">12 [86, 16%]<br>4 [86, 16%]<br>6 [82, 15%]<br>15 [81, 15%]<br>1 [68, 12%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi mix, band not seen (42%) and B3 (39%). GP B1 (42%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC and PDCP</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PDCP / RLC UM</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">discardTimer</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">infinity [124, 73%]<br>ms150 [36, 21%]<br>ms100 [6, 4%]<br>ms750 [4, 2%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">infinity [72, 47%]<br>ms1500 [35, 23%]<br>ms150 [30, 20%]<br>ms750 [15, 10%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi band not seen. GP band not seen.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC and PDCP</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PDCP / RLC UM</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">headerCompression</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">notUsed [125, 73%]<br>rohc [46, 27%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">notUsed [107, 70%]<br>rohc [45, 30%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi band not seen. GP band not seen.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC and PDCP</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">maxRetxThreshold</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">t32 [257, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">t32 [254, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi band not seen. GP band not seen.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC and PDCP</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">pdcp_SN_Size</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">len12bits [46, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">len12bits [45, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi band not seen. GP band not seen.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC and PDCP</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">pollByte</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">kBinfinity [195, 76%]<br>kB25 [62, 24%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">kBinfinity [188, 74%]<br>kB25 [66, 26%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi band not seen. GP band not seen.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC and PDCP</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">pollPDU</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">pInfinity [195, 76%]<br>p32 [62, 24%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">pInfinity [188, 74%]<br>p32 [66, 26%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi band not seen. GP band not seen.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC and PDCP</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sn_FieldLength</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">size10 [190, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">size10 [90, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi mix, band not seen (46%) and B3 (33%). GP band not seen.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC and PDCP</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">statusReportRequired</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TRUE [124, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TRUE [107, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi band not seen. GP band not seen.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC and PDCP</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">t_PollRetransmit</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms45 [133, 52%]<br>ms40 [124, 48%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms45 [121, 48%]<br>ms40 [111, 44%]<br>ms200 [22, 9%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi band not seen. GP band not seen.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC and PDCP</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">t_Reordering</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms50 [154, 44%]<br>ms35 [133, 38%]<br>ms70 [65, 18%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms50 [178, 60%]<br>ms35 [121, 40%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi band not seen. GP band not seen.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC and PDCP</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">t_StatusProhibit</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms0 [195, 76%]<br>ms50 [62, 24%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms0 [177, 70%]<br>ms50 [55, 22%]<br>ms200 [22, 9%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi band not seen. GP band not seen.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">CQI and MIMO</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Antenna / TM</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">antennaPortsCount</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">an2 [280, 78%]<br>an4 [74, 21%]<br>an1 [6, 2%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">an4 [284, 56%]<br>an2 [221, 44%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Higher value is GP an4, B41 (61%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">CQI and MIMO</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Antenna / TM</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">codebookSubsetRestriction</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n2TxAntenna_tm4 [141, 72%]<br>n4TxAntenna_tm4 [54, 28%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n4TxAntenna_tm4 [152, 59%]<br>n2TxAntenna_tm4 [104, 40%]<br>n2TxAntenna_tm3 [1, 0%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Different. Robi B3 (36%). GP mix, B41 (44%) and B1 (26%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">CQI and MIMO</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Antenna / TM</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">maxLayersMIMO_r10</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">fourLayers [88, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">fourLayers [372, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi mix, B1 (43%) and B3 (42%). GP mix, B41 (35%) and B3 (35%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">CQI and MIMO</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Antenna / TM</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">transmissionMode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">tm4 [195, 73%]<br>tm2 [60, 22%]<br>tm1 [13, 5%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">tm4 [256, 63%]<br>tm2 [127, 31%]<br>tm7 [25, 6%]<br>tm3 [1, 0%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi B3 (42%). GP mix, B1 (31%) and B41 (28%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">CQI and MIMO</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Antenna / TM</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">transmissionMode_r10</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">tm4 [346, 95%]<br>tm2 [13, 4%]<br>tm1 [6, 2%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">tm4 [439, 74%]<br>tm2 [155, 26%]<br>tm3 [1, 0%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B1, GP B3.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">CQI and MIMO</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Antenna / TM</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ue_TransmitAntennaSelection</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">release [633, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">release [1004, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi mix, B1 (39%) and B3 (25%). GP mix, B41 (34%) and B3 (31%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">CQI and MIMO</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">CQI / PUSCH Dedicated</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">betaOffset_ACK_Index</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">9 [86, 82%]<br>11 [19, 18%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">9 [68, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi band not seen. GP band not seen.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">CQI and MIMO</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">CQI / PUSCH Dedicated</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">betaOffset_CQI_Index</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">12 [105, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">12 [68, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi mix, band not seen (47%) and B3 (28%). GP band not seen.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">CQI and MIMO</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">CQI / PUSCH Dedicated</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">betaOffset_RI_Index</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">5 [105, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">5 [68, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi mix, band not seen (47%) and B3 (28%). GP band not seen.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Carrier Aggregation</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Carrier Aggregation (SCell)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dl_Bandwidth_r10</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n75 [201, 56%]<br>n100 [159, 44%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n100 [505, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Higher value is GP n100, mix, B3 (46%) and B41 (34%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Carrier Aggregation</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Carrier Aggregation (SCell)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dl_CarrierFreq_r10</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">426 [201, 56%]<br>40742 [51, 14%]<br>1399 [41, 11%]<br>41138 [35, 10%]<br>40940 [32, 9%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1600 [234, 46%]<br>250 [98, 19%]<br>40340 [72, 14%]<br>40538 [52, 10%]<br>40142 [48, 10%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Different. Robi B1 (100%). GP B3 (100%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Carrier Aggregation</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Carrier Aggregation (SCell)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">phich_Duration</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">normal [360, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">normal [505, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi B1 (56%). GP mix, B3 (46%) and B41 (34%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Carrier Aggregation</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Carrier Aggregation (SCell)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">phich_Resource</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">one [360, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">one [505, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi B1 (56%). GP mix, B3 (46%) and B41 (34%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RACH and PRACH</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RACH Common</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">prach_ConfigIndex</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">6 [304, 80%]<br>3 [53, 14%]<br>5 [22, 6%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">6 [389, 80%]<br>3 [75, 15%]<br>5 [21, 4%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RACH and PRACH</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RACH Common</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">prach_FreqOffset</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">7 [347, 92%]<br>4 [12, 3%]<br>13 [12, 3%]<br>10 [7, 2%]<br>6 [1, 0%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">7 [247, 51%]<br>16 [135, 28%]<br>13 [66, 14%]<br>12 [17, 4%]<br>3 [14, 3%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RACH and PRACH</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RACH Common</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">rootSequenceIndex</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">498 [32, 8%]<br>672 [26, 7%]<br>432 [18, 5%]<br>540 [15, 4%]<br>390 [14, 4%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">18 [42, 9%]<br>576 [35, 7%]<br>180 [27, 6%]<br>12 [26, 5%]<br>390 [25, 5%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Different. Robi mix, B3 (53%) and B1 (47%). GP B1 (50%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ackNackSRS_SimultaneousTransmission</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TRUE [12, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TRUE [86, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Both mostly B41.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">duration</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TRUE [17, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TRUE [123, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi mix, band not seen (35%) and B41 (35%). GP mix, band not seen (40%) and B41 (34%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">freqDomainPosition</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0 [5, 29%]<br>12 [5, 29%]<br>18 [4, 24%]<br>6 [3, 18%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">12 [38, 31%]<br>0 [35, 28%]<br>18 [23, 19%]<br>6 [22, 18%]<br>9 [3, 2%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Different. Robi B8 (60%). GP mix, band not seen (42%) and B41 (34%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">soundingRS_UL_ConfigDedicated</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">release [134, 89%]<br>setup [17, 11%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">setup [123, 55%]<br>release [102, 45%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Different. Robi mix, band not seen (53%) and B3 (30%). GP mix, band not seen (40%) and B41 (34%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">srs_Bandwidth</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">bw2 [17, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">bw2 [123, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi mix, band not seen (35%) and B41 (35%). GP mix, band not seen (40%) and B41 (34%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">srs_BandwidthConfig</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">bw0 [12, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">bw0 [66, 77%]<br>bw3 [20, 23%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Both mostly B41.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">srs_HoppingBandwidth</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">hbw0 [17, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">hbw0 [123, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi mix, band not seen (35%) and B41 (35%). GP mix, band not seen (40%) and B41 (34%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">srs_MaxUpPts</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">true [12, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">true [66, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Both mostly B41.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">srs_SubframeConfig</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sc0 [12, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sc0 [66, 77%]<br>sc3 [20, 23%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Both mostly B41.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">transmissionComb</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0 [11, 65%]<br>1 [6, 35%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1 [65, 53%]<br>0 [58, 47%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Different. Robi mix, band not seen (45%) and B8 (36%). GP mix, band not seen (37%) and B41 (35%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Security</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Security</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">cipheringAlgorithm</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">eea2 [301, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">eea2 [304, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Security</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Security</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">handoverType</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">intraLTE [314, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">intraLTE [362, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Security</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Security</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">integrityProtAlgorithm</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">eia2 [301, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">eia2 [304, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Security</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Security</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">keyChangeIndicator</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE [314, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE [362, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Security</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Security</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">nextHopChainingCount</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0 [89, 28%]<br>2 [57, 18%]<br>3 [41, 13%]<br>4 [33, 11%]<br>6 [29, 9%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">2 [77, 21%]<br>0 [70, 19%]<br>3 [50, 14%]<br>6 [42, 12%]<br>4 [40, 11%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Different. Robi mix, band not seen (57%) and B3 (28%). GP B1 (43%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RRC release</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RRC Release</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">bandIndicator</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dcs1800 [5, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dcs1800 [15, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Both mostly GERAN.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RRC release</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RRC Release</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">redirectedCarrierInfo</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">geran [5, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">geran [2, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi B1 (40%). GP mix, band not seen (50%) and B1 (50%).</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RRC release</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RRC Release</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">releaseCause</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">other [52, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">other [46, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi B3 (40%). GP band not seen.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Others</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Other RRC</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ackNackRepetition</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">release [147, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">release [182, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Robi mix, band not seen (52%) and B3 (27%). GP band not seen.</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Others</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Other RRC</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">soundingRS_UL_ConfigCommon</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">release [367, 97%]<br>setup [12, 3%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">release [399, 82%]<br>setup [86, 18%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Same value. Mix: Robi B3, GP B1.</td>
</tr>
</tbody></table>
</div>

## 5. Band note — which band carries the higher value

| Setting | Higher value | Band of that higher value | Lower value | Band of that lower value |
| --- | --- | --- | --- | --- |
| Serving band | Robi B3 (68% of SIB1) | B3 | GP B1 (54% of SIB1) | B1 |
| s-NonIntraSearch | Robi **54 dB** | **B3 (76%)** | GP 10 dB | B1 (64%) |
| threshServingLow | Robi **12 dB** | **B3 (71%)** | GP 6 dB | B1 (64%) |
| s-IntraSearch | Robi **62 dB** | **B3 (71%)** | GP 58 dB | B1 (55%) |
| t300 | Robi **1000 ms** | **B3 (70%)** | GP 200 ms | B1 (62%) |
| Serving priority | GP **6** | **B1 (64%)** | Robi 5 | B3 (74%) |
| Inter-frequency threshX-High | GP **22 dB** | **B41 (100%)** | Robi 14 dB | B41 (57%) |
| Inter-frequency threshX-Low | Robi **14 dB** | **B41 (57%)** | GP 12 dB | B41 (82%) |
| Event A4 threshold | GP **−116 dBm** | **B1 (39%), then B3 (31%)** | Robi −124 dBm | B3 (51%) |
| Special subframe | Both on B41 | Robi ssp7 is 100% B41 | GP ssp5 is 100% B41 | B41 |

Robi’s higher idle bars (54 dB search, 12 dB serving-low, 1000 ms setup) sit on **B3**. GP’s lower idle bars sit on **B1**. The higher inter-frequency entry bar is GP’s **22 dB threshX-High**, and that value is entirely on **B41**.

## 6. Last note

The comparison is the dominant value in the Bogura drive-test log, with the band of that value. It is not a claim that every cell in the database uses that value.

The higher idle settings are Robi’s, and they are on **B3**. GP’s lower idle settings are on **B1**. The higher inter-frequency entry bar is GP’s 22 dB, on **B41**.

Workbook: `output/L3_REPORT_FOR_BOGRA_v11.xlsx`.

Best regards,  
**Mohammad Selim**  
Data Scientist
