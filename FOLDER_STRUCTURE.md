# Clara Automation - Complete Folder Structure

## 📁 Project Organization

```
clara-automation/                          # Root project directory
│
├── 📄 Configuration & Setup Files
│   ├── .env.example                       # Environment variables template
│   ├── .gitignore                         # Git ignore rules
│   ├── requirements.txt                   # Python dependencies
│   ├── docker-compose.yml                 # n8n container setup
│   └── LICENSE                            # MIT License
│
├── 📚 Documentation (Root Level)
│   ├── README.md                          # Main project overview
│   ├── QUICKSTART.md                      # 5-minute setup guide
│   ├── SETUP_GUIDE.md                     # Detailed installation
│   ├── WORKFLOW_GUIDE.md                  # Usage instructions
│   ├── PROJECT_SUMMARY.md                 # Technical deep-dive
│   ├── CONTRIBUTING.md                    # Development guidelines
│   └── FOLDER_STRUCTURE.md                # This file
│
├── 🔧 scripts/                            # Core processing scripts
│   ├── __init__.py                        # Package initializer
│   ├── utils.py                           # Shared utilities & LLM client
│   ├── extract_account_data.py            # Extract from demo calls → v1
│   ├── generate_agent_spec.py             # Create Retell agent config
│   ├── update_agent_spec.py               # Update v1 → v2 with onboarding
│   ├── generate_changelog.py              # Create version diffs
│   └── batch_process.py                   # Process multiple accounts
│
├── 📋 templates/                          # Schemas and prompt generators
│   ├── account_memo_schema.json           # Account data structure
│   ├── agent_spec_schema.json             # Agent config structure
│   └── prompt_templates.py                # Conversation flow generators
│
├── ⚙️ workflows/                          # Automation workflows
│   ├── n8n-workflow.json                  # n8n automation export
│   └── README.md                          # Workflow documentation
│
├── 📥 inputs/                             # Input transcript files
│   ├── README.md                          # Input guidelines
│   │
│   ├── demo_calls/                        # Demo call transcripts
│   │   ├── abc_fire_safety_demo.txt       # Example 1
│   │   └── reliable_electric_demo.txt     # Example 2
│   │
│   └── onboarding_calls/                  # Onboarding transcripts/forms
│       ├── abc_fire_safety_onboarding.txt # Example 1
│       └── reliable_electric_onboarding.txt # Example 2
│
├── 📤 outputs/                            # Generated configurations
│   ├── README.md                          # Output documentation
│   │
│   └── accounts/                          # Per-account outputs
│       ├── README.md                      # Account structure guide
│       │
│       └── <account_id>/                  # Dynamic, created per account
│           ├── v1/                        # Version 1 (from demo)
│           │   ├── account_memo.json      # Extracted business data
│           │   └── agent_spec.json        # Agent configuration
│           │
│           └── v2/                        # Version 2 (after onboarding)
│               ├── account_memo.json      # Updated business data
│               ├── agent_spec.json        # Updated agent config
│               ├── changelog.json         # Machine-readable diff
│               └── changelog.md           # Human-readable diff
│
├── 🧪 tests/                              # Test suite
│   ├── test_extraction.py                 # Core functionality tests
│   │
│   └── fixtures/                          # Test data and mocks
│       └── (sample test files)
│
└── 🚀 .github/                            # GitHub specific
    └── workflows/                         # CI/CD workflows
        └── ci.yml                         # Continuous integration


Total Structure:
├── 7 Root Documentation Files
├── 5 Configuration Files
├── 6 Processing Scripts
├── 3 Template Files
├── 2 Workflow Files
├── 4 Example Input Files
├── 2 Test Files
└── Multiple README files for guidance

= 35+ files organized in 13 directories
```

---

## 🎯 Directory Purposes

### **Root Level**
- **Purpose:** Project-wide configuration and comprehensive documentation
- **Key Files:** Setup guides, README, environment config
- **Who Uses:** Everyone - developers, users, contributors

### **scripts/**
- **Purpose:** Core Python automation logic
- **Key Files:** Extraction, generation, updating, batch processing
- **Who Uses:** Pipeline execution, automated workflows
- **Entry Points:** 
  - `batch_process.py` for batch operations
  - Individual scripts for single-account processing

### **templates/**
- **Purpose:** Define data structures and generate prompts
- **Key Files:** JSON schemas, prompt generators
- **Who Uses:** Scripts during extraction and agent generation
- **Customization:** Modify prompt templates to change conversation flows

### **workflows/**
- **Purpose:** Automation orchestration
- **Key Files:** n8n workflow definitions
- **Who Uses:** n8n container, automation systems
- **Deployment:** Import into n8n for automated processing

### **inputs/**
- **Purpose:** Source transcripts and form data
- **Subdirectories:**
  - `demo_calls/` - Exploratory sales conversations
  - `onboarding_calls/` - Operational confirmation sessions
- **File Format:** Plain text (.txt) or JSON (.json)
- **Naming Convention:** `<company_name>_demo.txt` and `<company_name>_onboarding.txt`

