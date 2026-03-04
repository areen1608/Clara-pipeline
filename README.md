# Clara AI Pipeline — Zero-Cost Automation

> Build automation that converts demo/onboarding call transcripts into versioned Retell AI agent configurations — without spending a cent.

## Architecture

```
┌──────────────┐     ┌──────────────┐     ┌──────────────────┐     ┌─────────────┐
│  Demo Call    │────>│  Extractor   │────>│ Prompt Generator │────>│  v1 Output  │
│  Transcript   │     │ (Rule-Based) │     │   (Template)     │     │  JSON/Spec  │
└──────────────┘     └──────────────┘     └──────────────────┘     └─────────────┘
                            │                                            │
                            v                                            v
┌──────────────┐     ┌──────────────┐     ┌──────────────────┐     ┌─────────────┐
│  Onboarding  │────>│  Extractor   │────>│   Merge Engine   │────>│  v2 Output  │
│  Transcript   │     │ (Rule-Based) │     │   (Diff/Patch)   │     │ + Changelog │
└──────────────┘     └──────────────┘     └──────────────────┘     └─────────────┘
```

### Data Flow

1. **Ingest** — Read transcript file (.txt), assign account_id from company name
2. **Extract** — Rule-based parser extracts structured data (company info, hours, emergencies, routing)
3. **Generate** — Template engine produces Retell agent system prompt + spec JSON
4. **Store** — Outputs saved to versioned directories (`v1/` and `v2/`)
5. **Diff** — When onboarding data arrives, merge with v1 -> produce v2 + changelog

## Quick Start

### Prerequisites

- Python 3.8+
- No external dependencies (pure standard library)

### Run the Pipeline

```bash
# Clone the repo
git clone https://github.com/areen1608/clara-pipeline.git
cd clara-pipeline

# Run with sample data (included)
python scripts/main.py --all --use-samples

# Run with your own data
python scripts/main.py --all --input-dir ./inputs

# Run only demo processing
python scripts/main.py --demo --use-samples

# Run only onboarding processing
python scripts/main.py --onboarding --use-samples

# Verbose mode (DEBUG logging)
python scripts/main.py --all --use-samples --verbose
```

---

## Dataset Setup

### Using the Included Sample Data

The pipeline ships with **10 sample transcripts** (5 demo + 5 onboarding) for immediate testing:

```bash
python scripts/main.py --all --use-samples
```

Sample companies included:
| Company | Industry | Location |
|---------|----------|----------|
| Patriot Fire Protection | Fire protection & sprinklers | Charlotte, NC |
| Summit Mechanical Services | HVAC & plumbing | Denver, CO |
| Guardian Alarm Systems | Security & alarm monitoring | Atlanta, GA |
| Pacific Electric Services | Commercial electrical | Portland, OR |
| Evergreen Facility Services | 24/7 facility maintenance | Seattle, WA |

### Using Your Own Transcripts

1. Place **demo** call transcripts in `inputs/demo/`:
   ```
   inputs/demo/demo_companyname.txt
   ```

2. Place matching **onboarding** transcripts in `inputs/onboarding/`:
   ```
   inputs/onboarding/onboarding_companyname.txt
   ```

3. **Naming convention** — files are matched by the company portion:
   ```
   demo_patriot_fire.txt  <-->  onboarding_patriot_fire.txt
   demo_my_company.txt    <-->  onboarding_my_company.txt
   ```

4. Run:
   ```bash
   python scripts/main.py --all
   ```

### Transcript Format

Transcripts should be plain `.txt` files with dialogue format:
```
Agent: Hi, thank you for calling. How can I help?
Client: Hi, I'm Mark from Patriot Fire Protection. We're a fire protection company...
Agent: Tell me about your business hours.
Client: We're open Monday through Friday, 7:30 AM to 5 PM Eastern time.
```

---

## Folder Structure

