# cooldown-proof matrix

Generated: 2026-12-27T04:42:59.210495+00:00  
Run: 1  
Status: completed  
Total cases: 2

## Summary

Status: `known_bug`=2

Classification: `known_bug`=2

| Manager | Version | Total | Matched | Violation | Known bug | Error |
|---|---|---:|---:|---:|---:|---:|
| bun | 1.3.14 | 1 | 0 | 0 | 1 | 0 |
| pnpm | 10.17.0 | 1 | 0 | 0 | 1 | 0 |

## Findings and exemptions

| Case | Manager | Dimension | Status | Classification | Expected | Actual | Detail | Source |
|---|---|---|---|---|---|---|---|---|
| known-bun-1.3.14-bunx-flag | bun | known-bug | known_bug | known_bug | fail | rc=0; stdout=1.1.0 | expected failure, got rc=0 | https://github.com/oven-sh/bun/issues/30748 — Historical known-bug reproduction using oven/bun:1.3.14; flag accepted but ignored. |
| known-pnpm-10.17.0-workspace | pnpm | known-bug | known_bug | known_bug | demo==1.1.0 | rc=0; demo==1.2.0 | expected demo==1.1.0, found ['1.2.0'] | https://github.com/pnpm/pnpm/issues/10008 — Historical known-bug reproduction using cooldown-proof-node-pnpm10:dev (pnpm 10.17.0). |

## Full matrix

| Case | Manager | Dimension | Status | Classification | Expected | Actual |
|---|---|---|---|---|---|---|
| known-bun-1.3.14-bunx-flag | bun | known-bug | known_bug | known_bug | fail | rc=0; stdout=1.1.0 |
| known-pnpm-10.17.0-workspace | pnpm | known-bug | known_bug | known_bug | demo==1.1.0 | rc=0; demo==1.2.0 |
