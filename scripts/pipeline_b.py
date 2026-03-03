"""
Clara AI Pipeline B - Onboarding → Agent Modification (v2)
Takes an onboarding call transcript (or form) and:
  - Extracts updates from onboarding data
  - Loads existing v1 account memo
  - Merges updates (patch, not overwrite)
  - Regenerates agent spec with confirmed data
  - Produces v2 outputs + changelog
"""

from pathlib import Path
from scripts.extractor import extract_from_transcript
from scripts.prompt_generator import generate_agent_spec
from scripts.diff_engine import generate_changelog, generate_changelog_json
from scripts.utils import (
    get_logger, read_transcript, save_json, load_json, save_text,
    ensure_output_dirs, get_version_dir, create_metadata
)

logger = get_logger("pipeline_b")


def merge_memos(v1_memo: dict, onboarding_updates: dict) -> dict:
    """
    Intelligently merge onboarding data into v1 memo to produce v2.

    Rules:
    - New data from onboarding OVERRIDES v1 if it's more specific/confirmed
    - Empty/null onboarding values do NOT overwrite existing v1 values
    - Lists are merged (union), not replaced
    - questions_or_unknowns is recalculated based on what's now known
    """
    v2_memo = {}

    # Fields that should be directly updated if onboarding provides them
    direct_fields = [
        "company_name", "office_address", "after_hours_flow_summary",
        "office_hours_flow_summary", "notes"
    ]

    for field in direct_fields:
        onboarding_val = onboarding_updates.get(field)
        v1_val = v1_memo.get(field)

        if onboarding_val and onboarding_val != v1_val:
            if v1_val is None or v1_val == "" or "Unknown" in str(v1_val):
                v2_memo[field] = onboarding_val
            else:
                # Onboarding data takes precedence (it's confirmed)
                v2_memo[field] = onboarding_val
        else:
            v2_memo[field] = v1_val

    # Preserve account_id from v1
    v2_memo["account_id"] = v1_memo.get("account_id", onboarding_updates.get("account_id"))

    # Merge business hours (onboarding overrides if more specific)
    v2_memo["business_hours"] = _merge_business_hours(
        v1_memo.get("business_hours", {}),
        onboarding_updates.get("business_hours", {})
    )

    # Merge lists (union)
    list_fields = ["services_supported", "emergency_definition", "integration_constraints"]
    for field in list_fields:
        v1_list = v1_memo.get(field, []) or []
        onboarding_list = onboarding_updates.get(field, []) or []
        # Union of both lists, preserving order
        merged = list(v1_list)
        for item in onboarding_list:
            if item not in merged:
                merged.append(item)
        v2_memo[field] = merged

    # Merge dicts (onboarding overrides non-null fields)
    dict_fields = [
        "emergency_routing_rules", "non_emergency_routing_rules",
        "call_transfer_rules"
    ]
    for field in dict_fields:
        v2_memo[field] = _merge_dicts(
            v1_memo.get(field, {}),
            onboarding_updates.get(field, {})
        )

    # Recalculate questions_or_unknowns
    v2_memo["questions_or_unknowns"] = _recalculate_unknowns(v2_memo)

    return v2_memo


def _merge_business_hours(v1_hours: dict, onboarding_hours: dict) -> dict:
    """Merge business hours — onboarding values override when present."""
    merged = dict(v1_hours)
    for key, val in onboarding_hours.items():
        if val is not None and val != "":
            merged[key] = val
    return merged


def _merge_dicts(v1_dict: dict, onboarding_dict: dict) -> dict:
    """Merge two dicts — onboarding values override when non-null."""
    if not v1_dict:
        return onboarding_dict or {}
    if not onboarding_dict:
        return v1_dict

    merged = dict(v1_dict)
    for key, val in onboarding_dict.items():
        if val is not None and val != "" and val != []:
            if isinstance(val, list) and isinstance(merged.get(key), list):
                # Merge lists
                for item in val:
                    if item not in merged[key]:
                        merged[key].append(item)
            else:
                merged[key] = val
    return merged


def _recalculate_unknowns(memo: dict) -> list:
    """Recalculate questions_or_unknowns based on current data completeness."""
    questions = []
    bh = memo.get("business_hours", {})

    if memo.get("company_name", "").startswith("Unknown"):
        questions.append("Company name still undetermined")
    if not bh.get("start"):
        questions.append("Business hours start time not confirmed")
    if not bh.get("end"):
        questions.append("Business hours end time not confirmed")
    if not bh.get("timezone"):
        questions.append("Timezone not confirmed")
    if not memo.get("services_supported"):
        questions.append("Services list still empty")
    if not memo.get("emergency_definition"):
        questions.append("Emergency definitions still not specified")

    er = memo.get("emergency_routing_rules", {})
    if not er.get("primary_action") and not er.get("contacts"):
        questions.append("Emergency routing still not defined")
    if not memo.get("office_address"):
        questions.append("Office address not provided")

    return questions


