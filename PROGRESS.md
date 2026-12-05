# Guyana Weather with AI — Project progress

**30% complete (3 of 10 milestones)**

`███░░░░░░░` 30%

Updated December 5, 2026 (02:39 Guyana time, latest completed download log). Equal milestone weights; this is not an estimate of time or computational work remaining.

| Milestone | Status |
|---|---|
| Public website development | Complete |
| 40-location configuration | Complete |
| Six candidate model architectures implemented | Complete (code only) |
| Historical data collection | 405 / 1,400 location-month batches processed (28.9%); coverage QC pending |
| Data preprocessing and quality control | Pending verification |
| Train 24 candidate models | Pending |
| Independent validation and selection | Pending |
| Validated AI website integration | Pending |
| Automated six-hour forecast updates | Pending |
| Operational testing and monitoring | Pending |

Run 3 reached 405 distinct location-month batches (11 full locations and 20 months for Buxton). The job was cancelled near its execution limit; GitHub confirmed a 9,642,434-byte checkpoint cache was saved. No fitted model artifacts were produced. Batch completion does not establish valid or complete hourly coverage.

[Run 3 logs](https://github.com/Guyweather/guyweather.github.io/actions/runs/47457101217)

[Training workflows](https://github.com/Guyweather/guyweather.github.io/actions)

Update this report after verified milestone changes. Count only completed milestones; do not count uploaded training code as fitted models. Keep raw GFS fallback until AI performance and deployment are verified.
