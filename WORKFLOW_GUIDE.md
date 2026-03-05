# Workflow Guide - Clara Automation

Learn how to use the Clara Automation pipeline to transform demo and onboarding calls into production-ready AI agents.

---

## Table of Contents

1. [Overview](#overview)
2. [Pipeline A: Demo → v1 Agent](#pipeline-a-demo-to-v1-agent)
3. [Pipeline B: Onboarding → v2 Agent](#pipeline-b-onboarding-to-v2-agent)
4. [Understanding the Outputs](#understanding-the-outputs)
5. [Customization](#customization)
6. [Best Practices](#best-practices)

---

## Overview

The Clara Automation pipeline has two main stages:

```
STAGE 1: DEMO CALL
├─ Input: Demo call transcript
├─ Extract: Account memo (preliminary)
├─ Generate: Agent spec v1
└─ Output: Baseline agent configuration

STAGE 2: ONBOARDING
├─ Input: Onboarding call/form
├─ Extract: Updates and clarifications
├─ Merge: Combine with v1
├─ Generate: Agent spec v2 + Changelog
└─ Output: Production-ready agent
```

---

## Pipeline A: Demo → v1 Agent

### Purpose
Create a **preliminary** agent configuration based on exploratory demo conversation.

### What It Does
- Extracts business context from demo call
- Identifies services, emergency definitions
- Captures routing logic (even if incomplete)
- **Flags unknowns** rather than hallucinating

### Step-by-Step

#### 1. Prepare Demo Transcript

Place transcript file in `inputs/demo_calls/`:

```
inputs/demo_calls/acme_fire_demo.txt
```

**Naming convention:** `<company_name>_demo.txt`

**Format:** Plain text. Can include:
- Conversation transcript
- Speaker labels (optional)
- Notes or timestamps (will be filtered out)

#### 2. Run Extraction

```bash
python scripts/extract_account_data.py \
  --input inputs/demo_calls/acme_fire_demo.txt \
  --output outputs/accounts/acme_fire/v1/account_memo.json \
  --stage demo
```

**What happens:**
1. Loads transcript
2. Sends to LLM with extraction prompt
3. Parses structured JSON
4. Validates required fields
5. Saves account memo

**Output:** `account_memo.json` with company details

#### 3. Generate Agent Spec

```bash
python scripts/generate_agent_spec.py \
  --account outputs/accounts/acme_fire/v1/account_memo.json \
  --output outputs/accounts/acme_fire/v1/agent_spec.json
```

**What happens:**
1. Loads account memo
2. Generates business hours prompt
3. Generates after-hours prompt
4. Combines into full system prompt
5. Creates transfer configs
6. Saves agent specification

**Output:** `agent_spec.json` ready for Retell

#### 4. Review v1 Output

Check the generated files:

```bash
# View account memo
cat outputs/accounts/acme_fire/v1/account_memo.json

# View agent spec
cat outputs/accounts/acme_fire/v1/agent_spec.json
```

**Pay attention to:**
- `questions_or_unknowns` field (what's missing)
- `emergency_definition` (is it complete?)
- `business_hours` (null or populated?)
- `system_prompt` (does it make sense?)

### Expected v1 Characteristics

✓ **Good v1:**
- Company name extracted correctly
- Services identified
- Emergency triggers captured
- Unknowns explicitly listed

✗ **Bad v1:**
- Invented business hours
- Made-up phone numbers
- Assumed routing logic
- Missing `questions_or_unknowns`

**Remember:** v1 is a *draft*. Gaps are expected and acceptable.

---

## Pipeline B: Onboarding → v2 Agent

### Purpose
Update v1 with **confirmed** details from structured onboarding process.

### What It Does
- Extracts new/changed information only
- Merges updates with v1 data
- Resolves unknowns
- Generates changelog
- Produces production-ready v2

### Step-by-Step

#### 1. Prepare Onboarding Input

**Option A: Transcript**

Place in `inputs/onboarding_calls/`:

```
inputs/onboarding_calls/acme_fire_onboarding.txt
```

**Must match demo file name:** If demo was `acme_fire_demo.txt`, onboarding should be `acme_fire_onboarding.txt`

**Option B: Structured Form (JSON)**

```json
{
  "company_name": "ACME Fire Protection",
  "business_hours": {
    "timezone": "America/New_York",
    "schedule": {
      "monday": {"open": "08:00", "close": "17:00"},
      "tuesday": {"open": "08:00", "close": "17:00"}
    }
  },
  "emergency_routing_rules": {
    "primary_contact": "+1-555-0100",
    "timeout_seconds": 60
  }
}
```

Save as `inputs/onboarding_calls/acme_fire_onboarding.json`

#### 2. Run Update Script

```bash
python scripts/update_agent_spec.py \
  --account-id acme_fire \
  --onboarding-input inputs/onboarding_calls/acme_fire_onboarding.txt \
  --v1-path outputs/accounts/acme_fire/v1 \
  --output-path outputs/accounts/acme_fire/v2
```

**What happens:**
1. Loads v1 account memo
2. Extracts updates from onboarding
3. Intelligently merges changes
4. Regenerates agent spec as v2
5. Generates detailed changelog
6. Saves all outputs

**Outputs:**
- `account_memo.json` (v2)
- `agent_spec.json` (v2)
- `changelog.json`
- `changelog.md`

#### 3. Review Changes

**View changelog:**

```bash
cat outputs/accounts/acme_fire/v2/changelog.md
```

Example output:

```markdown
# Changelog: ACME Fire Protection

**Version Change:** v1 → v2

## Summary
- Total Changes: 5
- Fields Added: 2
- Fields Modified: 3
- Questions Resolved: 4

## Impact Assessment
HIGH - 2 critical field(s) changed. Agent behavior will significantly change.

## Key Changes
  🟡 business_hours.timezone
  🟢 emergency_routing_rules.primary_contact
  🟡 call_transfer_rules.timeout_seconds
  ...
```

#### 4. Compare v1 vs v2

```bash
# Compare prompts
diff outputs/accounts/acme_fire/v1/agent_spec.json \
     outputs/accounts/acme_fire/v2/agent_spec.json

# Or view side-by-side in VS Code
code --diff outputs/accounts/acme_fire/v1/agent_spec.json \
              outputs/accounts/acme_fire/v2/agent_spec.json
```

### Expected v2 Characteristics

✓ **Good v2:**
- All critical fields populated
- `questions_or_unknowns` reduced or empty
- Clear routing rules
- Specific phone numbers/contacts
- Complete business hours

✓ **Production-ready indicators:**
- `questions_or_unknowns: []`
- Impact assessment: LOW or MEDIUM
- System prompt contains specific company details
- Transfer config has real phone numbers

---

## Understanding the Outputs

### Account Memo Structure

```json
{
  "account_id": "acme_fire_protection",
  "company_name": "ACME Fire Protection",
  
  "business_hours": {
    "timezone": "America/New_York",
    "schedule": {
      "monday": {"open": "08:00", "close": "17:00"}
    }
  },
  
  "services_supported": [
    "fire_sprinkler",
    "fire_alarm"
  ],
  
  "emergency_definition": [
    "sprinkler_leak",
    "fire_alarm_triggered"
  ],
  
  "emergency_routing_rules": {
    "description": "Transfer to on-call dispatch",
    "primary_contact": "+1-555-0100",
    "fallback_contact": "+1-555-0101",
    "timeout_seconds": 60
  },
  
  "questions_or_unknowns": [
    "After-hours fallback protocol not confirmed"
  ],
  
  "_metadata": {
    "version": "v1",
    "extracted_at": "2026-03-05T10:00:00Z"
  }
}
```

### Agent Spec Structure

```json
{
  "agent_name": "Clara - ACME Fire Protection",
  "agent_id": "clara_acme_fire_protection_v1",
  "version": "v1",
  
  "voice_config": {
    "voice_id": "friendly-professional-female",
    "speed": 1.0,
    "temperature": 0.7
  },
  
  "system_prompt": "You are Clara, the AI receptionist for ACME Fire Protection...",
  
  "transfer_config": {
    "enabled": true,
    "timeout_seconds": 60,
    "emergency_transfer": {
      "target": "+1-555-0100"
    }
  },
  
  "protocols": {
    "greeting_protocol": "BUSINESS_HOURS or AFTER_HOURS based on time",
    "emergency_protocol": "Immediate transfer after collecting details"
  }
}
```

### Using Agent Spec with Retell

**Manual Import:**

1. Open `outputs/accounts/acme_fire/v2/agent_spec.json`
2. Copy the `system_prompt` field (the long text)
3. Go to Retell dashboard → Create Agent
4. Paste prompt into system instructions
5. Configure voice from `voice_config`
6. Set transfer phone from `transfer_config.emergency_transfer.target`
7. Save and test

**Automated (if Retell API available):**

Add to your n8n workflow or custom script.

---

## Customization

### Modify Extraction Prompts

Edit system prompts in:
- `scripts/extract_account_data.py` → `EXTRACTION_SYSTEM_PROMPT`
- `scripts/update_agent_spec.py` → `ONBOARDING_EXTRACTION_PROMPT`

### Customize Agent Prompts

Edit prompt templates in:
- `templates/prompt_templates.py`

Functions:
- `generate_business_hours_prompt()` - Business hours flow
- `generate_after_hours_prompt()` - After hours flow
- `generate_system_prompt()` - Complete combined prompt

### Add Custom Fields

1. Update schema: `templates/account_memo_schema.json`
2. Update extraction prompt to capture new field
3. Update prompt template to use new field
4. Regenerate agents

### Change LLM Provider

In `.env`:

```bash
# Switch from Groq to HuggingFace
LLM_PROVIDER=huggingface
HUGGINGFACE_TOKEN=your_token

# Or use local Ollama
LLM_PROVIDER=ollama
```

The system automatically falls back to other providers if one fails.

---

## Best Practices

### Input Transcripts

✓ **Do:**
- Use clean, readable text
- Include speaker labels if available
- Remove irrelevant side conversations
- Keep file sizes reasonable (<100KB)

✗ **Don't:**
- Include PII you don't need
- Mix multiple companies in one file
- Use special characters in filenames

### File Naming

**Demo calls:**
```
inputs/demo_calls/company_name_demo.txt
```

**Onboarding:**
```
inputs/onboarding_calls/company_name_onboarding.txt
```

**Account ID extracted from filename**, so:
- `abc_fire_demo.txt` → account_id: `abc_fire`
- `reliable_electric_demo.txt` → account_id: `reliable_electric`

### Batch Processing

Process multiple accounts efficiently:

```bash
python scripts/batch_process.py \
  --demo-dir inputs/demo_calls \
  --onboarding-dir inputs/onboarding_calls \
  --output-dir outputs/accounts
```

Review summary:

```bash
cat outputs/accounts/batch_processing_report.md
```

### Quality Control

**After each extraction:**

1. Check `questions_or_unknowns` field
2. Verify emergency definitions make sense
3. Confirm business hours format
4. Test phone number formats

**Before production:**

1. Ensure v2 has `questions_or_unknowns: []`
2. Read full system prompt aloud
3. Verify transfer numbers are correct
4. Test with sample scenarios

### Version Control

Keep both v1 and v2:

```
outputs/accounts/acme_fire/
├── v1/
│   ├── account_memo.json
│   └── agent_spec.json
└── v2/
    ├── account_memo.json
    ├── agent_spec.json
    ├── changelog.json
    └── changelog.md
```

This allows rolling back if needed.

---

## Advanced Usage

### Custom Onboarding Forms

Create structured JSON forms:

```json
{
  "form_version": "1.0",
  "submitted_at": "2026-03-05T10:00:00Z",
  "business_hours": {...},
  "emergency_routing": {...}
}
```

Pipeline handles both transcripts and structured data.

### Webhook Integration

Use n8n to:
1. Listen for new transcripts via webhook
2. Auto-process on upload
3. Send notifications when complete
4. Update external systems

### Retell API Integration

If API available, automate agent creation:

```python
import requests

agent_spec = load_json("outputs/accounts/acme/v2/agent_spec.json")

response = requests.post(
    "https://api.retellai.com/create-agent",
    headers={"Authorization": f"Bearer {RETELL_API_KEY}"},
    json={
        "name": agent_spec["agent_name"],
        "prompt": agent_spec["system_prompt"],
        "voice": agent_spec["voice_config"]["voice_id"]
    }
)
```

---

## Troubleshooting

### "No changes found in onboarding"

**Cause:** Onboarding only confirmed existing v1 data

**Solution:** Manual review or ask follow-up questions

### "Questions remaining after v2"

**Cause:** Topics not covered in onboarding

**Solution:** Schedule additional clarification call

### "Extraction failed"

**Causes:**
- LLM API timeout
- Invalid transcript format
- Rate limit exceeded

**Solutions:**
- Retry with `--retry` flag (if added)
- Check LLM provider status
- Switch to different provider
- Increase timeout in `.env`

---

**Next:** See [README.md](README.md) for full system overview.