def run(onboarding_transcript_path: str, account_id: str = None) -> dict:
    """
    Execute Pipeline B: Onboarding → v2 Agent.

    Args:
        onboarding_transcript_path: Path to the onboarding transcript file
        account_id: If provided, use this account_id to find v1 data.
                    If None, extract from transcript and try to match.

    Returns:
        Dict with account_id, output paths, changelog, and status
    """
    logger.info(f"=== Pipeline B: Processing onboarding transcript ===")
    logger.info(f"Input: {onboarding_transcript_path}")

    result = {
        "status": "success",
        "account_id": None,
        "outputs": {},
        "changes_count": 0,
        "errors": [],
    }

    try:
        # Step 1: Read onboarding transcript
        transcript = read_transcript(onboarding_transcript_path)
        logger.info(f"Onboarding transcript loaded ({len(transcript)} chars)")

        # Step 2: Extract structured data from onboarding
        onboarding_data = extract_from_transcript(transcript, call_type="onboarding")

        # Step 3: Determine account_id
        if account_id:
            onboarding_data["account_id"] = account_id
        else:
            account_id = onboarding_data["account_id"]
        result["account_id"] = account_id

        # Step 4: Load v1 memo
        v1_dir = get_version_dir(account_id, "v1")
        v1_memo_path = v1_dir / "account_memo.json"

        if not v1_memo_path.exists():
            raise FileNotFoundError(
                f"No v1 data found for account '{account_id}'. "
                f"Run Pipeline A first. Expected: {v1_memo_path}"
            )

        v1_memo = load_json(str(v1_memo_path))
        logger.info(f"Loaded v1 memo for '{v1_memo.get('company_name', 'Unknown')}'")

        # Step 5: Merge v1 + onboarding -> v2
        v2_memo = merge_memos(v1_memo, onboarding_data)

        # Step 6: Add metadata
        metadata = create_metadata("v2", onboarding_transcript_path, account_id)
        v2_memo["_metadata"] = metadata

        # Step 7: Generate updated Retell Agent Spec
        v2_spec = generate_agent_spec(v2_memo, version="v2")
        v2_spec["_metadata"] = metadata

        # Step 8: Generate changelog
        # Remove metadata for clean diff
        v1_clean = {k: v for k, v in v1_memo.items() if not k.startswith("_")}
        v2_clean = {k: v for k, v in v2_memo.items() if not k.startswith("_")}

        changelog_md = generate_changelog(v1_clean, v2_clean, account_id)
        changelog_json = generate_changelog_json(v1_clean, v2_clean, account_id)

        # Step 9: Save outputs
        output_dir = ensure_output_dirs(account_id, "v2")

        memo_path = output_dir / "account_memo.json"
        spec_path = output_dir / "agent_spec.json"
        changelog_md_path = output_dir / "changelog.md"
        changelog_json_path = output_dir / "changelog.json"

        save_json(v2_memo, str(memo_path))
        save_json(v2_spec, str(spec_path))
        save_text(changelog_md, str(changelog_md_path))
        save_json(changelog_json, str(changelog_json_path))

        result["outputs"] = {
            "account_memo": str(memo_path),
            "agent_spec": str(spec_path),
            "changelog_md": str(changelog_md_path),
            "changelog_json": str(changelog_json_path),
        }
        result["changes_count"] = changelog_json["total_changes"]

        # Summary
        v1_unknowns = len(v1_memo.get("questions_or_unknowns", []))
        v2_unknowns = len(v2_memo.get("questions_or_unknowns", []))

        logger.info(f"[OK] Pipeline B complete for '{v2_memo['company_name']}'")
        logger.info(f"  Account ID: {account_id}")
        logger.info(f"  Changes: {result['changes_count']}")
        logger.info(f"  Unknowns: {v1_unknowns} (v1) -> {v2_unknowns} (v2)")
        logger.info(f"  Outputs saved to: {output_dir}")

    except Exception as e:
        logger.error(f"[FAIL] Pipeline B failed: {str(e)}")
        result["status"] = "error"
        result["errors"].append(str(e))

    return result
