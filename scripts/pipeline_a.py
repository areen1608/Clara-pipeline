"""
Clara AI Pipeline A - Demo Call → Preliminary Agent (v1)
Takes a demo call transcript and generates:
  - v1 Account Memo (JSON)
  - v1 Retell Agent Spec (JSON)
Flags missing data as questions_or_unknowns.
"""

from pathlib import Path
from scripts.extractor import extract_from_transcript
from scripts.prompt_generator import generate_agent_spec
from scripts.utils import (
    get_logger, read_transcript, save_json,
    ensure_output_dirs, create_metadata
)

logger = get_logger("pipeline_a")


def run(transcript_path: str) -> dict:
    """
    Execute Pipeline A: Demo Call → v1 Agent.

    Args:
        transcript_path: Path to the demo call transcript file

    Returns:
        Dict with account_id, output paths, and status
    """
    logger.info(f"=== Pipeline A: Processing demo transcript ===")
    logger.info(f"Input: {transcript_path}")

    result = {
        "status": "success",
        "account_id": None,
        "outputs": {},
        "errors": [],
    }

    try:
        # Step 1: Read transcript
        transcript = read_transcript(transcript_path)
        logger.info(f"Transcript loaded ({len(transcript)} chars)")

        # Step 2: Extract structured data
        account_memo = extract_from_transcript(transcript, call_type="demo")
        account_id = account_memo["account_id"]
        result["account_id"] = account_id

        # Step 3: Add metadata
        metadata = create_metadata("v1", transcript_path, account_id)
        account_memo["_metadata"] = metadata

        # Step 4: Generate Retell Agent Spec
        agent_spec = generate_agent_spec(account_memo, version="v1")
        agent_spec["_metadata"] = metadata

        # Step 5: Save outputs
        output_dir = ensure_output_dirs(account_id, "v1")

        memo_path = output_dir / "account_memo.json"
        spec_path = output_dir / "agent_spec.json"

        save_json(account_memo, str(memo_path))
        save_json(agent_spec, str(spec_path))

        result["outputs"] = {
            "account_memo": str(memo_path),
            "agent_spec": str(spec_path),
        }

        # Step 6: Summary
        unknowns = len(account_memo.get("questions_or_unknowns", []))
        logger.info(f"[OK] Pipeline A complete for '{account_memo['company_name']}'")
        logger.info(f"  Account ID: {account_id}")
        logger.info(f"  Outputs saved to: {output_dir}")
        logger.info(f"  Questions/Unknowns: {unknowns}")

        if unknowns > 0:
            logger.warning(f"  [!] {unknowns} items flagged as unknown - will need onboarding data to resolve")

    except Exception as e:
        logger.error(f"[FAIL] Pipeline A failed: {str(e)}")
        result["status"] = "error"
        result["errors"].append(str(e))

    return result
