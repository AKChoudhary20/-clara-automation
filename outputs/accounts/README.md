# Accounts Output Directory

This directory will contain all generated agent configurations.

## Initially Empty

This directory is empty by default. It will be populated when you run the pipeline.

## Structure After Processing

Once you process demo and onboarding calls, you'll see:

```
accounts/
├── abc_fire_safety/
│   ├── v1/
│   │   ├── account_memo.json
│   │   └── agent_spec.json
│   └── v2/
│       ├── account_memo.json
│       ├── agent_spec.json
│       ├── changelog.json
│       └── changelog.md
│
├── reliable_electric/
│   ├── v1/
│   │   ├── account_memo.json
│   │   └── agent_spec.json
│   └── v2/
│       ├── account_memo.json
│       ├── agent_spec.json
│       ├── changelog.json
│       └── changelog.md
│
└── batch_processing_report.md
```

## Getting Started

To populate this directory, run:

```bash
# Process individual account
python scripts/extract_account_data.py \
  --input inputs/demo_calls/abc_fire_safety_demo.txt \
  --output outputs/accounts/abc_fire_safety/v1/account_memo.json \
  --stage demo

# Or process all at once
python scripts/batch_process.py
```

## See Parent README

For more details, see [../README.md](../README.md)
