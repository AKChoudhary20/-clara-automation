# Setup Guide - Clara Automation

Complete step-by-step setup instructions for running the Clara Automation pipeline.

---

## System Requirements

- **Python:** 3.9 or higher
- **Docker & Docker Compose:** Latest stable version (for n8n)
- **Git:** For cloning the repository
- **Operating System:** Windows, macOS, or Linux

### Recommended Specs
- 8GB RAM minimum
- 2GB free disk space
- Internet connection (for LLM API calls)

---

## Installation Steps

### 1. Clone the Repository

```bash
git clone <repository-url>
cd clara-automation
```

### 2. Install Python Dependencies

```bash
# Create a virtual environment (recommended)
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configure Environment Variables

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env with your preferred text editor
notepad .env  # Windows
nano .env     # macOS/Linux
```

**Required configurations:**

#### LLM Provider (Choose ONE)

**Option A: Groq (Recommended - Free Tier)**
1. Visit https://console.groq.com
2. Sign up for free account (no credit card required)
3. Go to API Keys section
4. Create a new API key
5. Add to `.env`:
   ```
   LLM_PROVIDER=groq
   GROQ_API_KEY=your_key_here
   ```

**Option B: HuggingFace (Free Tier)**
1. Visit https://huggingface.co
2. Create free account
3. Go to Settings → Access Tokens
4. Create a new token
5. Add to `.env`:
   ```
   LLM_PROVIDER=huggingface
   HUGGINGFACE_TOKEN=your_token_here
   ```

**Option C: Ollama (Fully Local)**
1. Install Ollama from https://ollama.ai
2. Run: `ollama pull llama3`
3. Add to `.env`:
   ```
   LLM_PROVIDER=ollama
   ```

### 4. Test LLM Connection

```bash
python scripts/utils.py
```

You should see:
```
✓ LLM Response: [greeting message]
```

If this fails:
- Check your API key is correct
- Verify internet connection
- Try a different provider

### 5. Start n8n (Optional - for workflow automation)

```bash
# Start n8n container
docker-compose up -d

# Verify it's running
docker-compose ps
```

Access n8n at: http://localhost:5678

**Default credentials:**
- Username: `admin`
- Password: `change_this_password` (change in `.env` before starting)

### 6. Import n8n Workflow

1. Open http://localhost:5678
2. Log in with credentials from `.env`
3. Click "Workflows" → "Import from File"
4. Select `workflows/n8n-workflow.json`
5. Click "Import"

### 7. Verify Installation

Run the test suite:

```bash
python -m pytest tests/ -v
```

Or run tests manually:

```bash
python tests/test_extraction.py
```

---

## Quick Test Run

Process the example demo call:

```bash
python scripts/extract_account_data.py \
  --input inputs/demo_calls/abc_fire_safety_demo.txt \
  --output outputs/test/v1/account_memo.json \
  --stage demo
```

Generate agent spec:

```bash
python scripts/generate_agent_spec.py \
  --account outputs/test/v1/account_memo.json \
  --output outputs/test/v1/agent_spec.json
```

Process the onboarding call:

```bash
python scripts/update_agent_spec.py \
  --account-id test \
  --onboarding-input inputs/onboarding_calls/abc_fire_safety_onboarding.txt \
  --v1-path outputs/test/v1 \
  --output-path outputs/test/v2
```

Check outputs:

```bash
# On Windows PowerShell:
Get-ChildItem -Recurse outputs/test

# On macOS/Linux:
ls -R outputs/test
```

---

## Batch Processing

Process all demo and onboarding files at once:

```bash
python scripts/batch_process.py \
  --demo-dir inputs/demo_calls \
  --onboarding-dir inputs/onboarding_calls \
  --output-dir outputs/accounts
```

View the summary report:

```bash
# On Windows:
notepad outputs/accounts/batch_processing_report.md

# On macOS:
open outputs/accounts/batch_processing_report.md

# On Linux:
cat outputs/accounts/batch_processing_report.md
```

---

## Troubleshooting

### "Module not found" errors

```bash
# Ensure virtual environment is activated
# Reinstall dependencies
pip install -r requirements.txt --upgrade
```

### LLM API errors

**Rate limit exceeded:**
- Wait a few minutes
- Switch to different provider
- Reduce batch size

**Authentication failed:**
- Double-check API key in `.env`
- Regenerate API key
- Try different provider

**Timeout errors:**
- Increase `REQUEST_TIMEOUT` in `.env`
- Check internet connection
- Try local Ollama instead

### n8n not starting

**Port already in use:**
```bash
# Change port in .env:
N8N_PORT=5679

# Restart:
docker-compose down
docker-compose up -d
```

**Docker not running:**
```bash
# On Windows: Start Docker Desktop
# On macOS: Start Docker Desktop
# On Linux:
sudo systemctl start docker
```

### Output files not being created

**Permission errors:**
```bash
# On Linux/macOS:
chmod +r inputs/demo_calls/*
chmod +w outputs
```

**Directory not found:**
- Ensure you're in the `clara-automation` directory
- Check paths in your commands

---

## Retell Integration (Optional)

### If Retell offers free tier API access:

1. Create account at https://retell.ai
2. Get API key from dashboard
3. Add to `.env`:
   ```
   RETELL_API_KEY=your_key_here
   ```

### If Retell requires manual configuration:

1. Run pipeline to generate `agent_spec.json`
2. Open Retell dashboard
3. Create new agent
4. Copy-paste `system_prompt` from your `agent_spec.json`
5. Configure voice settings from `voice_config` section
6. Set up transfer numbers from `transfer_config` section

---

## Next Steps

- Read [WORKFLOW_GUIDE.md](WORKFLOW_GUIDE.md) for detailed usage
- Add your own transcript files to `inputs/`
- Customize prompt templates in `templates/prompt_templates.py`
- Set up notifications (Slack, email) in n8n workflow

---

## Getting Help

**Check logs:**
```bash
# Python scripts log to console
# Add DEBUG=true to .env for verbose logging

# n8n logs:
docker-compose logs -f n8n
```

**Common commands:**

```bash
# Test LLM connection
python scripts/utils.py

# Run single extraction
python scripts/extract_account_data.py --help

# Run batch processing
python scripts/batch_process.py --help

# Stop n8n
docker-compose down

# Restart everything
docker-compose restart
```

---

**Setup complete! You're ready to process calls and generate agent configurations.**