### **outputs/**
- **Purpose:** Generated agent configurations and reports
- **Subdirectories:**
  - `accounts/<account_id>/v1/` - Demo-derived configurations
  - `accounts/<account_id>/v2/` - Production-ready configurations
- **File Types:** JSON (data), Markdown (reports)
- **Versioning:** Clear v1/v2 separation for auditing

### **tests/**
- **Purpose:** Quality assurance and validation
- **Subdirectories:**
  - `fixtures/` - Test data and mock responses
- **Running Tests:** `pytest tests/ -v` or `python tests/test_extraction.py`

### **.github/**
- **Purpose:** GitHub-specific automation
- **Subdirectories:**
  - `workflows/` - CI/CD pipeline definitions
- **Triggers:** Push to main, pull requests
- **Actions:** Run tests, validate schemas, check code quality

---

## 📊 Data Flow Through Folders

```
1. INPUT STAGE
   inputs/demo_calls/*.txt
   inputs/onboarding_calls/*.txt
            ↓
            
2. PROCESSING STAGE
   scripts/extract_account_data.py
   scripts/generate_agent_spec.py
   scripts/update_agent_spec.py
   (Uses templates/ for schemas and prompts)
            ↓
            
3. OUTPUT STAGE
   outputs/accounts/<id>/v1/
   outputs/accounts/<id>/v2/
   
4. AUTOMATION STAGE (optional)
   workflows/n8n-workflow.json
   .github/workflows/ci.yml
```

---

## 🔍 Finding Files

### **Need to process a demo call?**
→ Run `scripts/extract_account_data.py`
→ Input from `inputs/demo_calls/`
→ Output to `outputs/accounts/<id>/v1/`

### **Need to update to v2?**
→ Run `scripts/update_agent_spec.py`
→ Input from `inputs/onboarding_calls/`
→ Reads v1 from `outputs/accounts/<id>/v1/`
→ Writes v2 to `outputs/accounts/<id>/v2/`

### **Need to batch process all files?**
→ Run `scripts/batch_process.py`
→ Reads all from `inputs/`
→ Writes all to `outputs/accounts/`

### **Need to customize prompts?**
→ Edit `templates/prompt_templates.py`
→ Modify conversation flows
→ Regenerate agents

### **Need to automate everything?**
→ Import `workflows/n8n-workflow.json` into n8n
→ Or use GitHub Actions from `.github/workflows/`

---

## 🎨 Customization Points

| To Customize... | Edit This File... | Impact |
|----------------|-------------------|---------|
| **Conversation flows** | `templates/prompt_templates.py` | Changes agent behavior |
| **Data structure** | `templates/*_schema.json` | Validation rules |
| **LLM provider** | `.env` → `LLM_PROVIDER` | API used for extraction |
| **Automation flow** | `workflows/n8n-workflow.json` | Processing pipeline |
| **Business logic** | `scripts/extract_account_data.py` | Extraction rules |
| **Prompt quality** | System prompts in scripts | LLM instructions |

---

## 🚀 Common Operations

### **Initialize New Project**
```bash
cd clara-automation
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt
cp .env.example .env
```

### **Add New Account**
```bash
# 1. Add demo transcript
inputs/demo_calls/newcompany_demo.txt

# 2. Process demo
python scripts/extract_account_data.py --input inputs/demo_calls/newcompany_demo.txt --output outputs/accounts/newcompany/v1/account_memo.json --stage demo

# 3. Generate v1 agent
python scripts/generate_agent_spec.py --account outputs/accounts/newcompany/v1/account_memo.json --output outputs/accounts/newcompany/v1/agent_spec.json

# 4. Later: Add onboarding and update to v2
```

### **Batch Process Everything**
```bash
python scripts/batch_process.py
# Reads all from inputs/
# Writes all to outputs/accounts/
```

### **Run Tests**
```bash
pytest tests/ -v
# or
python tests/test_extraction.py
```

### **Start Automation**
```bash
docker-compose up -d
# Access n8n at http://localhost:5678
```

---

## 📦 Clean Slate

To reset outputs and start fresh:

```bash
# Windows PowerShell
Remove-Item -Recurse -Force outputs/accounts/*

# Mac/Linux
rm -rf outputs/accounts/*
```

The folder structure remains, only generated files are removed.

---

## 🔒 Security Notes

### **Excluded from Git (.gitignore)**
- `.env` (contains API keys)
- `outputs/accounts/*/` (customer data)
- `inputs/*/*.txt` (except examples)
- `__pycache__/` (Python cache)
- `venv/` (virtual environment)

### **Safe to Commit**
- All `.py` scripts
- Documentation
- Example files
- Schemas and templates
- Workflow definitions

---

## ✅ Folder Health Checklist

- [ ] All files in correct directories
- [ ] README in each major directory
- [ ] Example files in inputs/
- [ ] Scripts have execute permissions
- [ ] .env configured (not committed)
- [ ] Documentation up to date
- [ ] Tests passing
- [ ] No sensitive data in git

---

**This structure is optimized for:**
- 🎯 Easy navigation
- 🔍 Quick file discovery
- 📦 Modular development
- 🚀 Scalable operations
- 📚 Self-documenting organization

**Last Updated:** March 5, 2026
