"""
Clara AI Pipeline - Main CLI Entry Point & Batch Processor
Provides command-line interface to run the full pipeline end-to-end.

Usage:
  python scripts/main.py --demo         # Process all demo transcripts (Pipeline A)
  python scripts/main.py --onboarding   # Process all onboarding transcripts (Pipeline B)
  python scripts/main.py --all          # Run full end-to-end pipeline
  python scripts/main.py --help         # Show help

The pipeline is idempotent: running it twice produces the same results.
"""

import sys
import os
import argparse
import json
from datetime import datetime
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent.resolve()
sys.path.insert(0, str(PROJECT_ROOT))

from scripts.utils import (
    setup_logging, get_logger, discover_transcripts,
    match_demo_to_onboarding, INPUTS_DIR, SAMPLE_DATA_DIR,
    OUTPUTS_DIR, save_json
)
from scripts import pipeline_a, pipeline_b

logger = None  # Will be initialized in main()

# ─── Banner ────────────────────────────────────────────────────────────────────

BANNER = """
==============================================================
  CLARA AI PIPELINE
  AI Voice Agent Pipeline - Zero Cost Automation
  Demo Call -> Retell Agent Draft -> Onboarding -> Agent v2
==============================================================
"""

# ─── Pipeline Runners ──────────────────────────────────────────────────────────

def run_demo_pipeline(input_dir: Path) -> list:
    """Run Pipeline A on all demo transcripts in the given directory."""
    logger.info("--- Starting Pipeline A (Demo -> v1) ---")

    demo_files = discover_transcripts(str(input_dir / "demo"))

    if not demo_files:
        logger.warning(f"No demo transcripts found in {input_dir / 'demo'}")
        logger.info("Place demo transcript files (.txt or .md) in the demo/ directory")
        return []

    logger.info(f"Found {len(demo_files)} demo transcript(s)")

    results = []
    for i, demo_file in enumerate(demo_files, 1):
        logger.info(f"\n[{i}/{len(demo_files)}] Processing: {demo_file.name}")
        result = pipeline_a.run(str(demo_file))
        results.append(result)

        if result["status"] == "success":
            logger.info(f"  [OK] Account: {result['account_id']}")
        else:
            logger.error(f"  [FAIL] Failed: {result['errors']}")

    # Summary
    success = sum(1 for r in results if r["status"] == "success")
    failed = sum(1 for r in results if r["status"] == "error")
    logger.info(f"\n--- Pipeline A Summary: {success} success, {failed} failed ---")

    return results


def run_onboarding_pipeline(input_dir: Path, demo_results: list = None) -> list:
    """Run Pipeline B on all onboarding transcripts in the given directory."""
    logger.info("--- Starting Pipeline B (Onboarding -> v2) ---")

    onboarding_files = discover_transcripts(str(input_dir / "onboarding"))

    if not onboarding_files:
        logger.warning(f"No onboarding transcripts found in {input_dir / 'onboarding'}")
        logger.info("Place onboarding transcript files (.txt or .md) in the onboarding/ directory")
        return []

    logger.info(f"Found {len(onboarding_files)} onboarding transcript(s)")

    # Try to match with demo results for account IDs
    demo_files = discover_transcripts(str(input_dir / "demo"))
    pairs = match_demo_to_onboarding(demo_files, onboarding_files)

    results = []

    if pairs:
        logger.info(f"Matched {len(pairs)} demo-onboarding pairs")

        # Build a map from demo filename key to account_id from demo results
        demo_key_to_account = {}
        if demo_results:
            demo_files_for_map = discover_transcripts(str(input_dir / "demo"))
            for df, dr in zip(sorted(demo_files_for_map), demo_results):
                if dr["status"] == "success":
                    key = df.stem.replace("demo_", "").replace("demo-", "").lower()
                    demo_key_to_account[key] = dr["account_id"]

        for i, (demo_file, onboarding_file) in enumerate(pairs, 1):
            logger.info(f"\n[{i}/{len(pairs)}] Processing: {onboarding_file.name}")

            # Find matching account_id from demo results by filename key
            demo_key = demo_file.stem.replace("demo_", "").replace("demo-", "").lower()
            account_id = demo_key_to_account.get(demo_key)

            if account_id:
                logger.info(f"  Matched to account: {account_id}")
            else:
                logger.warning(f"  No matching demo account found for key: {demo_key}")

            result = pipeline_b.run(str(onboarding_file), account_id=account_id)
            results.append(result)

            if result["status"] == "success":
                logger.info(f"  [OK] Account: {result['account_id']} ({result['changes_count']} changes)")
            else:
                logger.error(f"  [FAIL] Failed: {result['errors']}")
    else:
        # Process onboarding files without explicit pairing
        for i, ob_file in enumerate(onboarding_files, 1):
            logger.info(f"\n[{i}/{len(onboarding_files)}] Processing: {ob_file.name}")
            result = pipeline_b.run(str(ob_file))
            results.append(result)

    # Summary
    success = sum(1 for r in results if r["status"] == "success")
    failed = sum(1 for r in results if r["status"] == "error")
    total_changes = sum(r.get("changes_count", 0) for r in results if r["status"] == "success")
    logger.info(f"\n--- Pipeline B Summary: {success} success, {failed} failed, {total_changes} total changes ---")

    return results


