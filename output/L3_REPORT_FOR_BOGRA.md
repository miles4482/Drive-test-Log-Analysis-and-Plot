# L3 REPORT FOR BOGRA — v11

Robi vs Grameenphone parameter comparison, plus on-net VoLTE call setup time for Robi, Grameenphone, and Banglalink.
Call setup time is the caller's SIP INVITE to 180 Ringing. Power stays first on the Comparison sheet.

## Versions

| Version | File | Contents |
| --- | --- | --- |
| v1 | `output/L3_REPORT_FOR_BOGRA_v1.xlsx` | Full list. Sections: Mobility, Power, Idle mode, Others. |
| v2 | `output/L3_REPORT_FOR_BOGRA_v2.xlsx` | Stable settings only, with the idle-search finding. |
| v3 | `output/L3_REPORT_FOR_BOGRA_v3.xlsx` | Full list, named sections, one sheet per section, difference sheets. |
| v4 | `output/L3_REPORT_FOR_BOGRA_v4.xlsx` | Frame structure section for the TDD subframe parameters. |
| v5 | `output/L3_REPORT_FOR_BOGRA_v5.xlsx` | Mapped meaning inside the Robi and GP value cells. |
| v6 | `output/L3_REPORT_FOR_BOGRA_v6.xlsx` | Power first on Comparison and Differences. |
| v7 | `output/L3_REPORT_FOR_BOGRA_v7.xlsx` | VoLTE call setup time and the Robi actions. |
| v8 | `output/L3_REPORT_FOR_BOGRA_v8.xlsx` | Setup time split into segments against Banglalink. |
| v9 | `output/L3_REPORT_FOR_BOGRA_v9.xlsx` | SIB7 GERAN kept out of the LTE idle rows. |
| v10 | `output/L3_REPORT_FOR_BOGRA_v10.xlsx` | Robi Band value and GP Band Value beside each operator value. |
| v11 | `output/L3_REPORT_FOR_BOGRA_v11.xlsx` | Each band line matches the value line beside it. Current. |

250 parameters were audited. 64 are not the same dominant value.
The Summary sheet has the parameter-audit count and where Robi has scope.
Each band line repeats the value, then the bands and shares seen with that value.

## Where Robi has scope

- Idle search: Robi s-NonIntraSearch is 54 dB, GP is 10 dB. Highest gap on B1 and B3 (44 dB).
- RRC setup timer: Robi t300 is 1000 ms, GP is 200 ms. Highest gap on B1 and B3.
- Antenna / TX: Robi is mostly 2Tx, GP is mostly 4Tx. Highest gap on B41.
- Special subframe: Robi ssp7, GP ssp5, on B41.
- Connected DRX: longer on Robi than GP.

## Sections

| Section | Parameters | Different | Robi only | GP only | Same |
| --- | ---: | ---: | ---: | ---: | ---: |
| Power | 28 | 0 | 0 | 0 | 28 |
| Mobility | 76 | 14 | 5 | 2 | 55 |
| Idle mode | 73 | 19 | 9 | 0 | 45 |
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

Open Comparison for the full list. Open VoLTE CST for setup time and VoLTE actions for what to change on Robi. Open Differences for every row that is not the same dominant value.
