# L3 REPORT FOR MYMENSINGH — data v3

Robi vs Grameenphone from Layer-3_Mymensingh_Data.zip. Robi files: 1.txt, 2.txt. GP files: 1_gp.txt, 2_gp.txt.
The target is the difference, not alignment.
Robi Band value and GP Band Value use the same value lines as the value cells. Each band line repeats that value, then the bands and shares seen with that value.

Robi messages: 10,104. GP messages: 13,830.
251 parameters were audited. 69 are not the same dominant value.

## Where Robi has scope

- Idle search: Robi s-NonIntraSearch is 54 dB, GP is 10 dB. Highest gap on B1 and B3 (44 dB).
- RRC setup timer: Robi t300 is 1000 ms, GP is 200 ms. Highest gap on B1 and B3.
- RACH power: Robi deltaPreambleMsg3 is 0 dB, GP is 8 dB, on B1, B3, and B41.
- Serving priority on B41: Robi 4, GP 6.
- B41 power: GP uses PB 0, PA dB0, ref 11 dBm. Robi stays PB 1, PA dB_3, ref 15 dBm.
- Connected DRX: longer on Robi (onDurationTimer psf200 vs GP psf2).

| Section | Parameters | Different | Robi only | GP only | Same |
| --- | ---: | ---: | ---: | ---: | ---: |
| Power | 28 | 1 | 0 | 0 | 27 |
| Mobility | 74 | 19 | 6 | 1 | 48 |
| Idle mode | 78 | 18 | 14 | 1 | 45 |
| Frame structure | 9 | 1 | 0 | 0 | 8 |
| Connected DRX | 6 | 2 | 0 | 0 | 4 |
| MAC | 5 | 0 | 0 | 0 | 5 |
| Scheduling request | 2 | 0 | 0 | 0 | 2 |
| Logical channel | 4 | 0 | 0 | 0 | 4 |
| RLC and PDCP | 9 | 0 | 0 | 0 | 9 |
| CQI and MIMO | 9 | 0 | 0 | 0 | 9 |
| Carrier Aggregation | 4 | 1 | 0 | 0 | 3 |
| RACH and PRACH | 3 | 2 | 0 | 0 | 1 |
| SRS | 10 | 0 | 0 | 0 | 10 |
| Security | 5 | 1 | 0 | 0 | 4 |
| RRC release | 3 | 0 | 0 | 2 | 1 |
| Others | 2 | 0 | 0 | 0 | 2 |

## Main settings