```
clara-pipeline/
│
├── scripts/                           # Core pipeline code
│   ├── main.py                        # CLI entry point & batch processor
│   ├── pipeline_a.py                  # Demo transcript -> v1 agent
│   ├── pipeline_b.py                  # Onboarding -> v2 agent (merge + changelog)
│   ├── extractor.py                   # Rule-based transcript parser (regex)
│   ├── prompt_generator.py            # Retell system prompt builder (template)
│   ├── diff_engine.py                 # v1 vs v2 diff & changelog generator
│   └── utils.py                       # Logging, file I/O, path management
│
├── sample_data/                       # 10 included transcripts for testing
│   ├── demo/                          # 5 demo call transcripts
│   │   ├── demo_patriot_fire.txt
│   │   ├── demo_summit_mechanical.txt
│   │   ├── demo_guardian_alarm.txt
│   │   ├── demo_pacific_electric.txt
│   │   └── demo_evergreen_facility.txt
│   └── onboarding/                    # 5 matching onboarding transcripts
│       ├── onboarding_patriot_fire.txt
│       ├── onboarding_summit_mechanical.txt
│       ├── onboarding_guardian_alarm.txt
│       ├── onboarding_pacific_electric.txt
│       └── onboarding_evergreen_facility.txt
│
├── inputs/                            # YOUR transcripts go here
│   ├── demo/                          # Your demo call transcripts
│   └── onboarding/                    # Your onboarding call transcripts
│
├── outputs/                           # All generated output
│   └── accounts/
│       ├── acct_<company>_<hash>/     # Per-account directory
│       │   ├── v1/                    # Demo-derived (preliminary)
│       │   │   ├── account_memo.json  # Structured business data
│       │   │   └── agent_spec.json    # Retell agent config + prompt
│       │   └── v2/                    # Onboarding-confirmed (final)
│       │       ├── account_memo.json  # Updated business data
│       │       ├── agent_spec.json    # Updated agent config + prompt
│       │       ├── changelog.md       # Human-readable diff
│       │       └── changelog.json     # Machine-readable diff
│       ├── run_report.json            # Pipeline execution summary
│       └── task_tracker.json          # Account processing status
│
├── workflows/                         # n8n orchestration exports
│   ├── n8n_workflow.json              # Webhook-triggered workflow
│   └── n8n_pipeline.json              # Scheduled batch workflow (9 nodes)
│
├── templates/                         # Schema documentation
│   └── schema_reference.json          # Account memo & agent spec schemas
│
├── changelog/                         # Changelog documentation
│   └── README.md
│
├── dashboard.html                     # Interactive v1/v2 diff viewer (bonus)
├── README.md                          # This file
├── requirements.txt                   # No external deps needed
└── .gitignore
```

---

## How Versioning Works

The pipeline implements a **v1 -> v2 versioning system** that cleanly separates demo-derived assumptions from onboarding-confirmed facts.

### v1: Preliminary Agent (from Demo Call)

- Created by **Pipeline A** from the demo call transcript
- Contains **extracted but unconfirmed** business data
- Missing fields are set to `null` and listed in `questions_or_unknowns`
- Agent prompt is generated but may have defaults where data was missing
- **Never overwritten** — v1 is preserved as a historical record

### v2: Confirmed Agent (from Onboarding Call)

- Created by **Pipeline B** after processing the onboarding transcript
- **Merges** onboarding-confirmed data on top of existing v1 data
- Merge rules:
  - If onboarding provides a value and v1 was null -> **fill in** the gap
  - If onboarding provides a different value -> **override** with confirmed data
  - If onboarding doesn't mention a field -> **keep** the v1 value unchanged
- `questions_or_unknowns` is recalculated — should be shorter or empty
- A **changelog** is generated showing every field that changed

### Changelog Format

Each account's `v2/changelog.md` documents:
```markdown
# Changelog: Patriot Fire Protection

## Summary
| Change Type | Count |
|-------------|-------|
| Added       | 2     |
| Modified    | 8     |
| Removed     | 0     |
| **Total**   | **10** |

## Modified Fields

### `office_address`
- **Before**: *Not set*
- **After**: 540 Dowd Street, Charlotte, NC 28208
- **Reason**: Previously unknown, now confirmed during onboarding
```

### Version Metadata

Every output file includes `_metadata` with version tracking:
```json
{
  "_metadata": {
    "version": "v2",
    "source_file": "onboarding_patriot_fire.txt",
    "account_id": "acct_patriotfireprotectio_76ff1f",
    "generated_at": "2026-03-04T00:04:43",
    "pipeline": "clara-ai-pipeline",
    "pipeline_version": "1.0.0"
  }
}
```

---

## Example Output

### Account Memo (v1 — from demo)

```json
{
  "account_id": "acct_patriotfireprotectio_76ff1f",
  "company_name": "Patriot Fire Protection",
  "business_hours": {
    "days": "Monday - Friday",
    "start": "7:30 AM",
    "end": "5:00 PM",
    "timezone": "US/Eastern"
  },
  "office_address": null,
  "services_supported": ["fire_protection", "sprinkler", "alarm", "hvac", "inspection"],
  "emergency_definition": ["sprinkler leak", "fire alarm", "alarm going off", "water damage", "fire"],
  "emergency_routing_rules": {
    "primary_action": null,
    "contacts": ["704-555-0192"],
    "fallback": null
  },
  "questions_or_unknowns": [
    "Emergency routing/escalation path not specified",
    "Office address not provided",
    "Transfer timeout not explicitly stated (using 30s default)"
  ]
}
```

