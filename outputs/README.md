# Outputs

This directory contains all generated agent configurations and artifacts.

## Structure

```
outputs/
├── accounts/
│   ├── <account_id>/
│   │   ├── v1/                    # From demo call
│   │   │   ├── account_memo.json
│   │   │   └── agent_spec.json
│   │   └── v2/                    # After onboarding
│   │       ├── account_memo.json
│   │       ├── agent_spec.json
│   │       ├── changelog.json
│   │       └── changelog.md
│   └── ...
└── batch_processing_report.md     # Summary of batch runs
```

## File Types

### Account Memo (`account_memo.json`)

Structured business information extracted from calls.

**Contains:**
- Company details
- Business hours
- Services offered
- Emergency definitions
- Routing rules
- Integration constraints
- Unknowns/questions

**Schema:** See `templates/account_memo_schema.json`

### Agent Spec (`agent_spec.json`)

Complete Retell AI agent configuration.

**Contains:**
- Agent name and ID
- Voice configuration
- System prompt (the full conversation script)
- Transfer configuration
- Business context
- Safety rules

**Schema:** See `templates/agent_spec_schema.json`

**Usage:** Import into Retell dashboard or use via API

### Changelog (`changelog.json` and `changelog.md`)

Detailed version diff between v1 and v2.

**Contains:**
- List of all changes
- Impact assessment
- Resolved questions
- Human-readable summary

**Formats:**
- JSON: Machine-readable
- Markdown: Human-readable

## Version Strategy

### v1 (Demo-derived)
- Initial draft based on demo conversation
- May have missing details
- `questions_or_unknowns` will likely be populated
- **Not production-ready**

### v2 (Onboarding-updated)
- Updated with confirmed operational details
- Most or all questions resolved
- Specific routing rules and contacts
- **Production-ready** (if questions_or_unknowns is empty)

## Accessing Outputs

### View Account Memo
```bash
cat outputs/accounts/abc_fire_safety/v1/account_memo.json
```

### View Agent Prompt
```bash
# Extract just the system prompt
cat outputs/accounts/abc_fire_safety/v2/agent_spec.json | \
  python -c "import sys, json; print(json.load(sys.stdin)['system_prompt'])"
```

### View Changelog
```bash
cat outputs/accounts/abc_fire_safety/v2/changelog.md
```

### View Batch Report
```bash
cat outputs/accounts/batch_processing_report.md
```

## Using With Retell

### Manual Import

1. Open `agent_spec.json` for your account
2. Copy the `system_prompt` field
3. In Retell dashboard:
   - Create new agent
   - Paste prompt into system instructions
   - Configure voice from `voice_config`
   - Set transfer numbers from `transfer_config`

### Automated (if API available)

```python
import requests
import json

# Load generated spec
with open('outputs/accounts/abc_fire/v2/agent_spec.json') as f:
    spec = json.load(f)

# Create agent via Retell API
response = requests.post(
    'https://api.retellai.com/v1/agents',
    headers={'Authorization': f'Bearer {RETELL_API_KEY}'},
    json={
        'name': spec['agent_name'],
        'prompt': spec['system_prompt'],
        'voice_id': spec['voice_config']['voice_id']
    }
)
```

## Quality Indicators

### Good v1
- Company name extracted
- Services identified
- Emergency triggers captured
- Unknowns explicitly listed

### Production-Ready v2
✓ `questions_or_unknowns: []` (empty)
✓ Business hours complete with timezone
✓ Specific phone numbers for routing
✓ Clear emergency definitions
✓ System prompt reads naturally

### Needs More Work
✗ `questions_or_unknowns` has many items
✗ Business hours set to `null`
✗ Emergency routing has no contact
✗ System prompt has placeholders

## Gitignore Note

By default, generated outputs are ignored by git to prevent committing customer data.

To commit example outputs (for demo purposes):
```gitignore
outputs/accounts/*/
!outputs/accounts/example_*/
```

## Cleaning Outputs

To start fresh:

```bash
# Unix/Mac/Linux
rm -rf outputs/accounts/*

# Windows PowerShell
Remove-Item -Recurse -Force outputs/accounts/*
```

The pipeline will regenerate outputs on next run.
