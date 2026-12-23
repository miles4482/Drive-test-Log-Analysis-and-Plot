# Email — L3 Report for Mymensingh

**Subject:** Mymensingh Drive Test — Layer-3 differences, Robi vs GP, with the band of the higher value

---

Dear Sir / Madam,

Please find the Layer-3 comparison between Robi and Grameenphone from the Mymensingh Active Mode data drive test. **251 parameters** were audited. **69** are not the same dominant value.

**Purpose:** find where Robi and GP settings differ. The target is the difference itself.

**Source:** `Layer-3_Mymensingh_Data.zip`  
Robi files: `1.txt`, `2.txt`. GP files: `1_gp.txt`, `2_gp.txt`.  
Robi 10,104 messages. GP 13,830 messages.  
**Report:** `L3_REPORT_FOR_MYMENSINGH_DATA_v3.xlsx`

**Where Robi has scope**

- **Idle search:** Robi `s-NonIntraSearch` is **54 dB**, GP is **10 dB**. Highest gap on **B1 and B3 (44 dB)**.
- **RRC setup timer:** Robi `t300` is **1000 ms**, GP is **200 ms**. Highest gap on **B1 and B3**.
- **RACH power:** Robi `deltaPreambleMsg3` is **0 dB**, GP is **8 dB**, on **B1, B3, and B41**.
- **Serving priority on B41:** Robi **4**, GP **6**.
- **B41 power:** GP uses PB **0**, PA **dB0**, ref **11 dBm**. Robi stays PB **1**, PA **dB_3**, ref **15 dBm**.
- **Connected DRX:** longer on Robi (`onDurationTimer` **psf200** vs GP **psf2**).

## 1. Summary

**Power.** PA, PB, and reference signal power match on the overall dominant value. PA is **dB_3** on both. PB is **1** on both. Reference signal power is **18 dBm** on both. Uplink open-loop power also matches (`p0-NominalPUSCH` −67 dBm). The Power row that differs is RACH `deltaPreambleMsg3`: Robi **0 dB**, GP **8 dB**, on B1, B3, and B41.

<table border="1" cellpadding="6" cellspacing="0" style="border-collapse:collapse;">
<thead>
<tr>
<th></th>
<th colspan="2">Robi</th>
<th colspan="2">GP</th>
<th>Robi</th>
<th>GP</th>
</tr>
<tr>
<th>Band</th>
<th>Pb</th>
<th>Pa</th>
<th>Pb</th>
<th>Pa</th>
<th>Ref Signal</th>
<th>Ref Signal</th>
</tr>
</thead>
<tbody>
<tr>
<td>B1</td>
<td>1</td>
<td>dB_3</td>
<td>1</td>
<td>dB_3</td>
<td>18 dBm</td>
<td>18 dBm</td>
</tr>
<tr>
<td>B3</td>
<td>1</td>
<td>dB_3</td>
<td>1</td>
<td>dB_3</td>
<td>18 dBm</td>
<td>18 dBm</td>
</tr>
<tr>
<td>B41</td>
<td>1</td>
<td>dB_3</td>
<td><strong>0</strong></td>
<td><strong>dB0</strong></td>
<td><strong>15 dBm</strong></td>
<td><strong>11 dBm</strong></td>
</tr>
</tbody>
</table>

On B1 and B3, PA, PB, and reference signal match. The band difference is **B41**: GP uses PB **0**, PA **dB0**, and reference signal **11 dBm**. Robi B41 reference signal is **15 dBm** (79%), with 18 dBm also present. GP B41 reference signal is split: 11 dBm, then 14 dBm and 16 dBm.

**Idle mode.** This is the main policy gap. Robi `s-NonIntraSearch` is **54 dB** and GP is **10 dB**. Robi `t300` is **1000 ms** and GP dominant `t300` is **200 ms**. Robi keeps measuring other layers until serving coverage is strong. GP leaves that search much earlier. The higher Robi idle values are on **B3**. The lower GP idle values are on **B1**. Robi’s camped band is mostly B3 (40% of SIB1). GP’s camped band is mostly B1 (45% of SIB1). On B41, GP `t300` matches Robi at 1000 ms.

**Mobility.** The most common A3 offset is **−15 dB** on both (Robi 34%, GP 43%). **1 dB** is the next value on both. Event A4 differs: Robi dominant A4 is **−124 dBm**, on B41 and B3. GP dominant A4 is **−116 dBm**, split, with many samples not tagged to a band.

**Frame structure.** Both are TDD **sa2** on **B41**. Special subframe is **ssp7** on both. GP also has ssp5 on 20% of B41 SIB samples. The frame row that differs is TDD ACK/NACK: Robi **bundling**, GP **multiplexing**.

**MIMO & TX.** Antenna ports match on the overall dominant value. Both are mostly **2Tx**. Codebook is **n4TxAntenna_tm4** on both. Max MIMO layers are **fourLayers** on both. Transmission mode is **tm4** on both. The band with the highest antenna difference is **B41**: GP is mostly **4Tx** and `transmissionMode_r10` **tm2**. CQI and RI beta offsets match.

<table border="1" cellpadding="6" cellspacing="0" style="border-collapse:collapse;">
<thead>
<tr>
<th>Parameter</th>
<th>Robi</th>
<th>GP</th>
</tr>
</thead>
<tbody>
<tr>
<td>antennaPortsCount</td>
<td>an2 [111, 55%]<br>an4 [80, 39%]<br>an1 [12, 6%]</td>
<td>an2 [131, 57%]<br>an4 [98, 43%]</td>
</tr>
<tr>
<td>codebookSubsetRestriction</td>
<td>n4TxAntenna_tm4 [44, 61%]<br>n2TxAntenna_tm4 [25, 35%]<br>n2TxAntenna_tm3 [3, 4%]</td>
<td>n4TxAntenna_tm4 [53, 61%]<br>n2TxAntenna_tm4 [24, 28%]<br>n2TxAntenna_tm3 [8, 9%]</td>
</tr>
<tr>
<td>maxLayersMIMO_r10</td>
<td>fourLayers [43, 100%]</td>
<td>fourLayers [146, 100%]</td>
</tr>
<tr>
<td>transmissionMode</td>
<td>tm4 [69, 63%]<br>tm2 [32, 29%]<br>tm7 [5, 5%]<br>tm3 [3, 3%]<br>tm1 [1, 1%]</td>
<td>tm4 [77, 42%]<br>tm7 [44, 24%]<br>tm2 [42, 23%]<br>tm3 [10, 5%]<br>tm8_v920 [9, 5%]</td>
</tr>
<tr>
<td>transmissionMode_r10</td>
<td>tm4 [182, 88%]<br>tm1 [12, 6%]<br>tm2 [10, 5%]<br>tm3 [2, 1%]</td>
<td>tm4 [188, 66%]<br>tm2 [63, 22%]<br>tm3 [32, 11%]</td>
</tr>
</tbody>
</table>

