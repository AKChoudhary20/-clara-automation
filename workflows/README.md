# Workflows

This directory contains automation workflow definitions for n8n and other platforms.

## n8n Workflow

The main automation workflow for Clara Automation pipeline.

### File: `n8n-workflow.json`

**Import Instructions:**

1. Start n8n:
   ```bash
   docker-compose up -d
   ```

2. Access n8n at http://localhost:5678

3. Login with credentials from `.env`:
   - Username: `admin`
   - Password: (set in `.env`)

4. Import workflow:
   - Click "Workflows" in sidebar
   - Click "Import from File"
   - Select `workflows/n8n-workflow.json`
   - Click "Import"

### Workflow Features

The workflow includes:

1. **Manual Triggers**
   - Trigger demo processing manually
   - Trigger onboarding processing manually

2. **File Readers**
   - Read transcript files
   - Support for both .txt and .json

3. **Script Executors**
   - Run Python extraction scripts
   - Run agent generation scripts
   - Run update scripts

4. **Notifications** (optional)
   - Send completion notifications
   - Alert on failures

5. **File Watchers** (disabled by default)
   - Auto-detect new files
   - Trigger processing automatically

### Enabling Auto-Processing

To enable automatic processing when files are added:

1. Open workflow in n8n
2. Find "File Watcher" nodes
3. Enable them
4. Configure paths:
   - Demo watcher: `/data/inputs/demo_calls/`
   - Onboarding watcher: `/data/inputs/onboarding_calls/`
5. Save workflow

Now files dropped into those folders will be processed automatically.

### Customization

#### Add Notification Node

1. Add Slack/Email node to workflow
2. Connect after success/failure
3. Configure webhook URL or SMTP
4. Test notification

#### Add Database Storage

1. Add Database node
2. Connect after agent generation
3. Store account memo and spec
4. Enable for v1 and v2

#### Add Retell API Integration

1. Add HTTP Request node
2. Configure Retell API endpoint
3. Map fields from agent spec
4. Create agent automatically

### Workflow Variables

Configure these in n8n:

| Variable | Description | Example |
|----------|-------------|---------|
| `GROQ_API_KEY` | LLM API key | `gsk_...` |
| `RETELL_API_KEY` | Retell API key (optional) | `rtl_...` |
| `SLACK_WEBHOOK` | Notification webhook | `https://hooks.slack.com/...` |

### Troubleshooting

**Workflow fails immediately:**
- Check Docker container is running: `docker-compose ps`
- Check n8n logs: `docker-compose logs -f n8n`
- Verify file paths are correct

**Python scripts not found:**
- Ensure Docker volume mounts are correct in `docker-compose.yml`
- Verify scripts are in `/data/scripts/` inside container

**LLM API errors:**
- Check credentials are set in n8n workflow
- Or rely on `.env` file mounted to container

## Alternative Platforms

### Zapier

Export workflow blueprint:
1. Use Zapier's Code by Zapier action
2. Run Python scripts via webhook
3. Store outputs in Google Drive/Sheets

### Make (Integromat)

1. Create HTTP module to call Python scripts
2. Use File module to upload transcripts
3. Parse JSON outputs
4. Store in Airtable or Google Sheets

### GitHub Actions

See `.github/workflows/process_calls.yml` (if created)

Run pipeline on push:
```yaml
on:
  push:
    paths:
      - 'inputs/demo_calls/**'
      - 'inputs/onboarding_calls/**'

jobs:
  process:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Setup Python
        uses: actions/setup-python@v2
      - name: Run pipeline
        run: python scripts/batch_process.py
```

## Monitoring

### n8n Executions

View execution history in n8n:
- Click "Executions" in sidebar
- See all runs, successes, failures
- Debug failed executions
- Retry failed runs

### Logs

```bash
# n8n logs
docker-compose logs -f n8n

# Python script logs
# Scripts log to stdout/stderr
# Captured in n8n execution data
```

---

**Ready to automate your Clara agent creation!**
