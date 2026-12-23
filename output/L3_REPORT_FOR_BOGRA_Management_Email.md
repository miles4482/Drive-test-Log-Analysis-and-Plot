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

Every section, using the dominant value from the comparison sheet. The comment names the band of the higher value, or mix when the bands are split.

| Section | Group | Parameter | Robi value | GP value | Comments |
| --- | --- | --- | --- | --- | --- |
| Power | PDSCH / RS Power | nomPDSCH_RS_EPRE_Offset | 0 → 0 dB [556, 48%] | 0 → 0 dB [456, 35%] | Same value. Mix: Robi B3, GP B41. |
| Power | PDSCH / RS Power | nomPDSCH_RS_EPRE_Offset_r10 | 0 [222, 47%] | 0 [402, 44%] | Same value. Both mostly B41. |
| Power | PDSCH / RS Power | p_a | dB_3 [425, 88%] | dB_3 [397, 63%] | Same value. Robi mix, B1 (44%) and B41 (28%). GP B3 (60%). |
| Power | PDSCH / RS Power | p_b | 1 [653, 82%] | 1 [774, 74%] | Same value. Robi mix, B3 (42%) and B1 (38%). GP mix, B3 (51%) and B1 (49%). |
| Power | PDSCH / RS Power | referenceSignalPower | 18 dBm [694, 88%] | 18 dBm [774, 74%] | Same value. Robi mix, B3 (47%) and B1 (41%). GP mix, B3 (51%) and B1 (49%). |
| Power | PHR | dl_PathlossChange | dB1 [344, 89%] | dB1 [336, 100%] | Same value. Robi B3 (42%). GP mix, band not seen (37%) and B1 (34%). |
| Power | PHR | periodicPHR_Timer | sf100 [344, 89%] | sf100 [336, 100%] | Same value. Robi B3 (42%). GP mix, band not seen (37%) and B1 (34%). |
| Power | PHR | prohibitPHR_Timer | sf100 [386, 100%] | sf100 [336, 100%] | Same value. Robi B3 (42%). GP mix, band not seen (37%) and B1 (34%). |
| Power | RACH Power | deltaPreambleMsg3 | 4 → 8 dB [379, 100%] | 4 → 8 dB [486, 100%] | Same value. Mix: Robi B3, GP B1. |
| Power | RACH Power | messagePowerOffsetGroupB | dB10 [383, 100%] | dB10 [536, 100%] | Same value. Mix: Robi B3, GP B1. |
| Power | RACH Power | powerRampingStep | dB2 [383, 100%] | dB2 [536, 100%] | Same value. Mix: Robi B3, GP B1. |
| Power | RACH Power | preambleInitialReceivedTargetPower | dBm_104 [375, 98%] | dBm_104 [536, 100%] | Same value. Mix: Robi B3, GP B1. |
| Power | TPC (group) | tpc_PDCCH_ConfigPUCCH | release [71, 100%] | release [68, 100%] | Same value. Robi band not seen. GP band not seen. |
| Power | TPC (group) | tpc_PDCCH_ConfigPUSCH | release [71, 100%] | release [68, 100%] | Same value. Robi band not seen. GP band not seen. |
| Power | UL Power Control | accumulationEnabled | TRUE [75, 100%] | TRUE [166, 100%] | Same value. Robi band not seen. GP mix, band not seen (60%) and B41 (32%). |
| Power | UL Power Control | alpha | al07 [379, 100%] | al07 [484, 100%] | Same value. Mix: Robi B3, GP B1. |
| Power | UL Power Control | deltaF_PUCCH_Format1 | deltaF0 [379, 100%] | deltaF0 [486, 100%] | Same value. Mix: Robi B3, GP B1. |
| Power | UL Power Control | deltaF_PUCCH_Format1b | deltaF3 [379, 100%] | deltaF3 [486, 100%] | Same value. Mix: Robi B3, GP B1. |
| Power | UL Power Control | deltaF_PUCCH_Format2 | deltaF1 [379, 100%] | deltaF1 [486, 100%] | Same value. Mix: Robi B3, GP B1. |
| Power | UL Power Control | deltaF_PUCCH_Format2a | deltaF2 [379, 100%] | deltaF2 [486, 100%] | Same value. Mix: Robi B3, GP B1. |
| Power | UL Power Control | deltaF_PUCCH_Format2b | deltaF2 [379, 100%] | deltaF2 [486, 100%] | Same value. Mix: Robi B3, GP B1. |
| Power | UL Power Control | deltaMCS_Enabled | en0 [75, 100%] | en0 [166, 100%] | Same value. Robi band not seen. GP mix, band not seen (60%) and B41 (32%). |
| Power | UL Power Control | filterCoefficient | fc6 [88, 100%] | fc6 [168, 100%] | Same value. Robi band not seen. GP mix, band not seen (60%) and B41 (32%). |
| Power | UL Power Control | p0_NominalPUCCH | -115 dBm [379, 100%] | -115 dBm [486, 100%] | Same value. Mix: Robi B3, GP B1. |
| Power | UL Power Control | p0_NominalPUSCH | -67 dBm [379, 100%] | -67 dBm [484, 100%] | Same value. Mix: Robi B3, GP B1. |
| Power | UL Power Control | p0_UE_PUCCH | 0 dBm [75, 100%] | 0 dBm [166, 100%] | Same value. Robi band not seen. GP mix, band not seen (60%) and B41 (32%). |
| Power | UL Power Control | p0_UE_PUSCH | 0 dBm [75, 100%] | 0 dBm [166, 100%] | Same value. Robi band not seen. GP mix, band not seen (60%) and B41 (32%). |
| Power | UL Power Control | pSRS_Offset | 5 [73, 97%] | 5 [102, 61%] | Same value. Robi band not seen. GP band not seen. |
| Idle mode | IRAT GERAN Reselection | bandIndicator | dcs1800 [54, 100%] | dcs1800 [1328, 100%] | Same value. Both mostly GERAN. |
| Idle mode | IRAT GERAN Reselection | cellReselectionPriority | 1 [54, 100%] | 3 [1328, 96%] | Higher value is GP 3, GERAN (100%). |
| Idle mode | IRAT GERAN Reselection | q_RxLevMin | 0 → -115 dBm [52, 96%] | 0 → -115 dBm [1328, 100%] | Same value. Both mostly GERAN. |
| Idle mode | IRAT GERAN Reselection | startingARFCN | 51 [56, 78%] | 89 [362, 26%] | Different. Robi GERAN (100%). GP GERAN (100%). |
| Idle mode | IRAT GERAN Reselection | t_ReselectionGERAN | 1 [52, 96%] | 1 [332, 100%] | Same value. Both mostly GERAN. |
| Idle mode | IRAT GERAN Reselection | threshX_High | 7 → 14 dB [54, 100%] | 6 → 12 dB [1328, 100%] | Higher value is Robi 7 → 14 dB, GERAN (100%). |
| Idle mode | IRAT GERAN Reselection | threshX_Low | 7 → 14 dB [52, 96%] | 1 → 2 dB [1328, 100%] | Higher value is Robi 7 → 14 dB, GERAN (100%). |
| Idle mode | IRAT UTRA Reselection | cellReselectionPriority | 6 [77, 34%] | 6 [67, 41%] | Same value. Robi mix, band not seen (44%) and B3 (44%). GP band not seen. |
| Idle mode | IRAT UTRA Reselection | sf_High | oDot75 [379, 100%] | oDot75 [485, 100%] | Same value. Mix: Robi B3, GP B1. |
| Idle mode | IRAT UTRA Reselection | sf_Medium | lDot0 [379, 100%] | lDot0 [485, 100%] | Same value. Mix: Robi B3, GP B1. |
| Idle mode | Idle / SIB Common | additionalSpectrumEmission | 1 [75, 100%] | 1 [111, 100%] | Same value. Robi B3 (79%). GP mix, B41 (37%) and B1 (34%). |
| Idle mode | Idle / SIB Common | allowedMeasBandwidth | mbw75 [35, 35%] | mbw100 [152, 100%] | Different. Robi B3 (100%). GP B3 (100%). |
| Idle mode | Idle / SIB Common | freqBandIndicator | 3 [373, 68%] | 1 [301, 54%] | Different. Robi B3 (100%). GP B1 (100%). |
| Idle mode | Idle / SIB Common | presenceAntennaPort1 | FALSE [379, 100%] | FALSE [485, 100%] | Same value. Mix: Robi B3, GP B1. |
| Idle mode | Idle Redirect / Priority (t320) | t320 | min10 [37, 100%] | min10 [44, 100%] | Same value. Robi mix, band not seen (43%) and B3 (35%). GP mix, band not seen (55%) and B1 (25%). |
| Idle mode | Inter-freq Reselection (SIB5) | allowedMeasBandwidth | mbw100 [1277, 62%] | mbw100 [1016, 80%] | Same value. Both mostly B41. |
| Idle mode | Inter-freq Reselection (SIB5) | allowedMeasBandwidth_r12 | mbw100 [217, 97%] | — (not seen) | Robi only, B41 (100%). |
| Idle mode | Inter-freq Reselection (SIB5) | cellReselectionPriority | 6 [1012, 57%] | 7 [723, 57%] | Higher value is GP 7, B41 (100%). |
| Idle mode | Inter-freq Reselection (SIB5) | cellReselectionPriority_r12 | 6 [212, 100%] | — (not seen) | Robi only, B41 (100%). |
| Idle mode | Inter-freq Reselection (SIB5) | dl_CarrierFreq | 40940 [373, 18%] | 1600 [327, 26%] | Different. Robi B41 (100%). GP B3 (100%). |
| Idle mode | Inter-freq Reselection (SIB5) | dl_CarrierFreq_r12 | 40742 [99, 44%] | — (not seen) | Robi only, B41 (100%). |
| Idle mode | Inter-freq Reselection (SIB5) | presenceAntennaPort1 | FALSE [2054, 100%] | FALSE [1264, 100%] | Same value. Both mostly B41. |
| Idle mode | Inter-freq Reselection (SIB5) | presenceAntennaPort1_r12 | FALSE [224, 100%] | — (not seen) | Robi only, B41 (97%). |
| Idle mode | Inter-freq Reselection (SIB5) | q_RxLevMin | -64 → -128 dBm [2042, 99%] | -64 → -128 dBm [1264, 100%] | Same value. Both mostly B41. |
| Idle mode | Inter-freq Reselection (SIB5) | q_RxLevMin_r12 | -64 [224, 100%] | — (not seen) | Robi only, B41 (97%). |
| Idle mode | Inter-freq Reselection (SIB5) | reducedMeasPerformance_r12 | true [224, 100%] | — (not seen) | Robi only, B41 (97%). |
| Idle mode | Inter-freq Reselection (SIB5) | t_ReselectionEUTRA | 1 [2042, 99%] | 1 [1264, 100%] | Same value. Both mostly B41. |
| Idle mode | Inter-freq Reselection (SIB5) | t_ReselectionEUTRA_r12 | 1 [224, 100%] | — (not seen) | Robi only, B41 (97%). |
| Idle mode | Inter-freq Reselection (SIB5) | threshX_High | 7 → 14 dB [1763, 86%] | 11 → 22 dB [723, 57%] | Higher value is GP 11 → 22 dB, B41 (100%). |
| Idle mode | Inter-freq Reselection (SIB5) | threshX_High_r12 | 7 [212, 95%] | — (not seen) | Robi only, B41 (100%). |
| Idle mode | Inter-freq Reselection (SIB5) | threshX_Low | 7 → 14 dB [1763, 86%] | 6 → 12 dB [716, 57%] | Higher value is Robi 7 → 14 dB, B41 (57%). |
| Idle mode | Inter-freq Reselection (SIB5) | threshX_Low_r12 | 7 [212, 95%] | — (not seen) | Robi only, B41 (100%). |
| Idle mode | Intra-freq / Serving Reselection (SIB1/SIB3) | cellBarred | notBarred [550, 100%] | notBarred [560, 100%] | Same value. Mix: Robi B3, GP B1. |
| Idle mode | Intra-freq / Serving Reselection (SIB1/SIB3) | cellReselectionPriority | 5 [355, 94%] | 6 [419, 86%] | Higher value is GP 6, B1 (64%). |
| Idle mode | Intra-freq / Serving Reselection (SIB1/SIB3) | intraFreqReselection | allowed [550, 100%] | allowed [560, 100%] | Same value. Mix: Robi B3, GP B1. |
| Idle mode | Intra-freq / Serving Reselection (SIB1/SIB3) | q_Hyst | dB4 [295, 78%] | dB4 [485, 100%] | Same value. Mix: Robi B3, GP B1. |
| Idle mode | Intra-freq / Serving Reselection (SIB1/SIB3) | q_QualMin_r9 | -34 [4, 100%] | -18 [52, 100%] | Higher value is GP -18, mix, B1 (52%) and B3 (48%). |
| Idle mode | Intra-freq / Serving Reselection (SIB1/SIB3) | q_RxLevMin | -64 → -128 dBm [919, 99%] | -64 → -128 dBm [1045, 100%] | Same value. Mix: Robi B3, GP B1. |
| Idle mode | Intra-freq / Serving Reselection (SIB1/SIB3) | s_IntraSearch | 31 → 62 dB [373, 98%] | 29 → 58 dB [485, 100%] | Higher value is Robi 31 → 62 dB, B3 (71%). |
| Idle mode | Intra-freq / Serving Reselection (SIB1/SIB3) | s_NonIntraSearch | 27 → 54 dB [349, 92%] | 5 → 10 dB [419, 86%] | Higher value is Robi 27 → 54 dB, B3 (76%). |
| Idle mode | Intra-freq / Serving Reselection (SIB1/SIB3) | t_ReselectionEUTRA | 1 [379, 100%] | 1 [485, 100%] | Same value. Mix: Robi B3, GP B1. |
| Idle mode | Intra-freq / Serving Reselection (SIB1/SIB3) | threshServingLow | 6 → 12 dB [373, 98%] | 3 → 6 dB [419, 86%] | Higher value is Robi 6 → 12 dB, B3 (71%). |
| Idle mode | PRACH / RACH Common (SIB2) | highSpeedFlag | FALSE [379, 100%] | FALSE [485, 100%] | Same value. Mix: Robi B3, GP B1. |
| Idle mode | PRACH / RACH Common (SIB2) | mac_ContentionResolutionTimer | sf64 [379, 100%] | sf64 [485, 100%] | Same value. Mix: Robi B3, GP B1. |
| Idle mode | PRACH / RACH Common (SIB2) | maxHARQ_Msg3Tx | 5 [373, 98%] | 8 [419, 86%] | Higher value is GP 8, B1 (64%). |
| Idle mode | PRACH / RACH Common (SIB2) | messageSizeGroupA | b56 [379, 100%] | b56 [485, 100%] | Same value. Mix: Robi B3, GP B1. |
| Idle mode | PRACH / RACH Common (SIB2) | numberOfRA_Preambles | n52 [379, 100%] | n52 [485, 100%] | Same value. Mix: Robi B3, GP B1. |
| Idle mode | PRACH / RACH Common (SIB2) | preambleTransMax | n10 [379, 100%] | n10 [485, 100%] | Same value. Mix: Robi B3, GP B1. |
| Idle mode | PRACH / RACH Common (SIB2) | ra_ResponseWindowSize | sf10 [379, 100%] | sf10 [485, 100%] | Same value. Mix: Robi B3, GP B1. |
| Idle mode | PRACH / RACH Common (SIB2) | sizeOfRA_PreamblesGroupA | n28 [379, 100%] | n28 [485, 100%] | Same value. Mix: Robi B3, GP B1. |
| Idle mode | PRACH / RACH Common (SIB2) | zeroCorrelationZoneConfig | 10 [365, 96%] | 11 [485, 100%] | Different. Robi B3 (70%). GP B1 (55%). |
| Idle mode | Paging / SI Scheduling | defaultPagingCycle | rf128 [379, 100%] | rf128 [485, 100%] | Same value. Mix: Robi B3, GP B1. |
| Idle mode | Paging / SI Scheduling | modificationPeriodCoeff | n2 [379, 100%] | n2 [485, 100%] | Same value. Mix: Robi B3, GP B1. |
| Idle mode | Paging / SI Scheduling | nB | oneT [379, 100%] | oneT [485, 100%] | Same value. Mix: Robi B3, GP B1. |
| Idle mode | Paging / SI Scheduling | si_Periodicity | rf16 [550, 46%] | rf16 [560, 37%] | Same value. Mix: Robi B3, GP B1. |
| Idle mode | Paging / SI Scheduling | si_WindowLength | ms40 [550, 100%] | ms40 [560, 100%] | Same value. Mix: Robi B3, GP B1. |
| Idle mode | SIB2 Common Config | additionalSpectrumEmission | 1 [379, 100%] | 1 [485, 100%] | Same value. Mix: Robi B3, GP B1. |
| Idle mode | SIB2 Common Config | deltaPUCCH_Shift | ds1 [379, 100%] | ds1 [485, 100%] | Same value. Mix: Robi B3, GP B1. |
| Idle mode | SIB2 Common Config | enable64QAM | TRUE [379, 100%] | TRUE [485, 100%] | Same value. Mix: Robi B3, GP B1. |
| Idle mode | SIB2 Common Config | enable64QAM_v1270 | true [27, 100%] | true [452, 100%] | Same value. Robi mix, B41 (44%) and B3 (33%). GP B1 (55%). |
| Idle mode | SIB2 Common Config | groupHoppingEnabled | FALSE [379, 100%] | FALSE [485, 100%] | Same value. Mix: Robi B3, GP B1. |
| Idle mode | SIB2 Common Config | hoppingMode | interSubFrame [379, 100%] | interSubFrame [485, 100%] | Same value. Mix: Robi B3, GP B1. |
| Idle mode | SIB2 Common Config | n_SB | 4 [379, 100%] | 4 [485, 100%] | Same value. Mix: Robi B3, GP B1. |
| Idle mode | SIB2 Common Config | pusch_HoppingOffset | 0 [379, 100%] | 22 [382, 79%] | Different. Robi B3 (70%). GP B1 (60%). |
| Idle mode | SIB2 Common Config | sequenceHoppingEnabled | FALSE [379, 100%] | FALSE [485, 100%] | Same value. Mix: Robi B3, GP B1. |
| Idle mode | SIB2 Common Config | timeAlignmentTimerCommon | infinity [379, 100%] | infinity [485, 100%] | Same value. Mix: Robi B3, GP B1. |
| Idle mode | SIB2 Common Config | ul_Bandwidth | n100 [269, 72%] | n100 [419, 100%] | Same value. Mix: Robi B3, GP B1. |
| Idle mode | UE Timers & Constants (SIB2) | n310 | n10 [373, 98%] | n10 [485, 100%] | Same value. Mix: Robi B3, GP B1. |
| Idle mode | UE Timers & Constants (SIB2) | n311 | n1 [379, 100%] | n1 [485, 100%] | Same value. Mix: Robi B3, GP B1. |
| Idle mode | UE Timers & Constants (SIB2) | t300 | ms1000 [379, 100%] | ms200 [351, 72%] | Higher value is Robi ms1000, B3 (70%). |
| Idle mode | UE Timers & Constants (SIB2) | t301 | ms200 [373, 98%] | ms200 [485, 100%] | Same value. Mix: Robi B3, GP B1. |
| Idle mode | UE Timers & Constants (SIB2) | t310 | ms1000 [373, 98%] | ms1000 [485, 100%] | Same value. Mix: Robi B3, GP B1. |
| Idle mode | UE Timers & Constants (SIB2) | t311 | ms10000 [379, 100%] | ms10000 [485, 100%] | Same value. Mix: Robi B3, GP B1. |
| Mobility | Cell Individual Offset | cellIndividualOffset | dB0 [526, 98%] | dB0 [641, 100%] | Same value. Robi B3 (69%). GP mix, B1 (49%) and B3 (29%). |
| Mobility | Event A1 | threshold_RSRP | 24 → -116 dBm [254, 32%] | 24 → -116 dBm [278, 24%] | Same value. Mix: Robi B3, GP B1. |
| Mobility | Event A2 | threshold_RSRP | 22 → -118 dBm [476, 34%] | 21 → -119 dBm [631, 37%] | Higher value is Robi 22 → -118 dBm, B3 (56%). |
| Mobility | Event A3 (HO) | a3_Offset | 2 → 1 dB [314, 46%] | 2 → 1 dB [360, 35%] | Same value. Mix: Robi B3, GP B1. |
| Mobility | Event A3 (HO) | reportOnLeave | FALSE [400, 59%] | FALSE [646, 62%] | Same value. Mix: Robi B3, GP B1. |
| Mobility | Event A4 | threshold_RSRP | 16 → -124 dBm [190, 88%] | 24 → -116 dBm [67, 74%] | Higher value is GP 24 → -116 dBm, mix, B1 (39%) and B3 (31%). |
| Mobility | Event A5 | threshold_RSRP | 97 → -43 dBm [105, 48%] | 97 → -43 dBm [217, 47%] | Same value. Mix: Robi B3, GP B1. |
| Mobility | Event A6 (SCell) | a6_Offset_r10 | 2 → 1 dB [326, 86%] | 2 → 1 dB [460, 79%] | Same value. Mix: Robi B3, GP B1. |
| Mobility | Event A6 (SCell) | a6_ReportOnLeave_r10 | FALSE [338, 89%] | FALSE [583, 100%] | Same value. Mix: Robi B3, GP B1. |
| Mobility | Event B1 (IRAT) | b1_Threshold | — (not seen) | b1_ThresholdGERAN [1, 100%] | GP only, B3 (100%). |
| Mobility | Event B2 (IRAT) | b2_Threshold1 | threshold_RSRP [13, 100%] | — (not seen) | Robi only, mix, B1 (31%) and B3 (31%). |
| Mobility | Event B2 (IRAT) | b2_Threshold2 | b2_Threshold2GERAN [13, 100%] | — (not seen) | Robi only, mix, B1 (31%) and B3 (31%). |
| Mobility | Event B2 (IRAT) | threshold_RSRP | 22 → -118 dBm [6, 46%] | — (not seen) | Robi only, B1 (50%). |
| Mobility | HO Control (mobilityControlInfo) | ackNackSRS_SimultaneousTransmission | TRUE [4, 100%] | TRUE [35, 100%] | Same value. Both mostly B41. |
| Mobility | HO Control (mobilityControlInfo) | antennaPortsCount | an2 [44, 48%] | an4 [82, 52%] | Higher value is GP an4, B1 (52%). |
| Mobility | HO Control (mobilityControlInfo) | bandIndicator | — (not seen) | dcs1800 [49, 100%] | GP only, GERAN (100%). |
| Mobility | HO Control (mobilityControlInfo) | carrierFreq | 426 [37, 16%] | 250 [44, 27%] | Different. Robi B1 (100%). GP B1 (100%). |
| Mobility | HO Control (mobilityControlInfo) | deltaPUCCH_Shift | ds1 [179, 100%] | ds1 [291, 100%] | Same value. Mix: Robi B3, GP B1. |
| Mobility | HO Control (mobilityControlInfo) | dl_CarrierFreq | 1399 [232, 74%] | 250 [199, 55%] | Different. Robi B3 (100%). GP B1 (100%). |
| Mobility | HO Control (mobilityControlInfo) | enable64QAM | TRUE [314, 100%] | TRUE [362, 100%] | Same value. Mix: Robi B3, GP B1. |
| Mobility | HO Control (mobilityControlInfo) | enable64QAM_v1270 | true [17, 100%] | true [337, 100%] | Same value. Robi mix, B3 (53%) and B41 (41%). GP B1 (55%). |
| Mobility | HO Control (mobilityControlInfo) | groupHoppingEnabled | FALSE [314, 100%] | FALSE [362, 100%] | Same value. Mix: Robi B3, GP B1. |
| Mobility | HO Control (mobilityControlInfo) | highSpeedFlag | FALSE [251, 100%] | FALSE [312, 100%] | Same value. Mix: Robi B3, GP B1. |
| Mobility | HO Control (mobilityControlInfo) | hoppingMode | interSubFrame [314, 100%] | interSubFrame [362, 100%] | Same value. Mix: Robi B3, GP B1. |
| Mobility | HO Control (mobilityControlInfo) | mac_ContentionResolutionTimer | sf64 [4, 100%] | sf64 [51, 100%] | Same value. Mix: Robi B1, GP B41. |
| Mobility | HO Control (mobilityControlInfo) | maxHARQ_Msg3Tx | 4 [2, 50%] | 5 [28, 55%] | Higher value is GP 5, B41 (100%). |
| Mobility | HO Control (mobilityControlInfo) | messageSizeGroupA | b56 [4, 100%] | b56 [51, 100%] | Same value. Mix: Robi B1, GP B41. |
| Mobility | HO Control (mobilityControlInfo) | n_SB | 4 [314, 100%] | 4 [362, 100%] | Same value. Mix: Robi B3, GP B1. |
| Mobility | HO Control (mobilityControlInfo) | numberOfRA_Preambles | n52 [4, 100%] | n52 [51, 100%] | Same value. Mix: Robi B1, GP B41. |
| Mobility | HO Control (mobilityControlInfo) | prach_ConfigIndex | 6 [203, 81%] | 6 [255, 82%] | Same value. Mix: Robi B3, GP B1. |
| Mobility | HO Control (mobilityControlInfo) | prach_FreqOffset | 7 [234, 93%] | 7 [161, 52%] | Same value. Mix: Robi B3, GP B1. |
| Mobility | HO Control (mobilityControlInfo) | preambleTransMax | n10 [4, 100%] | n10 [51, 100%] | Same value. Mix: Robi B1, GP B41. |
| Mobility | HO Control (mobilityControlInfo) | pusch_HoppingOffset | 0 [314, 100%] | 22 [284, 78%] | Different. Robi B3 (74%). GP B1 (64%). |
| Mobility | HO Control (mobilityControlInfo) | ra_ResponseWindowSize | sf10 [4, 100%] | sf10 [51, 100%] | Same value. Mix: Robi B1, GP B41. |
| Mobility | HO Control (mobilityControlInfo) | rootSequenceIndex | 498 [29, 9%] | 18 [35, 10%] | Different. Robi mix, B3 (55%) and B1 (45%). GP mix, B1 (43%) and B41 (31%). |
| Mobility | HO Control (mobilityControlInfo) | sequenceHoppingEnabled | FALSE [314, 100%] | FALSE [362, 100%] | Same value. Mix: Robi B3, GP B1. |
| Mobility | HO Control (mobilityControlInfo) | sizeOfRA_PreamblesGroupA | n28 [4, 100%] | n28 [51, 100%] | Same value. Mix: Robi B1, GP B41. |
| Mobility | HO Control (mobilityControlInfo) | soundingRS_UL_ConfigCommon | setup [4, 57%] | setup [35, 56%] | Same value. Both mostly B41. |
| Mobility | HO Control (mobilityControlInfo) | srs_BandwidthConfig | bw0 [4, 100%] | bw0 [28, 80%] | Same value. Both mostly B41. |
| Mobility | HO Control (mobilityControlInfo) | srs_MaxUpPts | true [4, 100%] | true [28, 100%] | Same value. Both mostly B41. |
| Mobility | HO Control (mobilityControlInfo) | srs_SubframeConfig | sc0 [4, 100%] | sc0 [28, 80%] | Same value. Both mostly B41. |
| Mobility | HO Control (mobilityControlInfo) | t304 | ms500 [314, 100%] | ms500 [362, 100%] | Same value. Mix: Robi B3, GP B1. |
| Mobility | HO Control (mobilityControlInfo) | targetPhysCellId | 61 [33, 11%] | 30 [27, 7%] | Different. Robi mix, B3 (52%) and B1 (48%). GP mix, B3 (52%) and B1 (48%). |
| Mobility | HO Control (mobilityControlInfo) | ul_CarrierFreq | 19399 [232, 76%] | 18250 [199, 66%] | Different. Robi B3 (100%). GP B1 (100%). |
| Mobility | HO Control (mobilityControlInfo) | zeroCorrelationZoneConfig | 10 [242, 96%] | 11 [312, 100%] | Different. Robi B3 (72%). GP B1 (58%). |
| Mobility | Meas Gap | gapOffset | gp0 [348, 91%] | gp0 [305, 100%] | Same value. Mix: Robi B3, GP B1. |
| Mobility | Meas Gap | gp0 | 0 [47, 14%] | 23 [34, 11%] | Different. Robi B3 (57%). GP mix, band not seen (47%) and B41 (35%). |
| Mobility | Meas Gap | gp1 | 2 [14, 41%] | — (not seen) | Robi only, mix, B41 (43%) and B1 (29%). |
| Mobility | Meas Gap | measGapConfig | setup [382, 59%] | setup [305, 64%] | Same value. Mix: Robi B3, GP B1. |
| Mobility | Meas Object | allowedMeasBandwidth | mbw100 [705, 47%] | mbw100 [1713, 84%] | Same value. Robi mix, B3 (51%) and B41 (49%). GP B41 (53%). |
| Mobility | Meas Object | bandIndicator | dcs1800 [18, 100%] | dcs1800 [6, 100%] | Same value. Both mostly GERAN. |
| Mobility | Meas Object | carrierFreq | 426 [591, 39%] | 1600 [585, 29%] | Different. Robi B1 (100%). GP B3 (100%). |
| Mobility | Meas Object | measCycleSCell_r10 | sf320 [708, 79%] | sf640 [71, 100%] | Higher value is GP sf640, B41 (69%). |
| Mobility | Meas Object | offsetFreq | dB0 [1507, 99%] | dB0 [1285, 63%] | Same value. Robi mix, B1 (39%) and B3 (34%). GP mix, B3 (46%) and B1 (43%). |
| Mobility | Meas Object | presenceAntennaPort1 | FALSE [1507, 100%] | FALSE [2048, 100%] | Same value. Robi mix, B1 (39%) and B3 (34%). GP mix, B41 (44%) and B3 (29%). |
| Mobility | Measurement / Mobility | altCQI_Table_r12 | allSubframes [189, 100%] | allSubframes [271, 100%] | Same value. Robi B3 (48%). GP mix, band not seen (29%) and B41 (27%). |
| Mobility | Measurement / Mobility | cqi_FormatIndicatorPeriodic | widebandCQI [215, 100%] | widebandCQI [98, 100%] | Same value. Robi B3 (41%). GP band not seen. |
| Mobility | Measurement / Mobility | cqi_FormatIndicatorPeriodic_r10 | widebandCQI_r10 [842, 100%] | widebandCQI_r10 [1175, 100%] | Same value. Robi mix, B3 (41%) and B1 (30%). GP B1 (44%). |
| Mobility | Measurement / Mobility | cqi_Mask_r9 | setup [2, 100%] | setup [214, 100%] | Same value. Mix: Robi B3, GP B1. |
| Mobility | Measurement / Mobility | cqi_ReportModeAperiodic | rm31 [216, 76%] | rm31 [59, 55%] | Same value. Robi mix, band not seen (43%) and B3 (37%). GP mix, band not seen (54%) and B3 (32%). |
| Mobility | Measurement / Mobility | cqi_ReportModeAperiodic_r10 | rm31 [1225, 90%] | rm31 [1755, 84%] | Same value. Robi mix, B3 (42%) and B1 (28%). GP mix, B1 (46%) and B3 (33%). |
| Mobility | Measurement / Mobility | hysteresis | 2 → 1 dB [2616, 73%] | 2 → 1 dB [4150, 86%] | Same value. Mix: Robi B3, GP B1. |
| Mobility | Measurement / Mobility | maxReportCells | 1 [2309, 56%] | 1 [2902, 55%] | Same value. Mix: Robi B3, GP B1. |
| Mobility | Measurement / Mobility | purpose | reportStrongestCells [389, 78%] | reportStrongestCells [456, 100%] | Same value. Robi B3 (58%). GP mix, B1 (47%) and B3 (25%). |
| Mobility | Measurement / Mobility | reportAmount | r1 [2504, 61%] | r1 [3065, 58%] | Same value. Mix: Robi B3, GP B1. |
| Mobility | Measurement / Mobility | reportInterval | ms480 [1860, 45%] | ms480 [1865, 35%] | Same value. Mix: Robi B3, GP B1. |
| Mobility | Measurement / Mobility | reportQuantity | both [2588, 63%] | both [3087, 58%] | Same value. Mix: Robi B3, GP B1. |
| Mobility | Measurement / Mobility | si_RequestForHO_r9 | setup [8, 100%] | — (not seen) | Robi only, mix, B3 (50%) and B1 (38%). |
| Mobility | Measurement / Mobility | simultaneousAckNackAndCQI | FALSE [678, 64%] | FALSE [762, 60%] | Same value. Robi mix, B3 (33%) and B1 (27%). GP B1 (56%). |
| Mobility | Measurement / Mobility | timeToTrigger | ms640 [3063, 85%] | ms640 [3844, 79%] | Same value. Mix: Robi B3, GP B1. |
| Mobility | Measurement / Mobility | triggerQuantity | rsrp [4084, 100%] | rsrp [5295, 100%] | Same value. Mix: Robi B3, GP B1. |
| Mobility | Quantity Config | filterCoefficientRSRP | fc6 [350, 100%] | fc6 [415, 100%] | Same value. Robi B3 (61%). GP mix, B1 (49%) and B3 (26%). |
| Mobility | Quantity Config | filterCoefficientRSRQ | fc6 [350, 100%] | fc6 [415, 100%] | Same value. Robi B3 (61%). GP mix, B1 (49%) and B3 (26%). |
| Mobility | Report Config | reportAddNeighMeas_r10 | setup [255, 100%] | setup [911, 100%] | Same value. Robi B3 (69%). GP mix, B1 (46%) and B3 (25%). |
| Mobility | Report Config | triggerType | event [3604, 88%] | event [4841, 91%] | Same value. Mix: Robi B3, GP B1. |
| Mobility | s-Measure | s_Measure | 0 → disabled (always measure) [301, 100%] | 0 → disabled (always measure) [303, 100%] | Same value. Mix: Robi B3, GP B1. |
| Frame structure | Cyclic prefix — SIB | ul_CyclicPrefixLength | len1 [379, 100%] | len1 [485, 100%] | Same value. Mix: Robi B3, GP B1. |
| Frame structure | Cyclic prefix — handover | ul_CyclicPrefixLength | len1 [314, 100%] | len1 [362, 100%] | Same value. Mix: Robi B3, GP B1. |
| Frame structure | Special subframe — SCell | specialSubframePatterns | ssp7 [106, 90%] | ssp5 [146, 84%] | Higher value is Robi ssp7, B41 (100%). |
| Frame structure | Special subframe — SIB | specialSubframePatterns | ssp7 [19, 61%] | ssp5 [68, 73%] | Higher value is Robi ssp7, B41 (100%). |
| Frame structure | Special subframe — handover | specialSubframePatterns | ssp5 [4, 57%] | ssp5 [44, 73%] | Same value. Both mostly B41. |
| Frame structure | TDD ACK/NACK — dedicated | tdd_AckNackFeedbackMode | multiplexing [8, 100%] | multiplexing [30, 100%] | Same value. Robi B8 (50%). GP band not seen. |
| Frame structure | TDD UL/DL configuration — SCell | subframeAssignment | sa2 [118, 100%] | sa2 [173, 100%] | Same value. Both mostly B41. |
| Frame structure | TDD UL/DL configuration — SIB | subframeAssignment | sa2 [31, 100%] | sa2 [93, 100%] | Same value. Both mostly B41. |
| Frame structure | TDD UL/DL configuration — handover | subframeAssignment | sa2 [7, 100%] | sa2 [60, 100%] | Same value. Both mostly B41. |
| Connected DRX | Connected DRX | drxShortCycleTimer | 1 [33, 100%] | 1 [302, 100%] | Same value. Mix: Robi B3, GP B1. |
| Connected DRX | Connected DRX | drx_InactivityTimer | psf200 [95, 58%] | psf80 [309, 61%] | Higher value is Robi psf200, mix, B3 (39%) and B1 (33%). |
| Connected DRX | Connected DRX | drx_RetransmissionTimer | psf8 [163, 100%] | psf8 [508, 100%] | Same value. Mix: Robi B3, GP B1. |
| Connected DRX | Connected DRX | longDRX_CycleStartOffset | sf320 [96, 59%] | sf320 [309, 61%] | Same value. Robi mix, B3 (39%) and B1 (32%). GP B1 (64%). |
| Connected DRX | Connected DRX | onDurationTimer | psf200 [95, 58%] | psf2 [296, 58%] | Higher value is Robi psf200, mix, B3 (39%) and B1 (33%). |
| Connected DRX | Connected DRX | shortDRX_Cycle | sf20 [33, 100%] | sf20 [302, 100%] | Same value. Mix: Robi B3, GP B1. |
| MAC | MAC Main Config | maxHARQ_Tx | n8 [153, 62%] | n5 [177, 69%] | Higher value is Robi n8, mix, band not seen (48%) and B3 (33%). |
| MAC | MAC Main Config | periodicBSR_Timer | sf10 [147, 100%] | sf10 [182, 100%] | Same value. Robi mix, band not seen (52%) and B3 (27%). GP band not seen. |
| MAC | MAC Main Config | retxBSR_Timer | sf320 [245, 100%] | sf320 [258, 100%] | Same value. Robi mix, band not seen (40%) and B3 (36%). GP band not seen. |
| MAC | MAC Main Config | timeAlignmentTimerDedicated | infinity [669, 100%] | infinity [1009, 100%] | Same value. Robi B3 (45%). GP mix, B1 (48%) and B3 (25%). |
| MAC | MAC Main Config | ttiBundling | FALSE [224, 91%] | FALSE [258, 100%] | Same value. Robi mix, band not seen (42%) and B3 (33%). GP band not seen. |
| Scheduling request | Scheduling Request | dsr_TransMax | n64 [401, 100%] | n64 [461, 100%] | Same value. Mix: Robi B3, GP B1. |
| Scheduling request | Scheduling Request | sr_ConfigIndex | 5 [48, 12%] | 12 [80, 17%] | Different. Robi B3 (46%). GP mix, band not seen (30%) and B1 (26%). |
| Logical channel | Logical Channel | bucketSizeDuration | ms300 [355, 51%] | ms300 [288, 52%] | Same value. Robi mix, band not seen (47%) and B3 (29%). GP mix, band not seen (51%) and B1 (31%). |
| Logical channel | Logical Channel | logicalChannelGroup | 0 [352, 51%] | 0 [289, 52%] | Same value. Robi mix, band not seen (47%) and B3 (29%). GP mix, band not seen (51%) and B1 (31%). |
| Logical channel | Logical Channel | prioritisedBitRate | kBps8 [441, 64%] | kBps8 [335, 61%] | Same value. Mix: Robi B3, GP B1. |
| Logical channel | Logical Channel | priority | 12 [124, 18%] | 12 [86, 16%] | Same value. Robi mix, band not seen (42%) and B3 (39%). GP B1 (42%). |
| RLC and PDCP | PDCP / RLC UM | discardTimer | infinity [124, 73%] | infinity [72, 47%] | Same value. Robi band not seen. GP band not seen. |
| RLC and PDCP | PDCP / RLC UM | headerCompression | notUsed [125, 73%] | notUsed [107, 70%] | Same value. Robi band not seen. GP band not seen. |
| RLC and PDCP | RLC | maxRetxThreshold | t32 [257, 100%] | t32 [254, 100%] | Same value. Robi band not seen. GP band not seen. |
| RLC and PDCP | RLC | pdcp_SN_Size | len12bits [46, 100%] | len12bits [45, 100%] | Same value. Robi band not seen. GP band not seen. |
| RLC and PDCP | RLC | pollByte | kBinfinity [195, 76%] | kBinfinity [188, 74%] | Same value. Robi band not seen. GP band not seen. |
| RLC and PDCP | RLC | pollPDU | pInfinity [195, 76%] | pInfinity [188, 74%] | Same value. Robi band not seen. GP band not seen. |
| RLC and PDCP | RLC | sn_FieldLength | size10 [190, 100%] | size10 [90, 100%] | Same value. Robi mix, band not seen (46%) and B3 (33%). GP band not seen. |
| RLC and PDCP | RLC | statusReportRequired | TRUE [124, 100%] | TRUE [107, 100%] | Same value. Robi band not seen. GP band not seen. |
| RLC and PDCP | RLC | t_PollRetransmit | ms45 [133, 52%] | ms45 [121, 48%] | Same value. Robi band not seen. GP band not seen. |
| RLC and PDCP | RLC | t_Reordering | ms50 [154, 44%] | ms50 [178, 60%] | Same value. Robi band not seen. GP band not seen. |
| RLC and PDCP | RLC | t_StatusProhibit | ms0 [195, 76%] | ms0 [177, 70%] | Same value. Robi band not seen. GP band not seen. |
| CQI and MIMO | Antenna / TM | antennaPortsCount | an2 [280, 78%] | an4 [284, 56%] | Higher value is GP an4, B41 (61%). |
| CQI and MIMO | Antenna / TM | codebookSubsetRestriction | n2TxAntenna_tm4 [141, 72%] | n4TxAntenna_tm4 [152, 59%] | Different. Robi B3 (36%). GP mix, B41 (44%) and B1 (26%). |
| CQI and MIMO | Antenna / TM | maxLayersMIMO_r10 | fourLayers [88, 100%] | fourLayers [372, 100%] | Same value. Robi mix, B1 (43%) and B3 (42%). GP mix, B41 (35%) and B3 (35%). |
| CQI and MIMO | Antenna / TM | transmissionMode | tm4 [195, 73%] | tm4 [256, 63%] | Same value. Robi B3 (42%). GP mix, B1 (31%) and B41 (28%). |
| CQI and MIMO | Antenna / TM | transmissionMode_r10 | tm4 [346, 95%] | tm4 [439, 74%] | Same value. Mix: Robi B1, GP B3. |
| CQI and MIMO | Antenna / TM | ue_TransmitAntennaSelection | release [633, 100%] | release [1004, 100%] | Same value. Robi mix, B1 (39%) and B3 (25%). GP mix, B41 (34%) and B3 (31%). |
| CQI and MIMO | CQI / PUSCH Dedicated | betaOffset_ACK_Index | 9 [86, 82%] | 9 [68, 100%] | Same value. Robi band not seen. GP band not seen. |
| CQI and MIMO | CQI / PUSCH Dedicated | betaOffset_CQI_Index | 12 [105, 100%] | 12 [68, 100%] | Same value. Robi mix, band not seen (47%) and B3 (28%). GP band not seen. |
| CQI and MIMO | CQI / PUSCH Dedicated | betaOffset_RI_Index | 5 [105, 100%] | 5 [68, 100%] | Same value. Robi mix, band not seen (47%) and B3 (28%). GP band not seen. |
| Carrier Aggregation | Carrier Aggregation (SCell) | dl_Bandwidth_r10 | n75 [201, 56%] | n100 [505, 100%] | Higher value is GP n100, mix, B3 (46%) and B41 (34%). |
| Carrier Aggregation | Carrier Aggregation (SCell) | dl_CarrierFreq_r10 | 426 [201, 56%] | 1600 [234, 46%] | Different. Robi B1 (100%). GP B3 (100%). |
| Carrier Aggregation | Carrier Aggregation (SCell) | phich_Duration | normal [360, 100%] | normal [505, 100%] | Same value. Robi B1 (56%). GP mix, B3 (46%) and B41 (34%). |
| Carrier Aggregation | Carrier Aggregation (SCell) | phich_Resource | one [360, 100%] | one [505, 100%] | Same value. Robi B1 (56%). GP mix, B3 (46%) and B41 (34%). |
| RACH and PRACH | RACH Common | prach_ConfigIndex | 6 [304, 80%] | 6 [389, 80%] | Same value. Mix: Robi B3, GP B1. |
| RACH and PRACH | RACH Common | prach_FreqOffset | 7 [347, 92%] | 7 [247, 51%] | Same value. Mix: Robi B3, GP B1. |
| RACH and PRACH | RACH Common | rootSequenceIndex | 498 [32, 8%] | 18 [42, 9%] | Different. Robi mix, B3 (53%) and B1 (47%). GP B1 (50%). |
| SRS | SRS | ackNackSRS_SimultaneousTransmission | TRUE [12, 100%] | TRUE [86, 100%] | Same value. Both mostly B41. |
| SRS | SRS | duration | TRUE [17, 100%] | TRUE [123, 100%] | Same value. Robi mix, band not seen (35%) and B41 (35%). GP mix, band not seen (40%) and B41 (34%). |
| SRS | SRS | freqDomainPosition | 0 [5, 29%] | 12 [38, 31%] | Different. Robi B8 (60%). GP mix, band not seen (42%) and B41 (34%). |
| SRS | SRS | soundingRS_UL_ConfigDedicated | release [134, 89%] | setup [123, 55%] | Different. Robi mix, band not seen (53%) and B3 (30%). GP mix, band not seen (40%) and B41 (34%). |
| SRS | SRS | srs_Bandwidth | bw2 [17, 100%] | bw2 [123, 100%] | Same value. Robi mix, band not seen (35%) and B41 (35%). GP mix, band not seen (40%) and B41 (34%). |
| SRS | SRS | srs_BandwidthConfig | bw0 [12, 100%] | bw0 [66, 77%] | Same value. Both mostly B41. |
| SRS | SRS | srs_HoppingBandwidth | hbw0 [17, 100%] | hbw0 [123, 100%] | Same value. Robi mix, band not seen (35%) and B41 (35%). GP mix, band not seen (40%) and B41 (34%). |
| SRS | SRS | srs_MaxUpPts | true [12, 100%] | true [66, 100%] | Same value. Both mostly B41. |
| SRS | SRS | srs_SubframeConfig | sc0 [12, 100%] | sc0 [66, 77%] | Same value. Both mostly B41. |
| SRS | SRS | transmissionComb | 0 [11, 65%] | 1 [65, 53%] | Different. Robi mix, band not seen (45%) and B8 (36%). GP mix, band not seen (37%) and B41 (35%). |
| Security | Security | cipheringAlgorithm | eea2 [301, 100%] | eea2 [304, 100%] | Same value. Mix: Robi B3, GP B1. |
| Security | Security | handoverType | intraLTE [314, 100%] | intraLTE [362, 100%] | Same value. Mix: Robi B3, GP B1. |
| Security | Security | integrityProtAlgorithm | eia2 [301, 100%] | eia2 [304, 100%] | Same value. Mix: Robi B3, GP B1. |
| Security | Security | keyChangeIndicator | FALSE [314, 100%] | FALSE [362, 100%] | Same value. Mix: Robi B3, GP B1. |
| Security | Security | nextHopChainingCount | 0 [89, 28%] | 2 [77, 21%] | Different. Robi mix, band not seen (57%) and B3 (28%). GP B1 (43%). |
| RRC release | RRC Release | bandIndicator | dcs1800 [5, 100%] | dcs1800 [15, 100%] | Same value. Both mostly GERAN. |
| RRC release | RRC Release | redirectedCarrierInfo | geran [5, 100%] | geran [2, 100%] | Same value. Robi B1 (40%). GP mix, band not seen (50%) and B1 (50%). |
| RRC release | RRC Release | releaseCause | other [52, 100%] | other [46, 100%] | Same value. Robi B3 (40%). GP band not seen. |
| Others | Other RRC | ackNackRepetition | release [147, 100%] | release [182, 100%] | Same value. Robi mix, band not seen (52%) and B3 (27%). GP band not seen. |
| Others | Other RRC | soundingRS_UL_ConfigCommon | release [367, 97%] | release [399, 82%] | Same value. Mix: Robi B3, GP B1. |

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
