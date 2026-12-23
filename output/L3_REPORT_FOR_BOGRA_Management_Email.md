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

## 4. Power comparison

Dominant value, and the band seen most often with that value. All 28 Power parameters are the same.

| Parameter | Robi value | Robi band | GP value | GP band | Status |
| --- | --- | --- | --- | --- | --- |
| nomPDSCH_RS_EPRE_Offset | 0 dB (48%) | B3 (48%) | 0 dB (35%) | B41 (37%) | Same |
| nomPDSCH_RS_EPRE_Offset_r10 | 0 (47%) | B41 (56%) | 0 (44%) | B41 (59%) | Same |
| p_a | dB_3 (88%) | B1 (44%) | dB_3 (63%) | B3 (60%) | Same |
| p_b | 1 (82%) | B3 (42%) | 1 (74%) | B3 (51%) | Same |
| referenceSignalPower | 18 dBm (88%) | B3 (47%) | 18 dBm (74%) | B3 (51%) | Same |
| dl_PathlossChange | dB1 (89%) | B3 (42%) | dB1 (100%) | band not seen (37%) | Same |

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
