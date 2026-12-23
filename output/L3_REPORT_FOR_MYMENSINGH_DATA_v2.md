# L3 REPORT FOR MYMENSINGH — data v2

Robi vs Grameenphone from Layer-3_Mymensingh_Data.zip. Robi files: 1.txt, 2.txt. GP files: 1_gp.txt, 2_gp.txt.
The target is the difference, not alignment.
Robi Band value and GP Band Value sit beside each operator value. Serving settings use SIB1 freqBandIndicator. A carrier, SCell, or inter-frequency setting uses that EARFCN.

Robi messages: 10,104. GP messages: 13,830.
Parameters: 251. Rows that differ: 69.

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

- Power / UL Power Control / p0_NominalPUSCH: Robi -67 dBm  [163, 100%] (B1  [68, 42%]); GP -67 dBm  [261, 99%] (B1  [107, 41%]); Same (dominant)
- Power / UL Power Control / p0_NominalPUCCH: Robi -115 dBm  [163, 100%] (B1  [68, 42%]); GP -115 dBm  [263, 100%] (B1  [107, 41%]); Same (dominant)
- Power / UL Power Control / alpha: Robi al07  [163, 100%] (B1  [68, 42%]); GP al07  [222, 84%] (B1  [107, 41%]); Same (dominant)
- Power / PDSCH / RS Power / referenceSignalPower: Robi 18 dBm  [301, 77%] (B1  [146, 38%]); GP 18 dBm  [334, 63%] (B41  [192, 37%]); Same (dominant)
- Power / PDSCH / RS Power / p_a: Robi dB_3  [199, 86%] (B3  [81, 35%]); GP dB_3  [164, 58%] (B41  [103, 37%]); Same (dominant)
- Power / PDSCH / RS Power / p_b: Robi 1  [320, 82%] (B1  [146, 38%]); GP 1  [334, 63%] (B41  [192, 37%]); Same (dominant)
- Idle mode / Intra-freq / Serving Reselection (SIB1/SIB3) / s_NonIntraSearch: Robi 27 → 54 dB  [114, 70%] (B1  [68, 42%]); GP 5 → 10 dB  [150, 62%] (B1  [105, 43%]); Different
- Idle mode / Intra-freq / Serving Reselection (SIB1/SIB3) / s_IntraSearch: Robi 31 → 62 dB  [142, 87%] (B1  [68, 42%]); GP 29 → 58 dB  [243, 100%] (B1  [105, 43%]); Different
- Idle mode / Intra-freq / Serving Reselection (SIB1/SIB3) / q_RxLevMin: Robi -64 → -128 dBm  [327, 91%] (B3  [135, 38%]); GP -64 → -128 dBm  [532, 100%] (B1  [236, 44%]); Same (dominant)
- Idle mode / Intra-freq / Serving Reselection (SIB1/SIB3) / threshServingLow: Robi 6 → 12 dB  [143, 88%] (B1  [68, 42%]); GP 3 → 6 dB  [150, 62%] (B1  [105, 43%]); Different
- Idle mode / UE Timers & Constants (SIB2) / t300: Robi ms1000  [163, 100%] (B1  [68, 42%]); GP ms200  [171, 70%] (B1  [105, 43%]); Different
- Idle mode / Paging / SI Scheduling / defaultPagingCycle: Robi rf128  [132, 81%] (B1  [68, 42%]); GP rf128  [243, 100%] (B1  [105, 43%]); Same (dominant)
- Idle mode / Intra-freq / Serving Reselection (SIB1/SIB3) / cellReselectionPriority: Robi 5  [132, 81%] (B1  [68, 42%]); GP 6  [241, 99%] (B1  [105, 43%]); Different
- Idle mode / Inter-freq Reselection (SIB5) / threshX_High: Robi 7 → 14 dB  [820, 72%] (B41  [571, 50%]); GP 11 → 22 dB  [521, 47%] (B41  [526, 48%]); Different
- Idle mode / Inter-freq Reselection (SIB5) / threshX_Low: Robi 7 → 14 dB  [801, 70%] (B41  [571, 50%]); GP 11 → 22 dB  [420, 38%] (B41  [526, 48%]); Different
- Mobility / Event A3 (HO) / a3_Offset: Robi -30 → -15 dB  [88, 34%] (B3  [103, 40%]); GP -30 → -15 dB  [272, 43%] (B1  [196, 31%]); Same (dominant)
- Mobility / Event A1 / threshold_RSRP: Robi 22 → -118 dBm  [83, 29%] (B3  [110, 39%]); GP 0 → -140 dBm  [191, 28%] (B1  [236, 35%]); Different
- Mobility / Event A2 / threshold_RSRP: Robi 15 → -125 dBm  [200, 43%] (B1  [175, 38%]); GP 21 → -119 dBm  [233, 31%] (B1  [339, 45%]); Different
- Mobility / Event A4 / threshold_RSRP: Robi 16 → -124 dBm  [58, 84%] (B3  [28, 41%]); GP 24 → -116 dBm  [63, 53%] (band not seen  [75, 63%]); Different
- Mobility / Event A5 / threshold_RSRP: Robi 97 → -43 dBm  [54, 50%] (band not seen  [54, 50%]); GP 97 → -43 dBm  [186, 49%] (band not seen  [166, 44%]); Same (dominant)
- Frame structure / TDD UL/DL configuration — SCell / subframeAssignment: Robi sa2  [65, 100%] (B41  [65, 100%]); GP sa2  [95, 100%] (B41  [95, 100%]); Same (dominant)
- Frame structure / TDD UL/DL configuration — SIB / subframeAssignment: Robi sa2  [52, 100%] (B41  [52, 100%]); GP sa2  [79, 100%] (B41  [79, 100%]); Same (dominant)
- Frame structure / TDD UL/DL configuration — handover / subframeAssignment: Robi sa2  [24, 100%] (B41  [24, 100%]); GP sa2  [58, 100%] (B41  [58, 100%]); Same (dominant)
- Frame structure / Special subframe — SCell / specialSubframePatterns: Robi ssp7  [64, 98%] (B41  [65, 100%]); GP ssp7  [77, 81%] (B41  [95, 100%]); Same (dominant)
- Frame structure / Special subframe — SIB / specialSubframePatterns: Robi ssp7  [52, 100%] (B41  [52, 100%]); GP ssp7  [63, 80%] (B41  [79, 100%]); Same (dominant)
- Frame structure / Special subframe — handover / specialSubframePatterns: Robi ssp7  [24, 100%] (B41  [24, 100%]); GP ssp7  [48, 83%] (B41  [58, 100%]); Same (dominant)
- Frame structure / Cyclic prefix — SIB / ul_CyclicPrefixLength: Robi len1  [163, 100%] (B1  [68, 42%]); GP len1  [243, 100%] (B1  [105, 43%]); Same (dominant)
- Frame structure / Cyclic prefix — handover / ul_CyclicPrefixLength: Robi len1  [109, 100%] (B3  [45, 41%]); GP len1  [197, 100%] (B1  [88, 45%]); Same (dominant)
- Security / Security / cipheringAlgorithm: Robi eea2  [84, 100%] (band not seen  [30, 36%]); GP eea2  [135, 100%] (B1  [53, 39%]); Same (dominant)
- Security / Security / integrityProtAlgorithm: Robi eia2  [84, 100%] (band not seen  [30, 36%]); GP eia2  [135, 100%] (B1  [53, 39%]); Same (dominant)
- Connected DRX / Connected DRX / onDurationTimer: Robi psf200  [34, 47%] (B3  [35, 48%]); GP psf2  [183, 99%] (B1  [104, 57%]); Different
- Connected DRX / Connected DRX / drx_InactivityTimer: Robi psf200  [34, 47%] (B3  [35, 48%]); GP psf80  [183, 99%] (B1  [104, 57%]); Different
- CQI and MIMO / Antenna / TM / antennaPortsCount: Robi an2  [111, 55%] (B3  [79, 39%]); GP an2  [131, 57%] (B41  [95, 41%]); Same (dominant)

## Event profiles

Event A3:
- Robi most common (74 of 258): a3_Offset=2; hysteresis=2; timeToTrigger=ms320; triggerQuantity=rsrp; maxReportCells=4; reportInterval=ms240; reportAmount=infinity
- GP most common (137 of 629): a3_Offset=2; hysteresis=2; timeToTrigger=ms320; triggerQuantity=rsrp; maxReportCells=4; reportInterval=ms240; reportAmount=infinity

Event A4:
- Robi most common (58 of 69): threshold_RSRP=16; hysteresis=2; timeToTrigger=ms640; triggerQuantity=rsrp; maxReportCells=8; reportInterval=ms5120; reportAmount=r1
- GP most common (57 of 119): threshold_RSRP=24; hysteresis=2; timeToTrigger=ms640; triggerQuantity=rsrp; maxReportCells=4; reportInterval=ms240; reportAmount=infinity

SIB7 GERAN q-RxLevMin and threshX are in IRAT GERAN, not in the LTE serving or inter-frequency rows. GERAN q-RxLevMin 0 maps to −115 dBm.