**Other sections.** DRX is longer on Robi (`onDurationTimer` **psf200** vs GP **psf2**). Security algorithms match (**eea2 / eia2**). q-RxLevMin is **−128 dBm** on both. Paging is **rf128** on both.

## 2. Section table

Order: Power, then Idle, Mobility, Frame, then the other sections.

| Section | Parameters | Different | Robi only | GP only | Same |
| --- | ---: | ---: | ---: | ---: | ---: |
| Power | 28 | 1 | 0 | 0 | 27 |
| Idle mode | 78 | 18 | 14 | 1 | 45 |
| Mobility | 74 | 19 | 6 | 1 | 48 |
| Frame structure | 9 | 1 | 0 | 0 | 8 |
| Connected DRX | 6 | 2 | 0 | 0 | 4 |
| MAC | 5 | 0 | 0 | 0 | 5 |
| Scheduling request | 2 | 0 | 0 | 0 | 2 |
| Logical channel | 4 | 0 | 0 | 0 | 4 |
| RLC and PDCP | 9 | 0 | 0 | 0 | 9 |
| MIMO & TX | 9 | 0 | 0 | 0 | 9 |
| Carrier Aggregation | 4 | 1 | 0 | 0 | 3 |
| RACH and PRACH | 3 | 2 | 0 | 0 | 1 |
| SRS | 10 | 0 | 0 | 0 | 10 |
| Security | 5 | 1 | 0 | 0 | 4 |
| RRC release | 3 | 0 | 0 | 2 | 1 |
| Others | 2 | 0 | 0 | 0 | 2 |

## 3. Major differences

Band columns show where the dominant value sits. The last column marks the band with the largest Robi–GP gap.

| Parameter | Robi | Robi band | GP | GP band | Highest difference |
| --- | --- | --- | --- | --- | --- |
| s-NonIntraSearch | 54 dB | B3 (54%) | 10 dB | B1 (62%) | **B1 and B3, 44 dB** |
| threshServingLow | 12 dB | B3 (43%) | 6 dB | B1 (62%) | **B1, B3, and B41, 6 dB** |
| s-IntraSearch | 62 dB | B3 (44%) | 58 dB | B1 (44%) | **B1, B3, and B41, 4 dB** |
| t300 | 1000 ms | B1 (42%) | 200 ms | B1 (57%) | **B1 and B3, 800 ms** |
| Serving priority | 5 | B1 (52%) | 6 | B1 (44%) | **B41, 4 vs 6** |
| Inter-frequency threshX-High | 14 dB | B41 (59%) | 22 dB | B41 (91%) | **B41, 8 dB** |
| Inter-frequency threshX-Low | 14 dB | B41 (60%) | 22 dB | B41 (45%) | **B1 and B3, 8 dB** |
| Event A4 RSRP | −124 dBm | B41 (43%), B3 (43%) | −116 dBm | B3 (29%) | **B1 and B3, 8 dB** |
| deltaPreambleMsg3 | 0 dB | B1 (42%) | 8 dB | B1 (41%) | **B1, B3, and B41, 8 dB** |
| TDD ACK/NACK | bundling | dedicated | multiplexing | dedicated | **dedicated** |
| Antenna ports | 2Tx | B3 (42%) | 2Tx | B3 (47%) | **B41, 2Tx vs 4Tx** |

On inter-frequency threshX-Low, the overall dominant GP value is 22 dB. The larger band gap is 8 dB on B1 and B3, where GP uses 22 dB and Robi uses 14 dB. On B41, GP threshX-Low is 12 dB. On t300, B41 matches at 1000 ms. On serving priority, B1 and B3 are 5 vs 6; B41 is Robi 4 vs GP 6. On B41 idle search, Robi `s-NonIntraSearch` is 14 dB and GP is 22 dB.

## 4. Section comparison

Every section, with every value line from the comparison sheet.

