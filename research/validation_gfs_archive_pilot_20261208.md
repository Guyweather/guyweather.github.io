# NOAA GFS archive pilot — 2026-12-08

Verified GitHub Actions run [47975990781](https://github.com/Guyweather/guyweather.github.io/actions/runs/47975990781), job 147173363443, artifact 16130166572. All 12 index requests returned HTTP 200 and 743 records; all 12 passed independent log checks for issuance and six expected field matches including the preceding six-hour APCP interval.

| Issue UTC | Lead hours | Status | Records | Matched fields |
|---|---:|---:|---:|---:|
| 20240101T00:00Z | 168 | 200 | 743 | 6 |
| 20240101T00:00Z | 192 | 200 | 743 | 6 |
| 20240101T00:00Z | 216 | 200 | 743 | 6 |
| 20240101T00:00Z | 240 | 200 | 743 | 6 |
| 20260101T00:00Z | 168 | 200 | 743 | 6 |
| 20260101T00:00Z | 192 | 200 | 743 | 6 |
| 20260101T00:00Z | 216 | 200 | 743 | 6 |
| 20260101T00:00Z | 240 | 200 | 743 | 6 |
| 20261101T00:00Z | 168 | 200 | 743 | 6 |
| 20261101T00:00Z | 192 | 200 | 743 | 6 |
| 20261101T00:00Z | 216 | 200 | 743 | 6 |
| 20261101T00:00Z | 240 | 200 | 743 | 6 |

## Handoff and issue ledger
- Validation owner: archive index access resolved via public NOAA S3 from free CI after local DNS failures. Next retrieve selected GRIB2 byte ranges (using next index offset minus one), decode grid coordinates and units, extract six registered sites, retain issuance and valid UTC. Check every six-hour interval, not just daily endpoints; do not infer hourly values. Use six-hour APCP rather than cumulative totals; aggregate ERA5 to matching intervals. Confirm wind units and derive magnitude from U/V. Check overlap with existing day 7 data before extension. No continuous coverage or actual grid extraction established yet.
- AI owner: paired real prediction export still required; no promotion until common-sample independent skill and issuance gates pass.
- ET0 owner: coordinate radiation retrieval using same issuance/lead keys; no duplicate archive jobs.
- Integration: retain raw days 8–10 and existing 24 models; no retraining or deployment from this pilot.

## Exact index evidence
```json
[
  {
    "issue": "20240101T00:00Z",
    "lead_hours": 168,
    "url": "https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.20240101/00/atmos/gfs.t00z.pgrb2.0p25.f168.idx",
    "status": 200,
    "records": 743,
    "matches": [
      "581:409300541:d=2024010100:TMP:2 m above ground:168 hour fcst:",
      "584:411882722:d=2024010100:RH:2 m above ground:168 hour fcst:",
      "588:414576704:d=2024010100:UGRD:10 m above ground:168 hour fcst:",
      "589:415533538:d=2024010100:VGRD:10 m above ground:168 hour fcst:",
      "596:419579862:d=2024010100:APCP:surface:162-168 hour acc fcst:",
      "597:419939757:d=2024010100:APCP:surface:0-7 day acc fcst:"
    ]
  },
  {
    "issue": "20240101T00:00Z",
    "lead_hours": 192,
    "url": "https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.20240101/00/atmos/gfs.t00z.pgrb2.0p25.f192.idx",
    "status": 200,
    "records": 743,
    "matches": [
      "581:410773723:d=2024010100:TMP:2 m above ground:192 hour fcst:",
      "584:413353092:d=2024010100:RH:2 m above ground:192 hour fcst:",
      "588:416777447:d=2024010100:UGRD:10 m above ground:192 hour fcst:",
      "589:417737213:d=2024010100:VGRD:10 m above ground:192 hour fcst:",
      "596:421720648:d=2024010100:APCP:surface:186-192 hour acc fcst:",
      "597:422076616:d=2024010100:APCP:surface:0-8 day acc fcst:"
    ]
  },
  {
    "issue": "20240101T00:00Z",
    "lead_hours": 216,
    "url": "https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.20240101/00/atmos/gfs.t00z.pgrb2.0p25.f216.idx",
    "status": 200,
    "records": 743,
    "matches": [
      "581:410893928:d=2024010100:TMP:2 m above ground:216 hour fcst:",
      "584:413601410:d=2024010100:RH:2 m above ground:216 hour fcst:",
      "588:417024692:d=2024010100:UGRD:10 m above ground:216 hour fcst:",
      "589:417980902:d=2024010100:VGRD:10 m above ground:216 hour fcst:",
      "596:422258260:d=2024010100:APCP:surface:210-216 hour acc fcst:",
      "597:422620697:d=2024010100:APCP:surface:0-9 day acc fcst:"
    ]
  },
  {
    "issue": "20240101T00:00Z",
    "lead_hours": 240,
    "url": "https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.20240101/00/atmos/gfs.t00z.pgrb2.0p25.f240.idx",
    "status": 200,
    "records": 743,
    "matches": [
      "581:412705297:d=2024010100:TMP:2 m above ground:240 hour fcst:",
      "584:415278077:d=2024010100:RH:2 m above ground:240 hour fcst:",
      "588:418693490:d=2024010100:UGRD:10 m above ground:240 hour fcst:",
      "589:419649259:d=2024010100:VGRD:10 m above ground:240 hour fcst:",
      "596:423656727:d=2024010100:APCP:surface:234-240 hour acc fcst:",
      "597:424024164:d=2024010100:APCP:surface:0-10 day acc fcst:"
    ]
  },
  {
    "issue": "20260101T00:00Z",
    "lead_hours": 168,
    "url": "https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.20260101/00/atmos/gfs.t00z.pgrb2.0p25.f168.idx",
    "status": 200,
    "records": 743,
    "matches": [
      "581:416822854:d=2026010100:TMP:2 m above ground:168 hour fcst:",
      "584:419437176:d=2026010100:RH:2 m above ground:168 hour fcst:",
      "588:422503913:d=2026010100:UGRD:10 m above ground:168 hour fcst:",
      "589:423467668:d=2026010100:VGRD:10 m above ground:168 hour fcst:",
      "596:427487702:d=2026010100:APCP:surface:162-168 hour acc fcst:",
      "597:427838024:d=2026010100:APCP:surface:0-7 day acc fcst:"
    ]
  },
  {
    "issue": "20260101T00:00Z",
    "lead_hours": 192,
    "url": "https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.20260101/00/atmos/gfs.t00z.pgrb2.0p25.f192.idx",
    "status": 200,
    "records": 743,
    "matches": [
      "581:410835659:d=2026010100:TMP:2 m above ground:192 hour fcst:",
      "584:413820384:d=2026010100:RH:2 m above ground:192 hour fcst:",
      "588:417255448:d=2026010100:UGRD:10 m above ground:192 hour fcst:",
      "589:418216333:d=2026010100:VGRD:10 m above ground:192 hour fcst:",
      "596:422310397:d=2026010100:APCP:surface:186-192 hour acc fcst:",
      "597:422663010:d=2026010100:APCP:surface:0-8 day acc fcst:"
    ]
  },
  {
    "issue": "20260101T00:00Z",
    "lead_hours": 216,
    "url": "https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.20260101/00/atmos/gfs.t00z.pgrb2.0p25.f216.idx",
    "status": 200,
    "records": 743,
    "matches": [
      "581:405322449:d=2026010100:TMP:2 m above ground:216 hour fcst:",
      "584:408285561:d=2026010100:RH:2 m above ground:216 hour fcst:",
      "588:411334266:d=2026010100:UGRD:10 m above ground:216 hour fcst:",
      "589:412291408:d=2026010100:VGRD:10 m above ground:216 hour fcst:",
      "596:416585086:d=2026010100:APCP:surface:210-216 hour acc fcst:",
      "597:416940220:d=2026010100:APCP:surface:0-9 day acc fcst:"
    ]
  },
  {
    "issue": "20260101T00:00Z",
    "lead_hours": 240,
    "url": "https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.20260101/00/atmos/gfs.t00z.pgrb2.0p25.f240.idx",
    "status": 200,
    "records": 743,
    "matches": [
      "581:413470766:d=2026010100:TMP:2 m above ground:240 hour fcst:",
      "584:416448393:d=2026010100:RH:2 m above ground:240 hour fcst:",
      "588:419511324:d=2026010100:UGRD:10 m above ground:240 hour fcst:",
      "589:420472909:d=2026010100:VGRD:10 m above ground:240 hour fcst:",
      "596:424804157:d=2026010100:APCP:surface:234-240 hour acc fcst:",
      "597:425159417:d=2026010100:APCP:surface:0-10 day acc fcst:"
    ]
  },
  {
    "issue": "20261101T00:00Z",
    "lead_hours": 168,
    "url": "https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.20261101/00/atmos/gfs.t00z.pgrb2.0p25.f168.idx",
    "status": 200,
    "records": 743,
    "matches": [
      "581:417448218:d=2026110100:TMP:2 m above ground:168 hour fcst:",
      "584:420039210:d=2026110100:RH:2 m above ground:168 hour fcst:",
      "588:422725820:d=2026110100:UGRD:10 m above ground:168 hour fcst:",
      "589:423681624:d=2026110100:VGRD:10 m above ground:168 hour fcst:",
      "596:427829067:d=2026110100:APCP:surface:162-168 hour acc fcst:",
      "597:428192796:d=2026110100:APCP:surface:0-7 day acc fcst:"
    ]
  },
  {
    "issue": "20261101T00:00Z",
    "lead_hours": 192,
    "url": "https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.20261101/00/atmos/gfs.t00z.pgrb2.0p25.f192.idx",
    "status": 200,
    "records": 743,
    "matches": [
      "581:418621337:d=2026110100:TMP:2 m above ground:192 hour fcst:",
      "584:421131412:d=2026110100:RH:2 m above ground:192 hour fcst:",
      "588:423816525:d=2026110100:UGRD:10 m above ground:192 hour fcst:",
      "589:424772168:d=2026110100:VGRD:10 m above ground:192 hour fcst:",
      "596:428899559:d=2026110100:APCP:surface:186-192 hour acc fcst:",
      "597:429261141:d=2026110100:APCP:surface:0-8 day acc fcst:"
    ]
  },
  {
    "issue": "20261101T00:00Z",
    "lead_hours": 216,
    "url": "https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.20261101/00/atmos/gfs.t00z.pgrb2.0p25.f216.idx",
    "status": 200,
    "records": 743,
    "matches": [
      "581:418426818:d=2026110100:TMP:2 m above ground:216 hour fcst:",
      "584:421400769:d=2026110100:RH:2 m above ground:216 hour fcst:",
      "588:424436401:d=2026110100:UGRD:10 m above ground:216 hour fcst:",
      "589:425392467:d=2026110100:VGRD:10 m above ground:216 hour fcst:",
      "596:429480158:d=2026110100:APCP:surface:210-216 hour acc fcst:",
      "597:429836428:d=2026110100:APCP:surface:0-9 day acc fcst:"
    ]
  },
  {
    "issue": "20261101T00:00Z",
    "lead_hours": 240,
    "url": "https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.20261101/00/atmos/gfs.t00z.pgrb2.0p25.f240.idx",
    "status": 200,
    "records": 743,
    "matches": [
      "581:415907063:d=2026110100:TMP:2 m above ground:240 hour fcst:",
      "584:418885644:d=2026110100:RH:2 m above ground:240 hour fcst:",
      "588:421925043:d=2026110100:UGRD:10 m above ground:240 hour fcst:",
      "589:422883336:d=2026110100:VGRD:10 m above ground:240 hour fcst:",
      "596:427149211:d=2026110100:APCP:surface:234-240 hour acc fcst:",
      "597:427508404:d=2026110100:APCP:surface:0-10 day acc fcst:"
    ]
  }
]
```
