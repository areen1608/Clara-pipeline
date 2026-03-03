# Changelog: Unknown Company
**Account ID**: acct_pacificelectricservi_c60d6b
**Date**: 2026-03-03 21:53:46
**Transition**: v1 (demo) -> v2 (onboarding)

---

## Summary

| Change Type | Count |
|-------------|-------|
| Added       | 0 |
| Modified    | 9 |
| Removed     | 0 |
| **Total**   | **9** |

## Modified Fields

### `after_hours_flow_summary`
- **Before**: a message
- **After**: a message; text all three numbers with the caller's details
- **Reason**: Business hours confirmed/updated during onboarding

### `company_name`
- **Before**: Pacific Electric Services
- **After**: Unknown Company
- **Reason**: Updated with confirmed information from onboarding

### `emergency_definition`
- **Before**: power outage, electrical fire, fire
- **After**: power outage, electrical fire, fire, that
- **Reason**: Updated with confirmed information from onboarding

### `emergency_routing_rules.fallback`
- **Before**: *Not set*
- **After**: after 60 seconds
- **Reason**: Previously unknown, now confirmed during onboarding

### `integration_constraints`
- **Before**: *Empty list*
- **After**: create anything automatically
- **Reason**: Updated with confirmed information from onboarding

### `non_emergency_routing_rules.fallback`
- **Before**: *Not set*
- **After**: after 60 seconds
- **Reason**: Previously unknown, now confirmed during onboarding

### `non_emergency_routing_rules.primary_action`
- **Before**:  Name, number, what they need, and the job site address if they have one
- **After**:  text all three numbers with the caller's details
- **Reason**: Updated with confirmed information from onboarding

### `notes`
- **Before**: Extracted from demo call transcript via rule-based parser.
- **After**: Extracted from onboarding call transcript via rule-based parser.
- **Reason**: Updated based on new information

### `questions_or_unknowns`
- **Before**: Emergency routing/escalation path not specified, Transfer timeout not explicitly stated (using 30s default)
- **After**: Company name still undetermined, Emergency routing still not defined
- **Reason**: Updated with confirmed information from onboarding

