# Changelog Directory

This directory is a convenience location for per-account changelogs.

> **Note**: Changelogs are automatically generated inside each account's `v2/` directory when Pipeline B runs. This directory can be used for aggregated or cross-account changelog summaries.

## Auto-generated changelogs

Located at:
```
outputs/accounts/<account_id>/v2/changelog.md   # Human-readable
outputs/accounts/<account_id>/v2/changelog.json  # Machine-readable
```

## Format

Each changelog contains:
- Account ID and company name
- Timestamp of the transition
- Summary table (added / modified / removed counts)
- Per-field breakdown with before/after values and reasons
