# Clara AI Pipeline — Zero-Cost Automation

> Build automation that converts demo/onboarding call transcripts into versioned Retell AI agent configurations — without spending a cent.

## Architecture

```
┌──────────────┐     ┌──────────────┐     ┌──────────────────┐     ┌─────────────┐
│  Demo Call    │────▶│  Extractor   │────▶│ Prompt Generator │────▶│  v1 Output  │
│  Transcript   │     │ (Rule-Based) │     │   (Template)     │     │  JSON/Spec  │
└──────────────┘     └──────────────┘     └──────────────────┘     └─────────────┘
                            │                                            │
                            ▼                                            ▼
┌──────────────┐     ┌──────────────┐     ┌──────────────────┐     ┌─────────────┐
│  Onboarding  │────▶│  Extractor   │────▶│   Merge Engine   │────▶│  v2 Output  │
│  Transcript   │     │ (Rule-Based) │     │   (Diff/Patch)   │     │ + Changelog │
└──────────────┘     └──────────────┘     └──────────────────┘     └─────────────┘
```

### Data Flow

1. **Ingest** — Read transcript file (.txt), assign account_id from company name
2. **Extract** — Rule-based parser extracts structured data (company info, hours, emergencies, routing)
3. **Generate** — Template engine produces Retell agent system prompt + spec JSON
4. **Store** — Outputs saved to versioned directories (`v1/` and `v2/`)
5. **Diff** — When onboarding data arrives, merge with v1 → produce v2 + changelog

## Quick Start

### Prerequisites

- Python 3.8+
- No external dependencies (pure standard library)

### Run the Pipeline

```bash
# Clone and navigate to the project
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

## How to Plug In Dataset Files

1. Place demo call transcripts in `inputs/demo/`:
   ```
   inputs/demo/demo_companyname.txt
   ```

2. Place matching onboarding transcripts in `inputs/onboarding/`:
   ```
   inputs/onboarding/onboarding_companyname.txt
   ```

3. **Naming convention**: Files are matched by the company portion of the filename:
   - `demo_patriot_fire.txt` ↔ `onboarding_patriot_fire.txt`

4. Run the pipeline:
   ```bash
   python scripts/main.py --all
   ```

## Where Outputs Are Stored

```
outputs/
└── accounts/
    ├── acct_patriotfire_a1b2c3/
    │   ├── v1/
    │   │   ├── account_memo.json    # Structured data from demo
    │   │   └── agent_spec.json      # Retell agent config (preliminary)
    │   └── v2/
    │       ├── account_memo.json    # Updated data from onboarding
    │       ├── agent_spec.json      # Retell agent config (confirmed)
    │       ├── changelog.md         # Human-readable diff
    │       └── changelog.json       # Machine-readable diff
    └── run_report.json              # Batch processing summary
```

### Output Formats

**Account Memo JSON** — Structured business data:
- Company info, address, services
- Business hours (days, start, end, timezone)
- Emergency definitions and routing rules
- Call transfer rules (timeout, retries, fallback)
- Integration constraints
- Questions/unknowns flagged for follow-up

**Agent Spec JSON** — Ready-to-import Retell config:
- Agent name, voice style
- Full system prompt (business hours + after hours flows)
- Key variables
- Tool invocation placeholders
- Transfer and fallback protocols
- Version tag

## Dashboard (Bonus)

Open `dashboard.html` in any browser to use the diff viewer:

1. Click **"Load Outputs"** for demo data, or
2. Click **📁 Browse** and select your `outputs/` folder
3. Select an account to view side-by-side v1 ↔ v2 diffs

## n8n Workflow

Import `workflows/n8n_workflow.json` into n8n for visual orchestration. The workflow includes:
- Webhook trigger for receiving transcript paths
- Routing logic for demo vs onboarding
- Pipeline execution nodes
- Response formatting

### n8n Setup

```bash
# Run n8n locally with Docker
docker run -d --name n8n -p 5678:5678 n8nio/n8n

# Or install globally
npm install -g n8n
n8n start
```

Set environment variable `PIPELINE_DIR` to your clara-pipeline directory.

## Project Structure

```
clara-pipeline/
├── scripts/
│   ├── main.py              # CLI entry point & batch processor
│   ├── pipeline_a.py        # Demo → v1 agent
│   ├── pipeline_b.py        # Onboarding → v2 agent
│   ├── extractor.py         # Rule-based transcript parser
│   ├── prompt_generator.py  # Retell system prompt builder
│   ├── diff_engine.py       # v1→v2 diff & changelog generator
│   └── utils.py             # Shared utilities
├── sample_data/
│   ├── demo/                # 5 sample demo transcripts
│   └── onboarding/          # 5 matching onboarding transcripts
├── inputs/                  # Place your dataset files here
├── outputs/                 # Generated outputs go here
├── workflows/               # n8n workflow export
├── dashboard.html           # Bonus diff viewer UI
└── README.md                # This file
```

## Known Limitations

1. **Rule-based extraction** — Uses regex/keyword matching instead of LLM. Works well for structured conversations but may miss implicit information or unusual phrasing.
2. **Company name matching** — Relies on detecting company names in standard introduction patterns. Very unusual company names might not be captured.
3. **Time parsing** — Handles common US time formats. International formats may need additional patterns.
4. **No audio transcription** — Accepts text transcripts as input. For recordings, use Whisper locally first.

## What Would Improve with Production Access

1. **LLM-powered extraction** — Using GPT/Claude for contextual understanding and inference
2. **Retell API integration** — Direct agent creation/update via Retell's API
3. **Real-time webhook** — Automatic trigger when new recordings/transcripts arrive
4. **Database storage** — Supabase/PostgreSQL for structured querying and reporting
5. **Conflict resolution UI** — Interactive tool for resolving v1↔v2 conflicts
6. **Audio pipeline** — Integrated Whisper transcription for direct recording processing
7. **Multi-language support** — Extraction patterns for Spanish/French service trade companies

## Zero-Cost Compliance

| Component | Cost | How |
|-----------|------|-----|
| Language | $0 | Python (pre-installed) |
| Extraction | $0 | Rule-based (no LLM API) |
| Storage | $0 | Local JSON files |
| Orchestrator | $0 | Python CLI / n8n (Docker free) |
| Dashboard | $0 | Single HTML file |
| Dependencies | $0 | Python standard library only |
