# L3 REPORT FOR MYMENSINGH — voice

Robi vs Grameenphone from Layer-3_Mymensingh_Voice.zip.
The target is the difference, not alignment.

Robi messages: 18,789. GP messages: 22,070.
Parameters: 249. Rows that differ: 68.

| Section | Parameters | Different | Robi only | GP only | Same |
| --- | ---: | ---: | ---: | ---: | ---: |
| Power | 28 | 1 | 0 | 0 | 27 |
| Mobility | 72 | 16 | 2 | 2 | 52 |
| Idle mode | 78 | 18 | 14 | 0 | 46 |
| Frame structure | 9 | 0 | 0 | 0 | 9 |
| Connected DRX | 6 | 3 | 0 | 0 | 3 |
| MAC | 5 | 1 | 0 | 0 | 4 |
| Scheduling request | 2 | 1 | 0 | 0 | 1 |
| Logical channel | 4 | 3 | 0 | 0 | 1 |
| RLC and PDCP | 11 | 3 | 0 | 0 | 8 |
| CQI and MIMO | 9 | 1 | 0 | 0 | 8 |
| Carrier Aggregation | 4 | 1 | 0 | 0 | 3 |
| RACH and PRACH | 3 | 1 | 0 | 0 | 2 |
| SRS | 10 | 1 | 0 | 0 | 9 |
| Security | 5 | 0 | 0 | 0 | 5 |
| RRC release | 1 | 0 | 0 | 0 | 1 |
| Others | 2 | 0 | 0 | 0 | 2 |

## Main settings