- Power / UL Power Control / p0_NominalPUSCH: Robi -67 dBm  [163, 100%] (-67 dBm  →  B1 [69, 42%], B3 [62, 38%], B41 [31, 19%]); GP -67 dBm  [261, 99%] (-67 dBm  →  B1 [108, 41%], B3 [75, 29%], B41 [75, 29%]); Same (dominant)
- Power / UL Power Control / p0_NominalPUCCH: Robi -115 dBm  [163, 100%] (-115 dBm  →  B1 [69, 42%], B3 [62, 38%], B41 [31, 19%]); GP -115 dBm  [263, 100%] (-115 dBm  →  B1 [108, 41%], B41 [77, 29%], B3 [75, 29%]); Same (dominant)
- Power / UL Power Control / alpha: Robi al07  [163, 100%] (al07  →  B1 [69, 42%], B3 [62, 38%], B41 [31, 19%]); GP al07  [222, 84%] (al07  →  B1 [108, 49%], B3 [75, 34%], B41 [36, 16%]); Same (dominant)
- Power / PDSCH / RS Power / referenceSignalPower: Robi 18 dBm  [301, 77%] (18 dBm  →  B1 [147, 49%], B3 [139, 46%], B41 [14, 5%]); GP 18 dBm  [334, 63%] (18 dBm  →  B3 [169, 51%], B1 [162, 49%], B28 [2, 1%]); Same (dominant)
- Power / PDSCH / RS Power / p_a: Robi dB_3  [199, 86%] (dB_3  →  B3 [77, 39%], B41 [71, 36%], B1 [48, 24%]); GP dB_3  [164, 58%] (dB_3  →  B3 [91, 55%], B1 [44, 27%], band not seen [21, 13%]); Same (dominant)
- Power / PDSCH / RS Power / p_b: Robi 1  [320, 82%] (1  →  B3 [118, 37%], B1 [102, 32%], B41 [99, 31%]); GP 1  [334, 63%] (1  →  B3 [169, 51%], B1 [162, 49%], B28 [2, 1%]); Same (dominant)
- Idle mode / Intra-freq / Serving Reselection (SIB1/SIB3) / s_NonIntraSearch: Robi 27 → 54 dB  [114, 70%] (27 → 54 dB  →  B3 [62, 54%], B1 [51, 45%], band not seen [1, 1%]); GP 5 → 10 dB  [150, 62%] (5 → 10 dB  →  B1 [93, 62%], B3 [56, 37%], band not seen [1, 1%]); Different
- Idle mode / Intra-freq / Serving Reselection (SIB1/SIB3) / s_IntraSearch: Robi 31 → 62 dB  [142, 87%] (31 → 62 dB  →  B3 [62, 44%], B1 [51, 36%], B41 [28, 20%]); GP 29 → 58 dB  [243, 100%] (29 → 58 dB  →  B1 [106, 44%], B3 [71, 29%], B41 [63, 26%]); Different
- Idle mode / Intra-freq / Serving Reselection (SIB1/SIB3) / q_RxLevMin: Robi -64 → -128 dBm  [327, 91%] (-64 → -128 dBm  →  B3 [140, 43%], B1 [109, 33%], B41 [76, 23%]); GP -64 → -128 dBm  [532, 100%] (-64 → -128 dBm  →  B1 [237, 45%], B3 [147, 28%], B41 [142, 27%]); Same (dominant)
- Idle mode / Intra-freq / Serving Reselection (SIB1/SIB3) / threshServingLow: Robi 6 → 12 dB  [143, 88%] (6 → 12 dB  →  B3 [62, 43%], B1 [51, 36%], B41 [29, 20%]); GP 3 → 6 dB  [150, 62%] (3 → 6 dB  →  B1 [93, 62%], B3 [56, 37%], band not seen [1, 1%]); Different
- Idle mode / UE Timers & Constants (SIB2) / t300: Robi ms1000  [163, 100%] (ms1000  →  B1 [69, 42%], B3 [62, 38%], B41 [31, 19%]); GP ms200  [171, 70%] (ms200  →  B1 [97, 57%], B3 [71, 42%], B28 [2, 1%]); Different
- Idle mode / Paging / SI Scheduling / defaultPagingCycle: Robi rf128  [132, 81%] (rf128  →  B1 [58, 44%], B3 [43, 33%], B41 [31, 23%]); GP rf128  [243, 100%] (rf128  →  B1 [106, 44%], B3 [71, 29%], B41 [63, 26%]); Same (dominant)
- Idle mode / Intra-freq / Serving Reselection (SIB1/SIB3) / cellReselectionPriority: Robi 5  [132, 81%] (5  →  B1 [69, 52%], B3 [62, 47%], band not seen [1, 1%]); GP 6  [241, 99%] (6  →  B1 [106, 44%], B3 [71, 29%], B41 [63, 26%]); Different
- Idle mode / Inter-freq Reselection (SIB5) / threshX_High: Robi 7 → 14 dB  [820, 72%] (7 → 14 dB  →  B41 [483, 59%], B8 [166, 20%], B1 [91, 11%]); GP 11 → 22 dB  [521, 47%] (11 → 22 dB  →  B41 [473, 91%], B1 [28, 5%], B8 [13, 2%]); Different
- Idle mode / Inter-freq Reselection (SIB5) / threshX_Low: Robi 7 → 14 dB  [801, 70%] (7 → 14 dB  →  B41 [483, 60%], B8 [147, 18%], B1 [91, 11%]); GP 11 → 22 dB  [420, 38%] (11 → 22 dB  →  B41 [189, 45%], B1 [110, 26%], B3 [108, 26%]); Different
- Mobility / Event A3 (HO) / a3_Offset: Robi -30 → -15 dB  [88, 34%] (-30 → -15 dB  →  B3 [38, 43%], band not seen [36, 41%], B1 [12, 14%]); GP -30 → -15 dB  [272, 43%] (-30 → -15 dB  →  band not seen [114, 42%], B41 [76, 28%], B1 [44, 16%]); Same (dominant)
- Mobility / Event A1 / threshold_RSRP: Robi 22 → -118 dBm  [83, 29%] (22 → -118 dBm  →  B3 [36, 43%], B1 [29, 35%], B41 [15, 18%]); GP 0 → -140 dBm  [191, 28%] (0 → -140 dBm  →  band not seen [99, 52%], B41 [45, 24%], B1 [30, 16%]); Different
- Mobility / Event A2 / threshold_RSRP: Robi 15 → -125 dBm  [200, 43%] (15 → -125 dBm  →  B1 [79, 40%], B3 [59, 30%], B41 [36, 18%]); GP 21 → -119 dBm  [233, 31%] (21 → -119 dBm  →  B1 [142, 61%], B3 [69, 30%], band not seen [20, 9%]); Different
- Mobility / Event A4 / threshold_RSRP: Robi 16 → -124 dBm  [58, 84%] (16 → -124 dBm  →  B41 [25, 43%], B3 [25, 43%], B1 [6, 10%]); GP 24 → -116 dBm  [63, 53%] (24 → -116 dBm  →  band not seen [32, 51%], B3 [18, 29%], B1 [12, 19%]); Different
- Mobility / Event A5 / threshold_RSRP: Robi 97 → -43 dBm  [54, 50%] (97 → -43 dBm  →  band not seen [26, 48%], B3 [17, 31%], B1 [10, 19%]); GP 97 → -43 dBm  [186, 49%] (97 → -43 dBm  →  band not seen [82, 44%], B41 [57, 31%], B1 [27, 15%]); Same (dominant)
- Frame structure / TDD UL/DL configuration — SCell / subframeAssignment: Robi sa2  [65, 100%] (sa2  →  B41 [65, 100%]); GP sa2  [95, 100%] (sa2  →  B41 [95, 100%]); Same (dominant)
- Frame structure / TDD UL/DL configuration — SIB / subframeAssignment: Robi sa2  [52, 100%] (sa2  →  B41 [52, 100%]); GP sa2  [79, 100%] (sa2  →  B41 [79, 100%]); Same (dominant)
- Frame structure / TDD UL/DL configuration — handover / subframeAssignment: Robi sa2  [24, 100%] (sa2  →  B41 [24, 100%]); GP sa2  [58, 100%] (sa2  →  B41 [58, 100%]); Same (dominant)
- Frame structure / Special subframe — SCell / specialSubframePatterns: Robi ssp7  [64, 98%] (ssp7  →  B41 [64, 100%]); GP ssp7  [77, 81%] (ssp7  →  B41 [77, 100%]); Same (dominant)
- Frame structure / Special subframe — SIB / specialSubframePatterns: Robi ssp7  [52, 100%] (ssp7  →  B41 [52, 100%]); GP ssp7  [63, 80%] (ssp7  →  B41 [63, 100%]); Same (dominant)
- Frame structure / Special subframe — handover / specialSubframePatterns: Robi ssp7  [24, 100%] (ssp7  →  B41 [24, 100%]); GP ssp7  [48, 83%] (ssp7  →  B41 [48, 100%]); Same (dominant)
- Frame structure / Cyclic prefix — SIB / ul_CyclicPrefixLength: Robi len1  [163, 100%] (len1  →  B1 [69, 42%], B3 [62, 38%], B41 [31, 19%]); GP len1  [243, 100%] (len1  →  B1 [106, 44%], B3 [71, 29%], B41 [63, 26%]); Same (dominant)
- Frame structure / Cyclic prefix — handover / ul_CyclicPrefixLength: Robi len1  [109, 100%] (len1  →  B3 [45, 41%], B1 [40, 37%], B41 [24, 22%]); GP len1  [197, 100%] (len1  →  B1 [88, 45%], B41 [58, 29%], B3 [49, 25%]); Same (dominant)
- Security / Security / cipheringAlgorithm: Robi eea2  [84, 100%] (eea2  →  band not seen [30, 36%], B1 [23, 27%], B3 [23, 27%]); GP eea2  [135, 100%] (eea2  →  B1 [53, 39%], band not seen [50, 37%], B3 [19, 14%]); Same (dominant)
- Security / Security / integrityProtAlgorithm: Robi eia2  [84, 100%] (eia2  →  band not seen [30, 36%], B1 [23, 27%], B3 [23, 27%]); GP eia2  [135, 100%] (eia2  →  B1 [53, 39%], band not seen [50, 37%], B3 [19, 14%]); Same (dominant)
- Connected DRX / Connected DRX / onDurationTimer: Robi psf200  [34, 47%] (psf200  →  B3 [13, 38%], B1 [11, 32%], B41 [6, 18%]); GP psf2  [183, 99%] (psf2  →  B1 [103, 56%], B3 [67, 37%], band not seen [11, 6%]); Different
- Connected DRX / Connected DRX / drx_InactivityTimer: Robi psf200  [34, 47%] (psf200  →  B3 [13, 38%], B1 [11, 32%], B41 [6, 18%]); GP psf80  [183, 99%] (psf80  →  B1 [103, 56%], B3 [67, 37%], band not seen [11, 6%]); Different
- CQI and MIMO / Antenna / TM / antennaPortsCount: Robi an2  [111, 55%] (an2  →  B3 [47, 42%], B41 [33, 30%], B1 [31, 28%]); GP an2  [131, 57%] (an2  →  B3 [62, 47%], B1 [37, 28%], B41 [32, 24%]); Same (dominant)

## Event profiles

Event A3:
- Robi most common (74 of 258): a3_Offset=2; hysteresis=2; timeToTrigger=ms320; triggerQuantity=rsrp; maxReportCells=4; reportInterval=ms240; reportAmount=infinity
- GP most common (137 of 629): a3_Offset=2; hysteresis=2; timeToTrigger=ms320; triggerQuantity=rsrp; maxReportCells=4; reportInterval=ms240; reportAmount=infinity

Event A4:
- Robi most common (58 of 69): threshold_RSRP=16; hysteresis=2; timeToTrigger=ms640; triggerQuantity=rsrp; maxReportCells=8; reportInterval=ms5120; reportAmount=r1
- GP most common (57 of 119): threshold_RSRP=24; hysteresis=2; timeToTrigger=ms640; triggerQuantity=rsrp; maxReportCells=4; reportInterval=ms240; reportAmount=infinity

SIB7 GERAN q-RxLevMin and threshX are in IRAT GERAN, not in the LTE serving or inter-frequency rows. GERAN q-RxLevMin 0 maps to −115 dBm.