<div style="font-size:10px; line-height:1.25;">
<table style="font-size:10px; border-collapse:collapse; width:100%;">
<thead><tr>
<th style="border:1px solid #ccc; padding:2px 4px; text-align:left; font-size:10px;">Section</th>
<th style="border:1px solid #ccc; padding:2px 4px; text-align:left; font-size:10px;">Group</th>
<th style="border:1px solid #ccc; padding:2px 4px; text-align:left; font-size:10px;">Parameter</th>
<th style="border:1px solid #ccc; padding:2px 4px; text-align:left; font-size:10px;">Robi value</th>
<th style="border:1px solid #ccc; padding:2px 4px; text-align:left; font-size:10px;">GP value</th>
</tr></thead>
<tbody>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PDSCH / RS Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">p_a</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dB_3  [199, 86%]<br>dB0  [23, 10%]<br>dB_1dot77  [9, 4%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dB_3  [164, 58%]<br>dB0  [118, 42%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PDSCH / RS Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">p_b</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1  [320, 82%]<br>2  [35, 9%]<br>0  [34, 9%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1  [334, 63%]<br>0  [192, 37%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PDSCH / RS Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">referenceSignalPower</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">18 dBm  [301, 77%]<br>15 dBm  [78, 20%]<br>16 dBm  [7, 2%]<br>17 dBm  [3, 1%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">18 dBm  [334, 63%]<br>11 dBm  [66, 13%]<br>14 dBm  [46, 9%]<br>16 dBm  [40, 8%]<br>15 dBm  [31, 6%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PDSCH / RS Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">nomPDSCH_RS_EPRE_Offset</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0 → 0 dB  [344, 72%]<br>-1 → -1 dB  [54, 11%]<br>5 → 5 dB  [26, 5%]<br>1 → 1 dB  [23, 5%]<br>3 → 3 dB  [9, 2%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0 → 0 dB  [278, 43%]<br>1 → 1 dB  [147, 23%]<br>3 → 3 dB  [63, 10%]<br>2 → 2 dB  [58, 9%]<br>-1 → -1 dB  [41, 6%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PDSCH / RS Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">nomPDSCH_RS_EPRE_Offset_r10</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0  [141, 61%]<br>-1  [17, 7%]<br>5  [17, 7%]<br>3  [15, 6%]<br>6  [12, 5%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0  [177, 44%]<br>-1  [57, 14%]<br>2  [57, 14%]<br>1  [32, 8%]<br>3  [30, 7%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PHR</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dl_PathlossChange</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dB1  [89, 75%]<br>dB3  [30, 25%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dB1  [178, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PHR</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">periodicPHR_Timer</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf100  [89, 75%]<br>sf1000  [30, 25%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf100  [178, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PHR</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">prohibitPHR_Timer</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf100  [119, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf100  [178, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RACH Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaPreambleMsg3</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0 → 0 dB  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">4 → 8 dB  [263, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RACH Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">messagePowerOffsetGroupB</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dB10  [188, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dB10  [292, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RACH Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">powerRampingStep</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dB2  [188, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dB2  [292, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RACH Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">preambleInitialReceivedTargetPower</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dBm_104  [188, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dBm_104  [292, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TPC (group)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">tpc_PDCCH_ConfigPUCCH</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">release  [10, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">release  [10, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TPC (group)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">tpc_PDCCH_ConfigPUSCH</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">release  [10, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">release  [10, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UL Power Control</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">accumulationEnabled</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TRUE  [128, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TRUE  [105, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UL Power Control</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">alpha</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">al07  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">al07  [222, 84%]<br>al08  [41, 16%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UL Power Control</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaF_PUCCH_Format1</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaF0  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaF0  [263, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UL Power Control</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaF_PUCCH_Format1b</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaF3  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaF3  [263, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UL Power Control</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaF_PUCCH_Format2</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaF1  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaF1  [263, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UL Power Control</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaF_PUCCH_Format2a</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaF2  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaF2  [263, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UL Power Control</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaF_PUCCH_Format2b</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaF2  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaF2  [263, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UL Power Control</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaMCS_Enabled</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">en0  [128, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">en0  [105, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UL Power Control</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">filterCoefficient</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">fc6  [129, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">fc6  [105, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UL Power Control</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">p0_NominalPUCCH</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">-115 dBm  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">-115 dBm  [263, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UL Power Control</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">p0_NominalPUSCH</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">-67 dBm  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">-67 dBm  [261, 99%]<br>-87 dBm  [2, 1%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UL Power Control</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">p0_UE_PUCCH</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0 dBm  [128, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0 dBm  [105, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UL Power Control</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">p0_UE_PUSCH</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0 dBm  [128, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0 dBm  [105, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Power</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UL Power Control</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">pSRS_Offset</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">5  [47, 37%]<br>0  [19, 15%]<br>2  [8, 6%]<br>4  [6, 5%]<br>6  [6, 5%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">5  [49, 47%]<br>0  [11, 10%]<br>1  [9, 9%]<br>15  [6, 6%]<br>10  [5, 5%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Cell Individual Offset</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">cellIndividualOffset</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dB0  [216, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dB0  [495, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Event A1</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">threshold_RSRP</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">22 → -118 dBm  [83, 29%]<br>24 → -116 dBm  [83, 29%]<br>55 → -85 dBm  [56, 20%]<br>0 → -140 dBm  [53, 19%]<br>45 → -95 dBm  [6, 2%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0 → -140 dBm  [191, 28%]<br>55 → -85 dBm  [133, 20%]<br>21 → -119 dBm  [95, 14%]<br>24 → -116 dBm  [88, 13%]<br>27 → -113 dBm  [52, 8%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Event A2</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">threshold_RSRP</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">15 → -125 dBm  [200, 43%]<br>22 → -118 dBm  [137, 30%]<br>20 → -120 dBm  [84, 18%]<br>19 → -121 dBm  [19, 4%]<br>24 → -116 dBm  [15, 3%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">21 → -119 dBm  [233, 31%]<br>16 → -124 dBm  [128, 17%]<br>23 → -117 dBm  [120, 16%]<br>17 → -123 dBm  [95, 13%]<br>53 → -87 dBm  [51, 7%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Event A3 (HO)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">a3_Offset</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">-30 → -15 dB  [88, 34%]<br>2 → 1 dB  [82, 32%]<br>-20 → -10 dB  [63, 24%]<br>-13 → -6.5 dB  [19, 7%]<br>6 → 3 dB  [6, 2%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">-30 → -15 dB  [272, 43%]<br>2 → 1 dB  [175, 28%]<br>-20 → -10 dB  [166, 26%]<br>-13 → -6.5 dB  [11, 2%]<br>10 → 5 dB  [5, 1%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Event A3 (HO)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">reportOnLeave</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE  [145, 56%]<br>TRUE  [113, 44%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE  [382, 61%]<br>TRUE  [247, 39%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Event A4</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">threshold_RSRP</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">16 → -124 dBm  [58, 84%]<br>6 → -134 dBm  [6, 9%]<br>0 → -140 dBm  [3, 4%]<br>13 → -127 dBm  [2, 3%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">24 → -116 dBm  [63, 53%]<br>28 → -112 dBm  [48, 40%]<br>26 → -114 dBm  [6, 5%]<br>0 → -140 dBm  [1, 1%]<br>29 → -111 dBm  [1, 1%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Event A5</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">threshold_RSRP</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">97 → -43 dBm  [54, 50%]<br>6 → -134 dBm  [28, 26%]<br>0 → -140 dBm  [21, 19%]<br>24 → -116 dBm  [2, 2%]<br>26 → -114 dBm  [2, 2%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">97 → -43 dBm  [186, 49%]<br>0 → -140 dBm  [143, 38%]<br>24 → -116 dBm  [25, 7%]<br>4 → -136 dBm  [21, 6%]<br>31 → -109 dBm  [4, 1%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Event A6 (SCell)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">a6_Offset_r10</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">2 → 1 dB  [200, 87%]<br>-20 → -10 dB  [15, 6%]<br>-30 → -15 dB  [11, 5%]<br>-12 → -6 dB  [5, 2%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">2 → 1 dB  [208, 63%]<br>-30 → -15 dB  [123, 37%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Event A6 (SCell)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">a6_ReportOnLeave_r10</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE  [211, 91%]<br>TRUE  [20, 9%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE  [331, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Event B2 (IRAT)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">b2_Threshold1</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">threshold_RSRP  [1, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Event B2 (IRAT)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">b2_Threshold2</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">b2_Threshold2GERAN  [1, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Event B2 (IRAT)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">threshold_RSRP</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">22 → -118 dBm  [1, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ackNackSRS_SimultaneousTransmission</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TRUE  [1, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TRUE  [21, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">antennaPortsCount</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">an4  [15, 50%]<br>an2  [14, 47%]<br>an1  [1, 3%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">an2  [28, 52%]<br>an4  [26, 48%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">bandIndicator</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dcs1800  [16, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">carrierFreq</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">426  [5, 15%]<br>41138  [5, 15%]<br>40940  [5, 15%]<br>40742  [5, 15%]<br>1399  [5, 15%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1600  [8, 20%]<br>250  [8, 20%]<br>9360  [8, 20%]<br>40538  [5, 12%]<br>40142  [5, 12%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaPUCCH_Shift</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ds1  [75, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ds1  [155, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dl_CarrierFreq</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1399  [45, 41%]<br>426  [40, 37%]<br>40940  [12, 11%]<br>40742  [10, 9%]<br>41336  [2, 2%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">250  [88, 45%]<br>1600  [49, 25%]<br>40142  [18, 9%]<br>40340  [14, 7%]<br>40538  [13, 7%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">enable64QAM</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TRUE  [109, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TRUE  [197, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">enable64QAM_v1270</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">true  [109, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">true  [177, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">groupHoppingEnabled</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE  [109, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE  [197, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">highSpeedFlag</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE  [82, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE  [163, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">hoppingMode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">interSubFrame  [109, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">interSubFrame  [197, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">mac_ContentionResolutionTimer</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf64  [25, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf64  [49, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">maxHARQ_Msg3Tx</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">8  [14, 56%]<br>5  [11, 44%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">5  [25, 51%]<br>8  [24, 49%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">messageSizeGroupA</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">b56  [19, 76%]<br>b256  [6, 24%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">b56  [49, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n_SB</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">4  [109, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">4  [197, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">numberOfRA_Preambles</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n52  [25, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n52  [49, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">prach_ConfigIndex</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">3  [30, 37%]<br>6  [30, 37%]<br>5  [22, 27%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">6  [112, 69%]<br>3  [48, 29%]<br>5  [3, 2%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">prach_FreqOffset</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">7  [66, 80%]<br>13  [12, 15%]<br>6  [4, 5%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">7  [74, 45%]<br>13  [43, 26%]<br>16  [25, 15%]<br>12  [15, 9%]<br>11  [3, 2%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">preambleTransMax</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n10  [25, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n10  [49, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">pusch_HoppingOffset</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0  [109, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">22  [139, 71%]<br>0  [58, 29%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ra_ResponseWindowSize</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf10  [25, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf10  [49, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">rootSequenceIndex</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">252  [5, 5%]<br>546  [5, 5%]<br>408  [5, 5%]<br>18  [5, 5%]<br>102  [5, 5%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">192  [13, 7%]<br>654  [12, 6%]<br>438  [9, 5%]<br>372  [9, 5%]<br>552  [7, 4%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sequenceHoppingEnabled</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE  [109, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE  [197, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sizeOfRA_PreamblesGroupA</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n28  [25, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n28  [49, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">soundingRS_UL_ConfigCommon</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">release  [2, 67%]<br>setup  [1, 33%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">setup  [21, 51%]<br>release  [20, 49%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">srs_BandwidthConfig</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">bw0  [1, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">bw0  [21, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">srs_MaxUpPts</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">true  [1, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">true  [21, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">srs_SubframeConfig</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sc0  [1, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sc0  [21, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">t304</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms500  [109, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms500  [197, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">targetPhysCellId</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">237  [5, 5%]<br>340  [5, 5%]<br>301  [5, 5%]<br>299  [4, 4%]<br>133  [4, 4%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">118  [12, 6%]<br>406  [10, 5%]<br>356  [9, 5%]<br>347  [8, 4%]<br>349  [7, 4%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ul_CarrierFreq</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">19399  [45, 53%]<br>18426  [40, 47%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">18250  [88, 63%]<br>19600  [49, 35%]<br>27360  [2, 1%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">HO Control (mobilityControlInfo)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">zeroCorrelationZoneConfig</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">10  [81, 99%]<br>11  [1, 1%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">11  [163, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Meas Gap</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">gapOffset</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">gp1  [124, 76%]<br>gp0  [40, 24%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">gp0  [270, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Meas Gap</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">gp0</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">3  [9, 22%]<br>11  [5, 12%]<br>7  [4, 10%]<br>0  [3, 8%]<br>18  [2, 5%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">38  [23, 9%]<br>28  [21, 8%]<br>8  [21, 8%]<br>18  [17, 6%]<br>3  [17, 6%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Meas Gap</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">gp1</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">12  [15, 12%]<br>0  [14, 11%]<br>4  [9, 7%]<br>8  [9, 7%]<br>2  [8, 6%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Meas Gap</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">measGapConfig</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">setup  [164, 58%]<br>release  [117, 42%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">setup  [270, 59%]<br>release  [188, 41%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Meas Object</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">allowedMeasBandwidth</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">mbw100  [348, 51%]<br>mbw75  [143, 21%]<br>mbw50  [97, 14%]<br>mbw25  [53, 8%]<br>mbw15  [36, 5%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">mbw100  [1453, 90%]<br>mbw75  [110, 7%]<br>mbw50  [58, 4%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Meas Object</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">bandIndicator</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dcs1800  [1, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Meas Object</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">carrierFreq</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1399  [214, 32%]<br>426  [209, 31%]<br>41138  [95, 14%]<br>40940  [79, 12%]<br>40742  [58, 9%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">250  [362, 22%]<br>1600  [355, 22%]<br>40538  [254, 16%]<br>40142  [254, 16%]<br>40340  [245, 15%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Meas Object</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">measCycleSCell_r10</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf320  [350, 82%]<br>sf640  [77, 18%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf640  [5, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Meas Object</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">offsetFreq</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dB0  [677, 100%]<br>0  [1, 0%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dB0  [981, 61%]<br>dB_6  [448, 28%]<br>dB_4  [184, 11%]<br>dB_12  [8, 0%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Meas Object</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">presenceAntennaPort1</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE  [677, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE  [1621, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Measurement / Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">altCQI_Table_r12</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">allSubframes  [77, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">allSubframes  [174, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Measurement / Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">cqi_FormatIndicatorPeriodic</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">widebandCQI  [22, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">widebandCQI  [13, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Measurement / Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">cqi_FormatIndicatorPeriodic_r10</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">widebandCQI_r10  [356, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">widebandCQI_r10  [614, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Measurement / Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">cqi_ReportModeAperiodic</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">rm31  [23, 92%]<br>rm30  [2, 8%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">rm31  [7, 54%]<br>rm30  [6, 46%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Measurement / Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">cqi_ReportModeAperiodic_r10</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">rm31  [569, 83%]<br>rm30  [117, 17%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">rm31  [768, 74%]<br>rm30  [264, 26%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Measurement / Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">hysteresis</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">2 → 1 dB  [995, 73%]<br>5 → 2.5 dB  [134, 10%]<br>1 → 0.5 dB  [115, 8%]<br>4 → 2 dB  [112, 8%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">2 → 1 dB  [2163, 80%]<br>1 → 0.5 dB  [345, 13%]<br>4 → 2 dB  [182, 7%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Measurement / Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">maxReportCells</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1  [783, 51%]<br>4  [429, 28%]<br>8  [192, 12%]<br>6  [133, 9%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1  [1422, 49%]<br>4  [938, 32%]<br>8  [333, 11%]<br>6  [222, 8%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Measurement / Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">purpose</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">reportStrongestCells  [141, 78%]<br>reportCGI  [40, 22%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">reportStrongestCells  [224, 100%]<br>reportCGI  [1, 0%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Measurement / Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">reportAmount</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">r1  [831, 54%]<br>infinity  [354, 23%]<br>r8  [210, 14%]<br>r16  [133, 9%]<br>r4  [9, 1%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">r1  [1495, 51%]<br>infinity  [865, 30%]<br>r8  [331, 11%]<br>r16  [222, 8%]<br>r4  [2, 0%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Measurement / Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">reportInterval</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms5120  [631, 41%]<br>ms480  [429, 28%]<br>ms10240  [246, 16%]<br>ms240  [127, 8%]<br>ms2048  [64, 4%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms5120  [875, 30%]<br>ms480  [728, 25%]<br>ms10240  [698, 24%]<br>ms240  [440, 15%]<br>ms2048  [173, 6%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Measurement / Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">reportQuantity</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">both  [787, 51%]<br>sameAsTriggerQuantity  [749, 49%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">both  [1656, 57%]<br>sameAsTriggerQuantity  [1259, 43%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Measurement / Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">si_RequestForHO_r9</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">setup  [1, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Measurement / Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">simultaneousAckNackAndCQI</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE  [213, 56%]<br>TRUE  [165, 44%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TRUE  [344, 55%]<br>FALSE  [283, 45%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Measurement / Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">timeToTrigger</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms640  [1012, 75%]<br>ms160  [128, 9%]<br>ms320  [125, 9%]<br>ms1024  [48, 4%]<br>ms480  [33, 2%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms640  [1897, 71%]<br>ms160  [395, 15%]<br>ms320  [197, 7%]<br>ms480  [106, 4%]<br>ms1024  [94, 3%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Measurement / Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">triggerQuantity</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">rsrp  [1536, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">rsrp  [2915, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Quantity Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">filterCoefficientRSRP</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">fc6  [118, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">fc6  [199, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Quantity Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">filterCoefficientRSRQ</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">fc6  [118, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">fc6  [199, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Report Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">reportAddNeighMeas_r10</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">setup  [96, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">setup  [671, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Report Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">triggerType</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">event  [1356, 88%]<br>periodical  [181, 12%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">event  [2690, 92%]<br>periodical  [225, 8%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Mobility</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">s-Measure</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">s_Measure</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0 → disabled (always measure)  [84, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0 → disabled (always measure)  [136, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">IRAT GERAN Reselection</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">bandIndicator</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dcs1800  [38, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dcs1800  [784, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">IRAT GERAN Reselection</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">cellReselectionPriority</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1  [38, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">3  [784, 98%]<br>4  [13, 2%]<br>5  [3, 0%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">IRAT GERAN Reselection</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">q_RxLevMin</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0 → -115 dBm  [36, 95%]<br>6 → -103 dBm  [2, 5%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0 → -115 dBm  [784, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">IRAT GERAN Reselection</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">startingARFCN</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">52  [22, 56%]<br>51  [17, 44%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">662  [198, 25%]<br>746  [196, 24%]<br>90  [196, 24%]<br>89  [193, 24%]<br>759  [10, 1%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">IRAT GERAN Reselection</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">t_ReselectionGERAN</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1  [36, 95%]<br>2  [2, 5%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1  [196, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">IRAT GERAN Reselection</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">threshX_High</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">7 → 14 dB  [38, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">6 → 12 dB  [784, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">IRAT GERAN Reselection</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">threshX_Low</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">7 → 14 dB  [36, 95%]<br>2 → 4 dB  [2, 5%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1 → 2 dB  [775, 99%]<br>7 → 14 dB  [9, 1%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">IRAT UTRA Reselection</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">carrierFreq</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">10788  [8, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">IRAT UTRA Reselection</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">cellReselectionPriority</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">6  [14, 34%]<br>2  [8, 20%]<br>5  [8, 20%]<br>7  [5, 12%]<br>4  [5, 12%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">6  [20, 50%]<br>7  [13, 32%]<br>5  [7, 18%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">IRAT UTRA Reselection</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">q_RxLevMin</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">-58 → -116 dBm  [8, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">IRAT UTRA Reselection</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf_High</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">oDot75  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">oDot75  [243, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">IRAT UTRA Reselection</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf_Medium</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">lDot0  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">lDot0  [243, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">IRAT UTRA Reselection</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">t_ReselectionUTRA</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1  [8, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">IRAT UTRA Reselection</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">threshX_High</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">5 → 10 dB  [8, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">IRAT UTRA Reselection</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">threshX_Low</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">6 → 12 dB  [8, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle / SIB Common</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">additionalSpectrumEmission</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1  [34, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1  [70, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle / SIB Common</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">allowedMeasBandwidth</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">mbw25  [27, 45%]<br>mbw75  [26, 43%]<br>mbw100  [6, 10%]<br>mbw50  [1, 2%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">mbw100  [81, 93%]<br>mbw50  [6, 7%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle / SIB Common</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">freqBandIndicator</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">3  [79, 40%]<br>1  [65, 33%]<br>41  [52, 26%]<br>8  [1, 1%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1  [131, 45%]<br>41  [79, 27%]<br>3  [76, 26%]<br>28  [3, 1%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle / SIB Common</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">presenceAntennaPort1</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE  [243, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle Redirect / Priority (t320)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">t320</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">min10  [5, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">min10  [8, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">allowedMeasBandwidth</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">mbw100  [651, 57%]<br>mbw25  [332, 29%]<br>mbw15  [65, 6%]<br>mbw75  [49, 4%]<br>mbw50  [41, 4%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">mbw100  [746, 68%]<br>mbw50  [255, 23%]<br>mbw75  [81, 7%]<br>mbw15  [11, 1%]<br>mbw25  [4, 0%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">allowedMeasBandwidth_r12</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">mbw100  [35, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">cellReselectionPriority</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">6  [553, 60%]<br>5  [191, 21%]<br>3  [166, 18%]<br>7  [5, 1%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">6  [633, 74%]<br>5  [225, 26%]<br>4  [2, 0%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">cellReselectionPriority_r12</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">6  [35, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dl_CarrierFreq</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">3690  [163, 14%]<br>3525  [161, 14%]<br>41138  [147, 13%]<br>41336  [145, 13%]<br>40742  [141, 12%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">9360  [225, 21%]<br>1600  [157, 14%]<br>40538  [149, 14%]<br>40340  [148, 13%]<br>40142  [146, 13%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dl_CarrierFreq_r12</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">41138  [16, 46%]<br>40742  [9, 26%]<br>40940  [8, 23%]<br>41336  [2, 6%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">presenceAntennaPort1</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE  [1138, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE  [1097, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">presenceAntennaPort1_r12</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE  [35, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">q_RxLevMin</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">-64 → -128 dBm  [993, 87%]<br>-60 → -120 dBm  [145, 13%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">-64 → -128 dBm  [1097, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">q_RxLevMin_r12</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">-64  [35, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">reducedMeasPerformance_r12</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">true  [35, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">t_ReselectionEUTRA</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1  [1138, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1  [1097, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">t_ReselectionEUTRA_r12</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1  [35, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">threshX_High</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">7 → 14 dB  [820, 72%]<br>11 → 22 dB  [213, 19%]<br>9 → 18 dB  [81, 7%]<br>2 → 4 dB  [24, 2%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">11 → 22 dB  [521, 47%]<br>8 → 16 dB  [344, 31%]<br>5 → 10 dB  [179, 16%]<br>7 → 14 dB  [39, 4%]<br>9 → 18 dB  [14, 1%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">threshX_High_r12</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">7  [35, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">threshX_Low</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">7 → 14 dB  [801, 70%]<br>11 → 22 dB  [192, 17%]<br>2 → 4 dB  [145, 13%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">11 → 22 dB  [420, 38%]<br>6 → 12 dB  [355, 32%]<br>3 → 6 dB  [219, 20%]<br>7 → 14 dB  [101, 9%]<br>14 → 28 dB  [2, 0%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Inter-freq Reselection (SIB5)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">threshX_Low_r12</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">7  [35, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Intra-freq / Serving Reselection (SIB1/SIB3)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">cellBarred</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">notBarred  [197, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">notBarred  [289, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Intra-freq / Serving Reselection (SIB1/SIB3)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">cellReselectionPriority</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">5  [132, 81%]<br>4  [29, 18%]<br>6  [2, 1%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">6  [241, 99%]<br>5  [2, 1%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Intra-freq / Serving Reselection (SIB1/SIB3)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">intraFreqReselection</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">allowed  [197, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">allowed  [289, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Intra-freq / Serving Reselection (SIB1/SIB3)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">q_Hyst</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dB4  [112, 69%]<br>dB6  [51, 31%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dB4  [243, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Intra-freq / Serving Reselection (SIB1/SIB3)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">q_QualMin_r9</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">-18  [11, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Intra-freq / Serving Reselection (SIB1/SIB3)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">q_RxLevMin</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">-64 → -128 dBm  [327, 91%]<br>-60 → -120 dBm  [33, 9%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">-64 → -128 dBm  [532, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Intra-freq / Serving Reselection (SIB1/SIB3)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">s_IntraSearch</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">31 → 62 dB  [142, 87%]<br>22 → 44 dB  [21, 13%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">29 → 58 dB  [243, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Intra-freq / Serving Reselection (SIB1/SIB3)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">s_NonIntraSearch</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">27 → 54 dB  [114, 70%]<br>7 → 14 dB  [31, 19%]<br>22 → 44 dB  [18, 11%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">5 → 10 dB  [150, 62%]<br>11 → 22 dB  [59, 24%]<br>7 → 14 dB  [32, 13%]<br>4 → 8 dB  [2, 1%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Intra-freq / Serving Reselection (SIB1/SIB3)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">t_ReselectionEUTRA</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1  [243, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Intra-freq / Serving Reselection (SIB1/SIB3)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">threshServingLow</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">6 → 12 dB  [143, 88%]<br>1 → 2 dB  [18, 11%]<br>7 → 14 dB  [2, 1%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">3 → 6 dB  [150, 62%]<br>9 → 18 dB  [59, 24%]<br>5 → 10 dB  [32, 13%]<br>2 → 4 dB  [2, 1%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PRACH / RACH Common (SIB2)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">highSpeedFlag</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE  [243, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PRACH / RACH Common (SIB2)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">mac_ContentionResolutionTimer</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf64  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf64  [243, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PRACH / RACH Common (SIB2)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">maxHARQ_Msg3Tx</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">5  [131, 80%]<br>8  [32, 20%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">8  [176, 72%]<br>5  [67, 28%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PRACH / RACH Common (SIB2)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">messageSizeGroupA</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">b56  [142, 87%]<br>b256  [21, 13%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">b56  [243, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PRACH / RACH Common (SIB2)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">numberOfRA_Preambles</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n52  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n52  [243, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PRACH / RACH Common (SIB2)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">preambleTransMax</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n10  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n10  [243, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PRACH / RACH Common (SIB2)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ra_ResponseWindowSize</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf10  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf10  [243, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PRACH / RACH Common (SIB2)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sizeOfRA_PreamblesGroupA</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n28  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n28  [243, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PRACH / RACH Common (SIB2)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">zeroCorrelationZoneConfig</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">10  [162, 99%]<br>11  [1, 1%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">11  [243, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Paging / SI Scheduling</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">defaultPagingCycle</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">rf128  [132, 81%]<br>rf64  [31, 19%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">rf128  [243, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Paging / SI Scheduling</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">modificationPeriodCoeff</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n2  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n2  [243, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Paging / SI Scheduling</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">nB</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">oneT  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">oneT  [243, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Paging / SI Scheduling</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">si_Periodicity</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">rf16  [197, 43%]<br>rf32  [197, 43%]<br>rf64  [64, 14%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">rf16  [289, 35%]<br>rf32  [289, 35%]<br>rf64  [249, 30%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Paging / SI Scheduling</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">si_WindowLength</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms40  [197, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms40  [289, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SIB2 Common Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">additionalSpectrumEmission</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1  [243, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SIB2 Common Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">deltaPUCCH_Shift</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ds1  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ds1  [243, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SIB2 Common Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">enable64QAM</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TRUE  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TRUE  [243, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SIB2 Common Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">enable64QAM_v1270</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">true  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">true  [217, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SIB2 Common Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">groupHoppingEnabled</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE  [243, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SIB2 Common Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">hoppingMode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">interSubFrame  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">interSubFrame  [243, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SIB2 Common Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n_SB</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">4  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">4  [243, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SIB2 Common Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">pusch_HoppingOffset</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">22  [180, 74%]<br>0  [63, 26%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SIB2 Common Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sequenceHoppingEnabled</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE  [243, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SIB2 Common Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">timeAlignmentTimerCommon</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">infinity  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">infinity  [243, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SIB2 Common Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ul_Bandwidth</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n75  [72, 53%]<br>n100  [64, 47%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n100  [178, 98%]<br>n50  [3, 2%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UE Timers &amp; Constants (SIB2)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n310</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n10  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n10  [243, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UE Timers &amp; Constants (SIB2)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n311</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n1  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n1  [243, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UE Timers &amp; Constants (SIB2)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">t300</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms1000  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms200  [171, 70%]<br>ms1000  [72, 30%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UE Timers &amp; Constants (SIB2)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">t301</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms200  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms200  [243, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UE Timers &amp; Constants (SIB2)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">t310</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms1000  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms1000  [243, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Idle mode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">UE Timers &amp; Constants (SIB2)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">t311</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms10000  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms10000  [243, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Frame structure</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Cyclic prefix — SIB</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ul_CyclicPrefixLength</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">len1  [163, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">len1  [243, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Frame structure</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Cyclic prefix — handover</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ul_CyclicPrefixLength</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">len1  [109, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">len1  [197, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Frame structure</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Special subframe — SCell</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">specialSubframePatterns</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ssp7  [64, 98%]<br>ssp5  [1, 2%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ssp7  [77, 81%]<br>ssp5  [18, 19%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Frame structure</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Special subframe — SIB</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">specialSubframePatterns</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ssp7  [52, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ssp7  [63, 80%]<br>ssp5  [16, 20%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Frame structure</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Special subframe — handover</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">specialSubframePatterns</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ssp7  [24, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ssp7  [48, 83%]<br>ssp5  [10, 17%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Frame structure</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TDD ACK/NACK — dedicated</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">tdd_AckNackFeedbackMode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">bundling  [12, 80%]<br>multiplexing  [3, 20%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">multiplexing  [25, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Frame structure</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TDD UL/DL configuration — SCell</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">subframeAssignment</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sa2  [65, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sa2  [95, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Frame structure</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TDD UL/DL configuration — SIB</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">subframeAssignment</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sa2  [52, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sa2  [79, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Frame structure</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TDD UL/DL configuration — handover</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">subframeAssignment</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sa2  [24, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sa2  [58, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Connected DRX</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Connected DRX</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">drxShortCycleTimer</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1  [30, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1  [183, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Connected DRX</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Connected DRX</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">drx_InactivityTimer</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">psf200  [34, 47%]<br>psf80  [30, 41%]<br>psf100  [5, 7%]<br>psf5  [4, 5%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">psf80  [183, 99%]<br>psf200  [1, 1%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Connected DRX</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Connected DRX</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">drx_RetransmissionTimer</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">psf8  [73, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">psf8  [184, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Connected DRX</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Connected DRX</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">longDRX_CycleStartOffset</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf320  [39, 53%]<br>sf40  [30, 41%]<br>sf20  [4, 5%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf320  [184, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Connected DRX</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Connected DRX</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">onDurationTimer</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">psf200  [34, 47%]<br>psf2  [30, 41%]<br>psf100  [5, 7%]<br>psf10  [4, 5%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">psf2  [183, 99%]<br>psf200  [1, 1%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Connected DRX</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Connected DRX</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">shortDRX_Cycle</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf20  [30, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf20  [183, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">MAC</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">MAC Main Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">maxHARQ_Tx</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n5  [49, 71%]<br>n8  [20, 29%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n5  [79, 90%]<br>n16  [7, 8%]<br>n20  [1, 1%]<br>n28  [1, 1%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">MAC</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">MAC Main Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">periodicBSR_Timer</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf10  [44, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf10  [80, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">MAC</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">MAC Main Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">retxBSR_Timer</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf320  [69, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sf320  [88, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">MAC</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">MAC Main Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">timeAlignmentTimerDedicated</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">infinity  [228, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">infinity  [410, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">MAC</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">MAC Main Config</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ttiBundling</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE  [69, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE  [80, 91%]<br>TRUE  [8, 9%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Scheduling request</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Scheduling Request</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dsr_TransMax</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n64  [128, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n64  [231, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Scheduling request</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Scheduling Request</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sr_ConfigIndex</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">7  [17, 13%]<br>12  [15, 12%]<br>11  [11, 9%]<br>6  [11, 9%]<br>8  [10, 8%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">7  [28, 12%]<br>12  [19, 8%]<br>8  [18, 8%]<br>27  [17, 7%]<br>10  [17, 7%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Logical channel</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Logical Channel</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">bucketSizeDuration</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms300  [74, 57%]<br>ms100  [55, 43%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms300  [34, 68%]<br>ms100  [16, 32%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Logical channel</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Logical Channel</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">logicalChannelGroup</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0  [74, 57%]<br>3  [55, 43%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0  [34, 68%]<br>3  [16, 32%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Logical channel</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Logical Channel</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">prioritisedBitRate</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">kBps8  [110, 85%]<br>infinity  [19, 15%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">kBps8  [32, 64%]<br>infinity  [18, 36%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Logical channel</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Logical Channel</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">priority</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">12  [30, 23%]<br>4  [30, 23%]<br>16  [25, 19%]<br>6  [25, 19%]<br>1  [10, 8%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">12  [12, 24%]<br>4  [12, 24%]<br>1  [10, 20%]<br>3  [8, 16%]<br>15  [4, 8%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC and PDCP</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PDCP / RLC UM</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">discardTimer</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">infinity  [18, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">infinity  [16, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC and PDCP</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">PDCP / RLC UM</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">headerCompression</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">notUsed  [18, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">notUsed  [16, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC and PDCP</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">maxRetxThreshold</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">t32  [49, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">t32  [50, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC and PDCP</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">pollByte</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">kBinfinity  [34, 69%]<br>kB25  [15, 31%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">kBinfinity  [34, 68%]<br>kB25  [16, 32%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC and PDCP</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">pollPDU</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">pInfinity  [34, 69%]<br>p32  [15, 31%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">pInfinity  [34, 68%]<br>p32  [16, 32%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC and PDCP</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">statusReportRequired</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TRUE  [18, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TRUE  [16, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC and PDCP</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">t_PollRetransmit</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms40  [24, 49%]<br>ms45  [19, 39%]<br>ms200  [6, 12%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms40  [28, 56%]<br>ms45  [18, 36%]<br>ms200  [4, 8%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC and PDCP</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">t_Reordering</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms50  [30, 61%]<br>ms35  [19, 39%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms50  [28, 56%]<br>ms35  [18, 36%]<br>ms200  [2, 4%]<br>ms120  [2, 4%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC and PDCP</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RLC</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">t_StatusProhibit</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms0  [31, 63%]<br>ms50  [12, 24%]<br>ms200  [6, 12%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ms0  [32, 64%]<br>ms50  [14, 28%]<br>ms200  [4, 8%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">MIMO & TX</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Antenna / TM</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">antennaPortsCount</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">an2  [111, 55%]<br>an4  [80, 39%]<br>an1  [12, 6%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">an2  [131, 57%]<br>an4  [98, 43%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">MIMO & TX</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Antenna / TM</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">codebookSubsetRestriction</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n4TxAntenna_tm4  [44, 61%]<br>n2TxAntenna_tm4  [25, 35%]<br>n2TxAntenna_tm3  [3, 4%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n4TxAntenna_tm4  [53, 61%]<br>n2TxAntenna_tm4  [24, 28%]<br>n2TxAntenna_tm3  [8, 9%]<br>n4TxAntenna_tm3  [2, 2%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">MIMO & TX</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Antenna / TM</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">maxLayersMIMO_r10</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">fourLayers  [43, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">fourLayers  [146, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">MIMO & TX</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Antenna / TM</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">transmissionMode</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">tm4  [69, 63%]<br>tm2  [32, 29%]<br>tm7  [5, 5%]<br>tm3  [3, 3%]<br>tm1  [1, 1%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">tm4  [77, 42%]<br>tm7  [44, 24%]<br>tm2  [42, 23%]<br>tm3  [10, 5%]<br>tm8_v920  [9, 5%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">MIMO & TX</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Antenna / TM</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">transmissionMode_r10</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">tm4  [182, 88%]<br>tm1  [12, 6%]<br>tm2  [10, 5%]<br>tm3  [2, 1%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">tm4  [188, 66%]<br>tm2  [63, 22%]<br>tm3  [32, 11%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">MIMO & TX</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Antenna / TM</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ue_TransmitAntennaSelection</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">release  [316, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">release  [465, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">MIMO & TX</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">CQI / PUSCH Dedicated</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">betaOffset_ACK_Index</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">9  [10, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">9  [16, 70%]<br>13  [7, 30%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">MIMO & TX</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">CQI / PUSCH Dedicated</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">betaOffset_CQI_Index</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">12  [10, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">12  [23, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">MIMO & TX</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">CQI / PUSCH Dedicated</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">betaOffset_RI_Index</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">5  [10, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">5  [23, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Carrier Aggregation</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Carrier Aggregation (SCell)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dl_Bandwidth_r10</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n100  [144, 71%]<br>n75  [59, 29%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">n100  [229, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Carrier Aggregation</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Carrier Aggregation (SCell)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dl_CarrierFreq_r10</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1399  [79, 39%]<br>426  [59, 29%]<br>41138  [43, 21%]<br>40940  [15, 7%]<br>40742  [7, 3%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1600  [90, 39%]<br>250  [44, 19%]<br>40142  [34, 15%]<br>40340  [31, 14%]<br>40538  [25, 11%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Carrier Aggregation</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Carrier Aggregation (SCell)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">phich_Duration</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">normal  [203, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">normal  [229, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Carrier Aggregation</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Carrier Aggregation (SCell)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">phich_Resource</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">one  [203, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">one  [229, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RACH and PRACH</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RACH Common</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">prach_ConfigIndex</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">3  [62, 38%]<br>6  [62, 38%]<br>5  [39, 24%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">6  [171, 70%]<br>3  [69, 28%]<br>5  [3, 1%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RACH and PRACH</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RACH Common</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">prach_FreqOffset</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">7  [128, 79%]<br>13  [31, 19%]<br>6  [4, 2%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">7  [105, 43%]<br>13  [63, 26%]<br>16  [46, 19%]<br>12  [23, 9%]<br>11  [3, 1%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RACH and PRACH</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RACH Common</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">rootSequenceIndex</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">408  [12, 7%]<br>18  [10, 6%]<br>612  [9, 6%]<br>546  [8, 5%]<br>480  [8, 5%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">438  [17, 7%]<br>192  [14, 6%]<br>654  [14, 6%]<br>612  [13, 5%]<br>258  [9, 4%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ackNackSRS_SimultaneousTransmission</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TRUE  [31, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TRUE  [63, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">duration</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TRUE  [42, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">TRUE  [90, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">freqDomainPosition</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">18  [14, 33%]<br>12  [13, 31%]<br>0  [11, 26%]<br>6  [4, 10%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">18  [26, 29%]<br>12  [22, 24%]<br>0  [22, 24%]<br>6  [20, 22%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">soundingRS_UL_ConfigDedicated</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">setup  [42, 61%]<br>release  [27, 39%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">setup  [90, 65%]<br>release  [48, 35%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">srs_Bandwidth</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">bw2  [42, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">bw2  [90, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">srs_BandwidthConfig</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">bw0  [31, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">bw0  [63, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">srs_HoppingBandwidth</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">hbw0  [42, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">hbw0  [90, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">srs_MaxUpPts</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">true  [31, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">true  [63, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">srs_SubframeConfig</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sc0  [31, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">sc0  [63, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">SRS</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">transmissionComb</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1  [28, 67%]<br>0  [14, 33%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">1  [46, 51%]<br>0  [44, 49%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Security</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Security</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">cipheringAlgorithm</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">eea2  [84, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">eea2  [135, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Security</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Security</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">handoverType</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">intraLTE  [109, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">intraLTE  [197, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Security</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Security</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">integrityProtAlgorithm</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">eia2  [84, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">eia2  [135, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Security</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Security</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">keyChangeIndicator</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE  [109, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">FALSE  [197, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Security</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Security</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">nextHopChainingCount</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">0  [24, 22%]<br>2  [19, 17%]<br>3  [18, 17%]<br>4  [12, 11%]<br>1  [11, 10%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">3  [26, 13%]<br>5  [26, 13%]<br>7  [26, 13%]<br>2  [26, 13%]<br>6  [25, 13%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RRC release</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RRC Release</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">bandIndicator</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">dcs1800  [9, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RRC release</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RRC Release</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">redirectedCarrierInfo</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">— (not seen)</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">geran  [1, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RRC release</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">RRC Release</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">releaseCause</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">other  [8, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">other  [8, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Others</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Other RRC</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">ackNackRepetition</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">release  [47, 100%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">release  [90, 100%]</td>
</tr>
<tr>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Others</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">Other RRC</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">soundingRS_UL_ConfigCommon</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">release  [132, 81%]<br>setup  [31, 19%]</td>
<td style="border:1px solid #ccc; padding:2px 4px; vertical-align:top; font-size:10px;">release  [180, 74%]<br>setup  [63, 26%]</td>
</tr>
</tbody></table>
</div>

## 5. Band note — which band carries the higher value

| Setting | Higher value | Band of that higher value | Lower value | Band of that lower value |
| --- | --- | --- | --- | --- |
| Serving band | Robi B3 (40% of SIB1) | B3 | GP B1 (45% of SIB1) | B1 |
| s-NonIntraSearch | Robi **54 dB** | **B3 (54%)** | GP 10 dB | B1 (62%) |
| threshServingLow | Robi **12 dB** | **B3 (43%)** | GP 6 dB | B1 (62%) |
| s-IntraSearch | Robi **62 dB** | **B3 (44%)** | GP 58 dB | B1 (44%) |
| t300 | Robi **1000 ms** | **B1 (42%)** | GP 200 ms | B1 (57%) |
| Serving priority | GP **6** | **B1 (44%)** | Robi 5 | B1 (52%) |
| Inter-frequency threshX-High | GP **22 dB** | **B41 (91%)** | Robi 14 dB | B41 (59%) |
| Inter-frequency threshX-Low | GP **22 dB** | **B41 (45%)** | Robi 14 dB | B41 (60%) |
| Event A4 threshold | GP **−116 dBm** | **B3 (29%), then B1 (19%)** | Robi −124 dBm | B41 (43%), B3 (43%) |
| deltaPreambleMsg3 | GP **8 dB** | **B1, B3, and B41** | Robi 0 dB | B1, B3, and B41 |
| B41 PA / PB / ref | GP PB **0**, PA **dB0**, ref **11 dBm** | **B41** | Robi PB 1, PA dB_3, ref 15 dBm | B41 |

Robi’s higher idle bars (54 dB search, 12 dB serving-low, 1000 ms setup) sit on **B3** and **B1**. GP’s lower idle bars sit on **B1**. The higher inter-frequency entry bar is GP’s **22 dB threshX-High**, and that value is mostly on **B41**.

## 6. Last note

The comparison is the dominant value in the Mymensingh data drive-test log, with the band of that value. It is not a claim that every cell in the database uses that value.

The higher idle settings are Robi’s, and they are on **B3** and **B1**. GP’s lower idle settings are on **B1**. The higher inter-frequency entry bar is GP’s 22 dB, on **B41**. PA, PB, and reference signal match on B1 and B3. They differ on **B41**.

Workbook: `output/L3_REPORT_FOR_MYMENSINGH_DATA_v3.xlsx`.

Best regards,  
**Mohammad Selim**  
Data Scientist