- Power / UL Power Control / p0_NominalPUSCH: Robi -67 dBm  [385, 100%]; GP -67 dBm  [499, 100%]; Same (dominant)
- Power / UL Power Control / p0_NominalPUCCH: Robi -115 dBm  [385, 100%]; GP -115 dBm  [499, 100%]; Same (dominant)
- Power / UL Power Control / alpha: Robi al07  [385, 100%]; GP al07  [447, 90%]; Same (dominant)
- Power / PDSCH / RS Power / referenceSignalPower: Robi 18 dBm  [604, 77%]; GP 18 dBm  [723, 67%]; Same (dominant)
- Power / PDSCH / RS Power / p_a: Robi dB_3  [385, 86%]; GP dB_3  [366, 62%]; Same (dominant)
- Power / PDSCH / RS Power / p_b: Robi 1  [637, 81%]; GP 1  [723, 67%]; Same (dominant)
- Idle mode / Intra-freq / Serving Reselection (SIB1/SIB3) / s_NonIntraSearch: Robi 27 → 54 dB  [289, 75%]; GP 5 → 10 dB  [288, 62%]; Different
- Idle mode / Intra-freq / Serving Reselection (SIB1/SIB3) / s_IntraSearch: Robi 31 → 62 dB  [346, 90%]; GP 29 → 58 dB  [461, 100%]; Different
- Idle mode / Intra-freq / Serving Reselection (SIB1/SIB3) / q_RxLevMin: Robi -64 → -128 dBm  [754, 92%]; GP -64 → -128 dBm  [1047, 100%]; Same (dominant)
- Idle mode / Intra-freq / Serving Reselection (SIB1/SIB3) / threshServingLow: Robi 6 → 12 dB  [346, 90%]; GP 3 → 6 dB  [288, 62%]; Different
- Idle mode / UE Timers & Constants (SIB2) / t300: Robi ms1000  [385, 100%]; GP ms200  [338, 73%]; Different
- Idle mode / Paging / SI Scheduling / defaultPagingCycle: Robi rf128  [320, 83%]; GP rf128  [461, 100%]; Same (dominant)
- Idle mode / Intra-freq / Serving Reselection (SIB1/SIB3) / cellReselectionPriority: Robi 5  [325, 84%]; GP 6  [461, 100%]; Different
- Idle mode / Inter-freq Reselection (SIB5) / threshX_High: Robi 7 → 14 dB  [1998, 75%]; GP 11 → 22 dB  [887, 44%]; Different
- Idle mode / Inter-freq Reselection (SIB5) / threshX_Low: Robi 7 → 14 dB  [1961, 74%]; GP 11 → 22 dB  [731, 36%]; Different
- Mobility / Event A3 (HO) / a3_Offset: Robi 2 → 1 dB  [207, 42%]; GP -20 → -10 dB  [340, 37%]; Different
- Mobility / Event A1 / threshold_RSRP: Robi 30 → -110 dBm  [163, 23%]; GP 21 → -119 dBm  [208, 23%]; Different
- Mobility / Event A2 / threshold_RSRP: Robi 15 → -125 dBm  [341, 27%]; GP 21 → -119 dBm  [568, 36%]; Different
- Mobility / Event A4 / threshold_RSRP: Robi 16 → -124 dBm  [76, 82%]; GP 24 → -116 dBm  [36, 73%]; Different
- Mobility / Event A5 / threshold_RSRP: Robi 97 → -43 dBm  [31, 50%]; GP 97 → -43 dBm  [94, 42%]; Same (dominant)
- Frame structure / TDD UL/DL configuration — SCell / subframeAssignment: Robi sa2  [91, 100%]; GP sa2  [208, 100%]; Same (dominant)
- Frame structure / TDD UL/DL configuration — SIB / subframeAssignment: Robi sa2  [80, 100%]; GP sa2  [139, 100%]; Same (dominant)
- Frame structure / TDD UL/DL configuration — handover / subframeAssignment: Robi sa2  [21, 100%]; GP sa2  [91, 100%]; Same (dominant)
- Frame structure / Special subframe — SCell / specialSubframePatterns: Robi ssp7  [91, 100%]; GP ssp7  [175, 84%]; Same (dominant)
- Frame structure / Special subframe — SIB / specialSubframePatterns: Robi ssp7  [80, 100%]; GP ssp7  [126, 91%]; Same (dominant)
- Frame structure / Special subframe — handover / specialSubframePatterns: Robi ssp7  [21, 100%]; GP ssp7  [84, 92%]; Same (dominant)
- Frame structure / Cyclic prefix — SIB / ul_CyclicPrefixLength: Robi len1  [385, 100%]; GP len1  [461, 100%]; Same (dominant)
- Frame structure / Cyclic prefix — handover / ul_CyclicPrefixLength: Robi len1  [220, 100%]; GP len1  [392, 100%]; Same (dominant)
- Security / Security / cipheringAlgorithm: Robi eea2  [202, 100%]; GP eea2  [307, 100%]; Same (dominant)
- Security / Security / integrityProtAlgorithm: Robi eia2  [202, 100%]; GP eia2  [307, 100%]; Same (dominant)
- Connected DRX / Connected DRX / onDurationTimer: Robi psf200  [72, 41%]; GP psf4  [377, 69%]; Different
- Connected DRX / Connected DRX / drx_InactivityTimer: Robi psf200  [72, 41%]; GP psf4  [377, 69%]; Different
- CQI and MIMO / Antenna / TM / antennaPortsCount: Robi an4  [190, 55%]; GP an2  [328, 60%]; Different

## Read these two carefully

Event A3 offset is close on both networks. The most common full handover profile on Robi and on GP is offset 1 dB, hysteresis 1 dB, time to trigger 320 ms, 4 cells, interval 240 ms, amount infinity. GP also has many −10 dB offsets, so the single-field dominant tips to −10 dB by a few samples.

Event A4 is a real gap. Robi dominant is −124 dBm, one report, interval 5.12 s (76 of 93). GP dominant is −116 dBm, continuous reporting, interval 240 ms (36 of 49). The −114 dBm profile is not the dominant value on Robi in this voice log.

SIB7 GERAN q-RxLevMin and threshX are in IRAT GERAN, not in the LTE serving or inter-frequency rows. GERAN q-RxLevMin 0 maps to −115 dBm.
