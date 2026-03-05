# Quickstart - Clara Automation

Get up and running in 5 minutes.

---

## Prerequisites

- Python 3.9+ installed
- Basic command line knowledge
- Internet connection

---

## 1. Get the Code

```bash
git clone <repository-url>
cd clara-automation
```

---

## 2. Install Dependencies

```bash
# Create virtual environment
python -m venv venv

# Activate it
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

# Install packages
pip install -r requirements.txt
```

---

## 3. Setup Free LLM (Groq - Recommended)

1. Go to https://console.groq.com
2. Sign up (free, no credit card)
3. Create an API key
4. Copy `.env.example` to `.env`
5. Add your key:
   ```
   LLM_PROVIDER=groq
   GROQ_API_KEY=gsk_your_key_here
   ```

---

## 4. Test It Works

```bash
python scripts/utils.py
```

You should see a greeting from the LLM.

---

## 5. Process Example Files

```bash
# Process demo call
python scripts/extract_account_data.py \
  --input inputs/demo_calls/abc_fire_safety_demo.txt \
  --output outputs/example/v1/account_memo.json \
  --stage demo

# Generate agent spec
python scripts/generate_agent_spec.py \
  --account outputs/example/v1/account_memo.json \
  --output outputs/example/v1/agent_spec.json

# Process onboarding
python scripts/update_agent_spec.py \
  --account-id example \
  --onboarding-input inputs/onboarding_calls/abc_fire_safety_onboarding.txt \
  --v1-path outputs/example/v1 \
  --output-path outputs/example/v2
```

---

## 6. Check Outputs

```bash
# Windows PowerShell
Get-ChildItem -Recurse outputs/example

# Mac/Linux
ls -R outputs/example
```

You should see:
```
outputs/example/
├── v1/
│   ├── account_memo.json
│   └── agent_spec.json
└── v2/
    ├── account_memo.json
    ├── agent_spec.json
    ├── changelog.json
    └── changelog.md
```

---

## 7. View the Results

Open `outputs/example/v2/agent_spec.json` and look for the `system_prompt` field. That's your AI agent's prompt!

---

## Next Steps

### Process All Files at Once

```bash
python scripts/batch_process.py
```

### Start n8n for Automation

```bash
docker-compose up -d
```

Then visit http://localhost:5678

### Add Your Own Transcripts

1. Place demo call in `inputs/demo_calls/your_company_demo.txt`
2. Place onboarding in `inputs/onboarding_calls/your_company_onboarding.txt`
3. Run batch process

---

## Learn More

- [README.md](README.md) - Full overview
- [SETUP_GUIDE.md](SETUP_GUIDE.md) - Detailed installation
- [WORKFLOW_GUIDE.md](WORKFLOW_GUIDE.md) - How to use the system

---

## Getting Help

**LLM not working?**
- Check your API key in `.env`
- Try: `python scripts/utils.py` to test connection
- Try different provider (HuggingFace, Ollama)

**Scripts failing?**
- Make sure virtual environment is activated
- Run: `pip install -r requirements.txt --upgrade`

**Outputs look wrong?**
- Check the transcript is clear text
- Verify file naming matches demo/onboarding pattern
- Review `questions_or_unknowns` field in output

---

**That's it! You're ready to automate Clara agent creation.**
