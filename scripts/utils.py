"""
Clara AI Pipeline - Shared Utilities
Provides common functions for file I/O, logging, ID generation, and path management.
"""

import json
import os
import re
import logging
import hashlib
from datetime import datetime
from pathlib import Path

# ─── Project Paths ─────────────────────────────────────────────────────────────

PROJECT_ROOT = Path(__file__).parent.parent.resolve()
INPUTS_DIR = PROJECT_ROOT / "inputs"
OUTPUTS_DIR = PROJECT_ROOT / "outputs" / "accounts"
SAMPLE_DATA_DIR = PROJECT_ROOT / "sample_data"
TEMPLATES_DIR = PROJECT_ROOT / "templates"
CHANGELOG_DIR = PROJECT_ROOT / "changelog"
LOG_DIR = PROJECT_ROOT / "logs"

# ─── Logging Setup ─────────────────────────────────────────────────────────────

def setup_logging(level=logging.INFO):
    """Configure structured logging to console and file."""
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    log_file = LOG_DIR / f"pipeline_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"

    formatter = logging.Formatter(
        "[%(asctime)s] %(levelname)-8s %(name)-20s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # Console handler
    console = logging.StreamHandler()
    console.setFormatter(formatter)
    console.setLevel(level)

    # File handler
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setFormatter(formatter)
    file_handler.setLevel(logging.DEBUG)

    root_logger = logging.getLogger("clara")
    root_logger.setLevel(logging.DEBUG)
    root_logger.handlers.clear()
    root_logger.addHandler(console)
    root_logger.addHandler(file_handler)

    return root_logger


def get_logger(name):
    """Get a named logger under the clara namespace."""
    return logging.getLogger(f"clara.{name}")

# ─── Account ID Generation ─────────────────────────────────────────────────────

def generate_account_id(company_name: str) -> str:
    """
    Generate a deterministic account ID from company name.
    Ensures idempotency - same input always produces same ID.
    """
    sanitized = re.sub(r'[^a-z0-9]', '', company_name.lower().strip())
    short_hash = hashlib.md5(sanitized.encode()).hexdigest()[:6]
    prefix = sanitized[:20] if len(sanitized) > 20 else sanitized
    return f"acct_{prefix}_{short_hash}"

# ─── File I/O ──────────────────────────────────────────────────────────────────

def read_transcript(filepath: str) -> str:
    """Read a transcript file and return its content."""
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"Transcript not found: {filepath}")
    return path.read_text(encoding="utf-8")


def save_json(data: dict, filepath: str, indent: int = 2) -> None:
    """Save a dictionary as a formatted JSON file."""
    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=indent, ensure_ascii=False)


def load_json(filepath: str) -> dict:
    """Load and return a JSON file as a dictionary."""
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"JSON file not found: {filepath}")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_text(content: str, filepath: str) -> None:
    """Save text content to a file."""
    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def load_text(filepath: str) -> str:
    """Load text content from a file."""
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"Text file not found: {filepath}")
    return path.read_text(encoding="utf-8")

# ─── Output Path Helpers ───────────────────────────────────────────────────────

def get_account_dir(account_id: str) -> Path:
    """Get the output directory for a specific account."""
    return OUTPUTS_DIR / account_id


def get_version_dir(account_id: str, version: str) -> Path:
    """Get the versioned output directory for a specific account."""
    return get_account_dir(account_id) / version


def ensure_output_dirs(account_id: str, version: str) -> Path:
    """Create and return the versioned output directory."""
    version_dir = get_version_dir(account_id, version)
    version_dir.mkdir(parents=True, exist_ok=True)
    return version_dir

# ─── Transcript File Discovery ─────────────────────────────────────────────────

def discover_transcripts(input_dir: str) -> list:
    """
    Find all transcript files in a directory.
    Supports .txt and .md files.
    """
    path = Path(input_dir)
    if not path.exists():
        return []

    transcripts = []
    for ext in ["*.txt", "*.md"]:
        transcripts.extend(path.glob(ext))

    return sorted(transcripts)


def match_demo_to_onboarding(demo_files: list, onboarding_files: list) -> list:
    """
    Match demo transcripts to onboarding transcripts by filename pattern.
    Expected naming: demo_<company>.txt -> onboarding_<company>.txt
    Returns list of (demo_path, onboarding_path) tuples.
    """
    demo_map = {}
    for f in demo_files:
        key = f.stem.replace("demo_", "").replace("demo-", "").lower()
        demo_map[key] = f

    pairs = []
    for f in onboarding_files:
        key = f.stem.replace("onboarding_", "").replace("onboarding-", "").lower()
        if key in demo_map:
            pairs.append((demo_map[key], f))

    return pairs

# ─── Metadata ──────────────────────────────────────────────────────────────────

def create_metadata(version: str, source_file: str, account_id: str) -> dict:
    """Create standard metadata for outputs."""
    return {
        "version": version,
        "source_file": str(Path(source_file).name),
        "account_id": account_id,
        "generated_at": datetime.now().isoformat(),
        "pipeline": "clara-ai-pipeline",
        "pipeline_version": "1.0.0"
    }
