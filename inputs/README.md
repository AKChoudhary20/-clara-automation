# Input Files

This directory contains transcript files and form submissions for processing.

## Structure

```
inputs/
├── demo_calls/          # Demo call transcripts (v1 input)
└── onboarding_calls/    # Onboarding transcripts/forms (v2 input)
```

## Demo Calls (`demo_calls/`)

Place demo call transcripts here. These are exploratory conversations where clients describe their business needs.

**Format:** Plain text (.txt)

**Naming:** `<company_name>_demo.txt`

**Example:**
- `abc_fire_safety_demo.txt`
- `reliable_electric_demo.txt`
- `acme_plumbing_demo.txt`

## Onboarding Calls (`onboarding_calls/`)

Place onboarding transcripts or structured forms here. These provide confirmed operational details.

**Format:** Plain text (.txt) or JSON (.json)

**Naming:** Must match corresponding demo file
- Demo: `abc_fire_safety_demo.txt`
- Onboarding: `abc_fire_safety_onboarding.txt`

**Example Transcript:**
```
ONBOARDING CALL TRANSCRIPT
Company: ABC Fire & Safety
Date: March 4, 2026

[Specialist]: What are your business hours?
[Client]: Monday through Friday, 8 AM to 5 PM, Eastern Time.
...
```

**Example Form (JSON):**
```json
{
  "company_name": "ABC Fire & Safety",
  "business_hours": {
    "timezone": "America/New_York",
    "schedule": {
      "monday": {"open": "08:00", "close": "17:00"}
    }
  }
}
```

## Guidelines

### Do:
✓ Use clear, readable text
✓ Include speaker labels if available
✓ Remove irrelevant sidebar conversations
✓ Match file names between demo and onboarding

### Don't:
✗ Include sensitive customer PII unnecessarily
✗ Mix multiple companies in one file
✗ Use special characters in filenames
✗ Upload audio files directly (transcribe first)

## Example Files Included

This repository includes 2 example pairs:

1. **ABC Fire & Safety Solutions**
   - Fire protection, sprinklers, alarms
   - Demonstrates emergency routing

2. **Reliable Electric Services**
   - Commercial electrical contractor
   - Demonstrates business hours handling

These examples show proper formatting and the level of detail needed.

## Adding Your Own Files

1. Transcribe your demo call to text
2. Save as `yourcompany_demo.txt` in `demo_calls/`
3. Transcribe onboarding call/form
4. Save as `yourcompany_onboarding.txt` in `onboarding_calls/`
5. Run the pipeline:
   ```bash
   python scripts/batch_process.py
   ```

## Privacy Note

**Do not commit actual client transcripts to public repositories.**

Use `.gitignore` to exclude sensitive files:
```
inputs/demo_calls/*.txt
inputs/onboarding_calls/*.txt
!inputs/demo_calls/example_*.txt
```
