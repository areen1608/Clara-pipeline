"""
Clara AI Pipeline - Diff Engine
Compares v1 and v2 account memos and generates human-readable changelogs.
Tracks: fields added, modified, removed, and unchanged.
"""

import json
from datetime import datetime
from scripts.utils import get_logger

logger = get_logger("diff_engine")

# ─── Deep Diff ─────────────────────────────────────────────────────────────────

def deep_diff(old: dict, new: dict, path: str = "") -> list:
    """
    Recursively compare two dictionaries and return a list of changes.

    Returns:
        List of dicts with keys: field, change_type, old_value, new_value, reason
    """
    changes = []

    all_keys = set(list(old.keys()) + list(new.keys()))

    for key in sorted(all_keys):
        current_path = f"{path}.{key}" if path else key

        if key not in old:
            changes.append({
                "field": current_path,
                "change_type": "added",
                "old_value": None,
                "new_value": new[key],
                "reason": "New information provided during onboarding"
            })
        elif key not in new:
            changes.append({
                "field": current_path,
                "change_type": "removed",
                "old_value": old[key],
                "new_value": None,
                "reason": "Field removed during onboarding update"
            })
        elif isinstance(old[key], dict) and isinstance(new[key], dict):
            changes.extend(deep_diff(old[key], new[key], current_path))
        elif isinstance(old[key], list) and isinstance(new[key], list):
            if sorted(str(x) for x in old[key]) != sorted(str(x) for x in new[key]):
                changes.append({
                    "field": current_path,
                    "change_type": "modified",
                    "old_value": old[key],
                    "new_value": new[key],
                    "reason": "Updated with confirmed information from onboarding"
                })
        elif old[key] != new[key]:
            # Determine reason
            reason = _infer_reason(key, old[key], new[key])
            changes.append({
                "field": current_path,
                "change_type": "modified",
                "old_value": old[key],
                "new_value": new[key],
                "reason": reason
            })

    return changes


def _infer_reason(field: str, old_val, new_val) -> str:
    """Infer a human-readable reason for a change based on field name and values."""
    if old_val is None and new_val is not None:
        return "Previously unknown, now confirmed during onboarding"
    if field in ("questions_or_unknowns", "notes"):
        return "Updated based on new information"
    if "hours" in field or "time" in field:
        return "Business hours confirmed/updated during onboarding"
    if "emergency" in field:
        return "Emergency procedures clarified during onboarding"
    if "routing" in field or "transfer" in field:
        return "Call routing rules confirmed during onboarding"
    if "constraint" in field or "integration" in field:
        return "Integration constraints updated during onboarding"
    return "Updated with confirmed information from onboarding"

# ─── Changelog Generation ──────────────────────────────────────────────────────

def generate_changelog(old_memo: dict, new_memo: dict, account_id: str = "") -> str:
    """
    Generate a human-readable markdown changelog from v1 to v2 memos.

    Args:
        old_memo: v1 account memo
        new_memo: v2 account memo
        account_id: Account identifier

    Returns:
        Markdown-formatted changelog string
    """
    company = new_memo.get("company_name", old_memo.get("company_name", "Unknown"))
    changes = deep_diff(old_memo, new_memo)

    added = [c for c in changes if c["change_type"] == "added"]
    modified = [c for c in changes if c["change_type"] == "modified"]
    removed = [c for c in changes if c["change_type"] == "removed"]

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    changelog = f"""# Changelog: {company}
**Account ID**: {account_id}
**Date**: {timestamp}
**Transition**: v1 (demo) -> v2 (onboarding)

---

## Summary

| Change Type | Count |
|-------------|-------|
| Added       | {len(added)} |
| Modified    | {len(modified)} |
| Removed     | {len(removed)} |
| **Total**   | **{len(changes)}** |

"""

    if modified:
        changelog += "## Modified Fields\n\n"
        for c in modified:
            old_display = _format_value(c["old_value"])
            new_display = _format_value(c["new_value"])
            changelog += f"### `{c['field']}`\n"
            changelog += f"- **Before**: {old_display}\n"
            changelog += f"- **After**: {new_display}\n"
            changelog += f"- **Reason**: {c['reason']}\n\n"

    if added:
        changelog += "## Added Fields\n\n"
        for c in added:
            new_display = _format_value(c["new_value"])
            changelog += f"### `{c['field']}`\n"
            changelog += f"- **Value**: {new_display}\n"
            changelog += f"- **Reason**: {c['reason']}\n\n"

    if removed:
        changelog += "## Removed Fields\n\n"
        for c in removed:
            old_display = _format_value(c["old_value"])
            changelog += f"### `{c['field']}`\n"
            changelog += f"- **Previous Value**: {old_display}\n"
            changelog += f"- **Reason**: {c['reason']}\n\n"

    if not changes:
        changelog += "## No Changes Detected\n\nThe v1 and v2 memos are identical.\n"

    logger.info(f"Changelog generated: {len(added)} added, {len(modified)} modified, {len(removed)} removed")
    return changelog


def generate_changelog_json(old_memo: dict, new_memo: dict, account_id: str = "") -> dict:
    """Generate a structured JSON changelog."""
    changes = deep_diff(old_memo, new_memo)
    return {
        "account_id": account_id,
        "company_name": new_memo.get("company_name", "Unknown"),
        "timestamp": datetime.now().isoformat(),
        "transition": "v1 -> v2",
        "total_changes": len(changes),
        "changes": changes,
    }

# ─── Helpers ───────────────────────────────────────────────────────────────────

def _format_value(val) -> str:
    """Format a value for display in changelog."""
    if val is None:
        return "*Not set*"
    if isinstance(val, list):
        if not val:
            return "*Empty list*"
        return ", ".join(str(v) for v in val)
    if isinstance(val, dict):
        items = [f"{k}: {v}" for k, v in val.items() if v is not None]
        return "; ".join(items) if items else "*Empty*"
    return str(val)