def run_full_pipeline(input_dir: Path) -> dict:
    """Run the complete end-to-end pipeline."""
    start_time = datetime.now()
    logger.info("===================================================")
    logger.info("  FULL PIPELINE RUN - Demo -> v1 -> Onboarding -> v2")
    logger.info("===================================================")

    # Phase 1: Process all demo calls
    demo_results = run_demo_pipeline(input_dir)

    # Phase 2: Process all onboarding calls
    onboarding_results = run_onboarding_pipeline(input_dir, demo_results)

    # Generate run report
    elapsed = (datetime.now() - start_time).total_seconds()
    report = {
        "run_timestamp": start_time.isoformat(),
        "elapsed_seconds": round(elapsed, 2),
        "input_directory": str(input_dir),
        "pipeline_a": {
            "total": len(demo_results),
            "success": sum(1 for r in demo_results if r["status"] == "success"),
            "failed": sum(1 for r in demo_results if r["status"] == "error"),
            "accounts": [r["account_id"] for r in demo_results if r["status"] == "success"],
        },
        "pipeline_b": {
            "total": len(onboarding_results),
            "success": sum(1 for r in onboarding_results if r["status"] == "success"),
            "failed": sum(1 for r in onboarding_results if r["status"] == "error"),
            "total_changes": sum(r.get("changes_count", 0) for r in onboarding_results),
        },
    }

    # Save run report
    report_path = OUTPUTS_DIR / "run_report.json"
    save_json(report, str(report_path))

    # Generate task tracker (Asana alternative)
    tracker = {
        "tracker_name": "Clara AI Pipeline - Account Task Tracker",
        "run_timestamp": start_time.isoformat(),
        "tasks": []
    }
    task_counter = 1
    for r in demo_results:
        tracker["tasks"].append({
            "task_id": f"TASK-{task_counter:03d}",
            "title": f"Demo Call -> v1 Agent: {r.get('account_id', 'unknown')}",
            "pipeline": "A",
            "status": "completed" if r["status"] == "success" else "failed",
            "account_id": r.get("account_id"),
        })
        task_counter += 1
    for r in onboarding_results:
        tracker["tasks"].append({
            "task_id": f"TASK-{task_counter:03d}",
            "title": f"Onboarding -> v2 Agent: {r.get('account_id', 'unknown')}",
            "pipeline": "B",
            "status": "completed" if r["status"] == "success" else "failed",
            "account_id": r.get("account_id"),
            "changes_count": r.get("changes_count", 0),
        })
        task_counter += 1
        tracker["tasks"].append({
            "task_id": f"TASK-{task_counter:03d}",
            "title": f"Review Agent Config: {r.get('account_id', 'unknown')}",
            "pipeline": "review",
            "status": "needs_review" if r["status"] == "success" else "blocked",
            "account_id": r.get("account_id"),
            "review_checklist": [
                "Verify company name", "Confirm business hours",
                "Verify emergency definitions", "Check routing rules",
                "Review system prompt quality"
            ],
        })
        task_counter += 1

    tracker_path = OUTPUTS_DIR / "task_tracker.json"
    save_json(tracker, str(tracker_path))

    logger.info(f"\n" + '='*55)
    logger.info(f"  PIPELINE COMPLETE")
    logger.info(f"  Time elapsed: {elapsed:.1f}s")
    logger.info(f"  Demo (v1):       {report['pipeline_a']['success']}/{report['pipeline_a']['total']} success")
    logger.info(f"  Onboarding (v2): {report['pipeline_b']['success']}/{report['pipeline_b']['total']} success")
    logger.info(f"  Task tracker: {tracker_path}")
    logger.info(f"  Run report: {report_path}")
    logger.info('='*55)

    return report

# ─── CLI ───────────────────────────────────────────────────────────────────────

def main():
    global logger

    parser = argparse.ArgumentParser(
        description="Clara AI Pipeline - Zero-Cost Automation for Retell Agent Configuration",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python scripts/main.py --all                          # Full pipeline with inputs/
  python scripts/main.py --all --use-samples            # Full pipeline with sample data
  python scripts/main.py --demo                         # Only demo -> v1
  python scripts/main.py --onboarding                   # Only onboarding -> v2
  python scripts/main.py --demo --input-dir ./my_data   # Custom input directory
        """
    )

    parser.add_argument("--demo", action="store_true",
                        help="Run Pipeline A only (demo calls -> v1 agents)")
    parser.add_argument("--onboarding", action="store_true",
                        help="Run Pipeline B only (onboarding -> v2 agents)")
    parser.add_argument("--all", action="store_true",
                        help="Run full end-to-end pipeline (A then B)")
    parser.add_argument("--use-samples", action="store_true",
                        help="Use sample_data/ instead of inputs/")
    parser.add_argument("--input-dir", type=str, default=None,
                        help="Custom input directory (must contain demo/ and onboarding/ subdirs)")
    parser.add_argument("--verbose", action="store_true",
                        help="Enable verbose (DEBUG) logging")

    args = parser.parse_args()

    # Setup logging
    log_level = "DEBUG" if args.verbose else "INFO"
    setup_logging(level=getattr(__import__("logging"), log_level))
    logger = get_logger("main")

    print(BANNER)

    # Determine input directory
    if args.input_dir:
        input_dir = Path(args.input_dir)
    elif args.use_samples:
        input_dir = SAMPLE_DATA_DIR
    else:
        input_dir = INPUTS_DIR

    if not input_dir.exists():
        logger.error(f"Input directory not found: {input_dir}")
        sys.exit(1)

    logger.info(f"Input directory: {input_dir}")
    logger.info(f"Output directory: {OUTPUTS_DIR}")

    # Run selected pipeline
    if args.all:
        run_full_pipeline(input_dir)
    elif args.demo:
        run_demo_pipeline(input_dir)
    elif args.onboarding:
        run_onboarding_pipeline(input_dir)
    else:
        parser.print_help()
        print("\nPlease specify --demo, --onboarding, or --all")
        sys.exit(1)


if __name__ == "__main__":
    main()
