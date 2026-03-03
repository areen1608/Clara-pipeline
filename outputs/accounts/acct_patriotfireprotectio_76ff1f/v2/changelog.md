# Changelog: Patriot Fire Protection
**Account ID**: acct_patriotfireprotectio_76ff1f
**Date**: 2026-03-04 00:04:43
**Transition**: v1 (demo) -> v2 (onboarding)

---

## Summary

| Change Type | Count |
|-------------|-------|
| Added       | 0 |
| Modified    | 10 |
| Removed     | 0 |
| **Total**   | **10** |

## Modified Fields

### `after_hours_flow_summary`
- **Before**: Take caller information and follow up next business day
- **After**: a message with details
- **Reason**: Business hours confirmed/updated during onboarding

### `call_transfer_rules.failure_action`
- **Before**: *Not set*
- **After**: after 30 seconds, take a message
- **Reason**: Previously unknown, now confirmed during onboarding

### `emergency_definition`
- **Before**: sprinkler leak, fire alarm, alarm going off, water damage, fire, someone reports water damage from a sprinkler system
- **After**: sprinkler leak, fire alarm, alarm going off, water damage, fire, someone reports water damage from a sprinkler system, smoke, that
- **Reason**: Updated with confirmed information from onboarding

### `emergency_routing_rules.fallback`
- **Before**: *Not set*
- **After**: after 45 seconds, try the backup at 704-555-0288
- **Reason**: Previously unknown, now confirmed during onboarding

### `non_emergency_routing_rules.fallback`
- **Before**: *Not set*
- **After**: after 45 seconds, try the backup at 704-555-0288
- **Reason**: Previously unknown, now confirmed during onboarding

### `non_emergency_routing_rules.primary_action`
- **Before**: *Not set*
- **After**: and send a text to both numbers
- **Reason**: Previously unknown, now confirmed during onboarding

### `notes`
- **Before**: Extracted from demo call transcript via rule-based parser.
- **After**: Extracted from onboarding call transcript via rule-based parser.
- **Reason**: Updated based on new information

### `office_address`
- **Before**: *Not set*
- **After**: 540 Dowd Street, Charlotte, NC 28208
- **Reason**: Previously unknown, now confirmed during onboarding

### `office_hours_flow_summary`
- **Before**: Transfer to office line; if no answer, take a message
- **After**: our main line at 704-555-0100
- **Reason**: Business hours confirmed/updated during onboarding

### `questions_or_unknowns`
- **Before**: Emergency routing/escalation path not specified, Office address not provided, Transfer timeout not explicitly stated (using 30s default)
- **After**: *Empty list*
- **Reason**: Updated with confirmed information from onboarding

