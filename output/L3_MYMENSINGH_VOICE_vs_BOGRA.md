# Mymensingh voice L3 — same view as Bogura

Source: `Layer-3_Mymensingh_Voice.zip` only (`1_A`, `1_B`, `2_A`, `2_B`).  
Data zip was not used.

This log is **Robi only** (18,789 messages). There is no Grameenphone in the voice files, so this is **Robi Mymensingh voice vs Robi Bogura** (Bogura v8), not Robi vs GP.

243 parameters. On the same group and parameter, **208** dominant values match Bogura Robi and **21** differ.

## Same as Bogura Robi

| Area | Mymensingh voice (dominant) | Bogura Robi |
| --- | --- | --- |
| Power | p0-NominalPUSCH **−67 dBm**, alpha **0.7**, RS **18 dBm** | Same |
| Idle search | s-NonIntraSearch **54 dB** (75%) | 54 dB |
| Idle low | threshServingLow **12 dB** | 12 dB |
| Intra search | s-IntraSearch **62 dB** | 62 dB |
| q-RxLevMin | **−128 dBm** | −128 dBm |
| t300 | **1000 ms** (100%) | 1000 ms |
| Paging | **rf128** | rf128 |
| Serving priority | **5** | 5 |
| Inter-freq bars | threshX-High / Low **14 / 14 dB** | 14 / 14 dB |
| A3 | offset **1 dB** (42%) | 1 dB |
| A4 | **−124 dBm** (76 of 93, 82%), maxCells 8, interval 5.12 s, amount r1 | −124 dBm (88%) |
| Frame | **sa2**, special subframe **ssp7** | sa2, ssp7 |
| Security | **eea2 / eia2** | eea2 / eia2 |
| Connected DRX | onDuration and inactivity **psf200** | psf200 |

## Where Mymensingh voice differs from Bogura Robi

| Parameter | Mymensingh voice | Bogura Robi |
| --- | --- | --- |
| A1 threshold | **−110 dBm** (23%) | −116 dBm |
| A2 threshold | **−125 dBm** (27%) | −118 dBm |
| Antenna ports | **an4** (55%) | an2 |
| CA SCell bandwidth | **n100** | n75 |
| deltaPreambleMsg3 | **0 dB** | 8 dB |
| SR config index | 12 (weak, 12%) | 5 |
| Meas gap | gp1 more often | gp0 |

A4 **−114 dBm** is present (7 of 93, about 8%), same minority continuous profile as Bogura (maxCells 4, interval 240 ms, amount infinity). It is not the dominant value.

## Voice scope

Each file has about 15 SIP sessions that reach 180 Ringing (INVITE, 183, PRACK, 180, 200, BYE). Sides A and B are both Robi.

## Note

Mymensingh voice Robi uses the same idle policy, A3 offset, A4 −124 dBm, frame (sa2 / ssp7), power, and security as Bogura Robi. The live differences are A1/A2 thresholds, 4Tx vs 2Tx, and SCell bandwidth. GP is not in this voice log.
