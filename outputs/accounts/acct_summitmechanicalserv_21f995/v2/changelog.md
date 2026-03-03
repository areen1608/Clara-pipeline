# Changelog: Unknown Company
**Account ID**: acct_summitmechanicalserv_21f995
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

### `after_hours_flow_summary`
- **Before**: calls go to voicemail and we lose a lot of business; a message with their name, number, address, and what they need
- **After**: collect the info
- **Reason**: Business hours confirmed/updated during onboarding

### `call_transfer_rules.failure_action`
- **Before**: after 45 seconds, take a message
- **After**: or after hours just collect the info
- **Reason**: Updated with confirmed information from onboarding

### `company_name`
- **Before**: Summit Mechanical Services
- **After**: Unknown Company
- **Reason**: Updated with confirmed information from onboarding

### `emergency_routing_rules.fallback`
- **Before**: *Not set*
- **After**: " to that list
- **Reason**: Previously unknown, now confirmed during onboarding

### `integration_constraints`
- **Before**: want your system creating jobs directly in ServiceTrade, for dispatching and job tracking,  We've had bad experiences with automated entries messing up our schedule
- **After**: want your system creating jobs directly in ServiceTrade, for dispatching and job tracking,  We've had bad experiences with automated entries messing up our schedule, create jobs automatically in ServiceTrade. Still applies?, constraint — never create jobs automatically in ServiceTrade, create jobs automatically in ServiceTrade
- **Reason**: Updated with confirmed information from onboarding

### `non_emergency_routing_rules.fallback`
- **Before**: *Not set*
- **After**: " to that list
- **Reason**: Previously unknown, now confirmed during onboarding

### `non_emergency_routing_rules.primary_action`
- **Before**: with their name, number, address, and what they need
- **After**: and text the number you tried plus our general manager at 303-555-0800
- **Reason**: Updated with confirmed information from onboarding

### `notes`
- **Before**: Extracted from demo call transcript via rule-based parser.
- **After**: Extracted from onboarding call transcript via rule-based parser.
- **Reason**: Updated based on new information

### `office_hours_flow_summary`
- **Before**: we've got two people answering, but they can barely keep up; Monday through Friday, 7 AM to 6 PM Mountain time, just try to transfer to our main office line; our main office line
- **After**: if nobody picks up, or after hours just collect the info
- **Reason**: Business hours confirmed/updated during onboarding

### `questions_or_unknowns`
- **Before**: Emergency routing/escalation path not specified, Transfer timeout not explicitly stated (using 30s default)
- **After**: Company name still undetermined, Emergency routing still not defined
- **Reason**: Updated with confirmed information from onboarding

