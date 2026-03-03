# Inputs Directory

Place your transcript files here before running the pipeline.

## Directory Structure

```
inputs/
├── demo/           # Demo call transcripts (.txt)
│   └── demo_companyname.txt
└── onboarding/     # Onboarding call transcripts (.txt)
    └── onboarding_companyname.txt
```

## Naming Convention

Files are matched by the company portion of the filename:
- `demo_patriot_fire.txt` ↔ `onboarding_patriot_fire.txt`

## Running

```bash
python scripts/main.py --all
```

To use the included sample data instead:
```bash
python scripts/main.py --all --use-samples
```