### Account Memo (v2 — after onboarding)

```json
{
  "company_name": "Patriot Fire Protection",
  "office_address": "540 Dowd Street, Charlotte, NC 28208",
  "business_hours": {
    "days": "Monday - Friday",
    "start": "7:30 AM",
    "end": "5:00 PM",
    "timezone": "US/Eastern"
  },
  "emergency_routing_rules": {
    "contacts": ["704-555-0192"],
    "fallback": "after 45 seconds, try the backup at 704-555-0288"
  },
  "call_transfer_rules": {
    "timeout_seconds": 30,
    "failure_action": "after 30 seconds, take a message"
  },
  "questions_or_unknowns": []
}
```

**Key differences**: office address filled in, fallback routing confirmed, unknowns reduced from 3 to 0.

### Agent Spec System Prompt (excerpt)

```
# Patriot Fire Protection — AI Phone Agent

You are an AI-powered phone agent for Patriot Fire Protection.

## During Business Hours
1. Greeting: "Thank you for calling Patriot Fire Protection..."
2. Identify Purpose: Emergency / Non-emergency / Scheduling / General
3. Collect Information: Full name, callback number, issue description
4. Route the Call: Emergency -> transfer to 704-555-0192
5. Transfer Fallback: If no answer in 30 seconds -> take message
6. Wrap-Up: "Is there anything else?"
7. Close: "Thank you for calling. Have a great day!"

## After Business Hours
1. Greeting with closed notice
2. Ask: Emergency or non-emergency?
3. If Emergency: Collect info immediately, attempt transfer
4. If Non-Emergency: Take message, confirm next-day follow-up
```

### Run Report

```json
{
  "run_timestamp": "2026-03-04T00:04:43",
  "elapsed_seconds": 0.35,
  "pipeline_a": { "total": 5, "success": 5, "failed": 0 },
  "pipeline_b": { "total": 5, "success": 5, "failed": 0, "total_changes": 43 }
}
```

---

## n8n Workflows

Two n8n workflow exports are included in `workflows/`:

### 1. `n8n_workflow.json` — Webhook-Triggered
- Receives transcript via webhook POST
- Routes to Pipeline A or B based on call_type
- Returns pipeline results as JSON response

### 2. `n8n_pipeline.json` — Scheduled Batch Pipeline
- Polls `inputs/` directory every 5 minutes
- Scans for new `.txt` transcript files
- Runs Pipeline A (demo -> v1), then Pipeline B (onboarding -> v2)
- Reads run report + task tracker
- Builds final summary with review status

### n8n Setup

```bash
# Run n8n locally with Docker
docker run -d --name n8n -p 5678:5678 \
  -e PIPELINE_DIR=/opt/clara-pipeline \
  n8nio/n8n

# Import workflow: Settings -> Import from File -> select n8n_pipeline.json
```

---

## Dashboard (Bonus)

Open `dashboard.html` in any browser to use the interactive diff viewer:

1. Click **"Load Outputs"** for demo data, or
2. Click **Browse** and select your `outputs/` folder
3. Select an account to view side-by-side v1 vs v2 diffs

---

## Known Limitations

1. **Rule-based extraction** — Uses regex/keyword matching instead of LLM. Works well for structured conversations but may miss implicit information.
2. **Company name matching** — Relies on detecting company names in standard introduction patterns ("I'm X from Company").
3. **Time parsing** — Handles common US time formats. International formats may need additional patterns.
4. **No audio transcription** — Accepts text transcripts as input. For recordings, use Whisper locally first.

## What Would Improve with Production Access

1. **LLM-powered extraction** — Using GPT/Claude for contextual understanding
2. **Retell API integration** — Direct agent creation/update via Retell's API
3. **Real-time webhook** — Automatic trigger when new recordings arrive
4. **Database storage** — Supabase/PostgreSQL for structured querying
5. **Conflict resolution UI** — Interactive tool for v1 vs v2 conflicts
6. **Audio pipeline** — Integrated Whisper transcription
7. **Multi-language support** — Extraction patterns for Spanish/French

## Zero-Cost Compliance

| Component | Cost | How |
|-----------|------|-----|
| Language | $0 | Python (pre-installed) |
| Extraction | $0 | Rule-based (no LLM API) |
| Storage | $0 | Local JSON files |
| Orchestrator | $0 | Python CLI / n8n (Docker free) |
| Dashboard | $0 | Single HTML file |
| Dependencies | $0 | Python standard library only |
