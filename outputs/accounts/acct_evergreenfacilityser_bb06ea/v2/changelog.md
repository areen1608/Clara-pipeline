# Changelog: Unknown Company
**Account ID**: acct_evergreenfacilityser_bb06ea
**Date**: 2026-03-04 18:56:24
**Transition**: v1 (demo) -> v2 (onboarding)

---

## Summary

| Change Type | Count |
|-------------|-------|
| Added       | 0 |
| Modified    | 6 |
| Removed     | 0 |
| **Total**   | **6** |

## Modified Fields

### `company_name`
- **Before**: Evergreen Facility Services
- **After**: Unknown Company
- **Reason**: Updated with confirmed information from onboarding

### `emergency_definition`
- **Before**: gas leak, no heat, power outage, life safety, fire, flood
- **After**: gas leak, no heat, power outage, life safety, fire, flood, flooding, gas leaks, elevator entrapment, no heat below freezing, power outages, and fire-related issues
- **Reason**: Updated with confirmed information from onboarding

### `emergency_routing_rules.primary_action`
- **Before**: our dispatch at 206-555-0438
- **After**: dispatch
- **Reason**: Updated with confirmed information from onboarding

### `non_emergency_routing_rules.primary_action`
- **Before**: and mark it as urgent
- **After**:  mark urgent, and text the number
- **Reason**: Updated with confirmed information from onboarding

### `notes`
- **Before**: Extracted from demo call transcript via rule-based parser.
- **After**: Extracted from onboarding call transcript via rule-based parser.
- **Reason**: Updated based on new information

### `questions_or_unknowns`
- **Before**: Office address not provided, Transfer timeout not explicitly stated (using 30s default)
- **After**: Company name still undetermined, Office address not provided
- **Reason**: Updated with confirmed information from onboarding

