# Changelog: Guardian Alarm Systems
**Account ID**: acct_guardianalarmsystems_867baf
**Date**: 2026-03-03 21:53:46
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

### `business_hours.days`
- **Before**: Monday - Saturday
- **After**: Monday - Friday
- **Reason**: Updated with confirmed information from onboarding

### `business_hours.timezone`
- **Before**: *Not set*
- **After**: US/Eastern
- **Reason**: Previously unknown, now confirmed during onboarding

### `emergency_definition`
- **Before**: fire alarm, fire
- **After**: fire alarm, fire, that
- **Reason**: Updated with confirmed information from onboarding

### `emergency_routing_rules.fallback`
- **Before**: *Not set*
- **After**: number — 404-555-0322
- **Reason**: Previously unknown, now confirmed during onboarding

### `integration_constraints`
- **Before**: *Empty list*
- **After**: create anything in either system automatically
- **Reason**: Updated with confirmed information from onboarding

### `non_emergency_routing_rules.fallback`
- **Before**: *Not set*
- **After**: number — 404-555-0322
- **Reason**: Previously unknown, now confirmed during onboarding

### `non_emergency_routing_rules.primary_action`
- **Before**: as messages during business hours
- **After**: and also email dispatch@guardianalarm
- **Reason**: Updated with confirmed information from onboarding

### `notes`
- **Before**: Extracted from demo call transcript via rule-based parser.
- **After**: Extracted from onboarding call transcript via rule-based parser.
- **Reason**: Updated based on new information

### `office_hours_flow_summary`
- **Before**:  We're open Monday through Saturday, 8 AM to 6 PM Eastern
- **After**: our dispatch
- **Reason**: Business hours confirmed/updated during onboarding

### `questions_or_unknowns`
- **Before**: Timezone not specified, Emergency routing/escalation path not specified, Office address not provided, Transfer timeout not explicitly stated (using 30s default)
- **After**: Emergency routing still not defined, Office address not provided
- **Reason**: Updated with confirmed information from onboarding

