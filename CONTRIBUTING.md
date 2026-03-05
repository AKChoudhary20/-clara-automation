# Contributing to Clara Automation

Thank you for your interest in improving the Clara Automation pipeline!

## This is an Assignment Project

This project was created as an intern assignment to demonstrate:
- Systems thinking and automation design
- Practical engineering skills (APIs, data extraction, prompt engineering)
- Ability to handle ambiguity and missing data responsibly
- Documentation and code quality

While this is an assignment, improvements and suggestions are welcome for educational purposes.

---

## How to Contribute

### Reporting Issues

If you find a bug or have a suggestion:

1. Check if the issue already exists in GitHub Issues
2. If not, create a new issue with:
   - Clear description of the problem
   - Steps to reproduce (if bug)
   - Expected vs actual behavior
   - Your environment (OS, Python version, LLM provider)

### Code Contributions

#### Setting Up Development Environment

```bash
# Fork and clone the repository
git clone <your-fork-url>
cd clara-automation

# Create a virtual environment
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Install dependencies including dev tools
pip install -r requirements.txt
pip install black flake8 mypy pytest

# Run tests
pytest tests/ -v
```

#### Making Changes

1. **Create a branch**
   ```bash
   git checkout -b feature/your-feature-name
   # or
   git checkout -b fix/bug-description
   ```

2. **Make your changes**
   - Follow existing code style
   - Add docstrings to functions
   - Update documentation if needed
   - Add tests for new functionality

3. **Format code**
   ```bash
   # Format with black
   black scripts/ templates/ tests/
   
   # Check with flake8
   flake8 scripts/ templates/ tests/
   ```

4. **Test your changes**
   ```bash
   # Run all tests
   pytest tests/ -v
   
   # Test specific functionality
   python scripts/extract_account_data.py --help
   ```

5. **Commit with clear messages**
   ```bash
   git add .
   git commit -m "feat: add support for Spanish language prompts"
   # or
   git commit -m "fix: handle missing timezone in business hours"
   ```

   Use conventional commits:
   - `feat:` - New feature
   - `fix:` - Bug fix
   - `docs:` - Documentation changes
   - `test:` - Adding tests
   - `refactor:` - Code refactoring
   - `chore:` - Maintenance tasks

6. **Push and create Pull Request**
   ```bash
   git push origin feature/your-feature-name
   ```
   Then create a PR on GitHub with:
   - Description of changes
   - Why the change is needed
   - Any breaking changes
   - Screenshots if UI-related

---

## Code Style Guidelines

### Python Code

- Follow PEP 8
- Use type hints where possible
- Maximum line length: 100 characters
- Use descriptive variable names
- Add docstrings to all functions

**Example:**

```python
def extract_account_data(transcript: str, stage: str = "demo") -> Dict[str, Any]:
    """
    Extract structured account data from transcript
    
    Args:
        transcript: Full text of the call transcript
        stage: "demo" or "onboarding" (affects handling of unknowns)
    
    Returns:
        Structured account data dictionary
    
    Raises:
        Exception: If extraction fails
    """
    # Implementation
    pass
```

### Naming Conventions

- **Files:** `lowercase_with_underscores.py`
- **Functions:** `lowercase_with_underscores()`
- **Classes:** `PascalCase`
- **Constants:** `UPPERCASE_WITH_UNDERSCORES`
- **Private:** `_leading_underscore()`

### Documentation

- Update README.md if adding major features
- Update WORKFLOW_GUIDE.md if changing user workflows
- Update SETUP_GUIDE.md if changing installation
- Add inline comments for complex logic
- Keep documentation clear and concise

---

## Areas Where Contributions Are Welcome

### High Priority

1. **Error Handling**
   - Better retry logic for LLM API failures
   - Graceful degradation when providers fail
   - Input validation improvements

2. **Testing**
   - More comprehensive test coverage
   - Mock LLM responses for consistent testing
   - Integration tests for full pipeline

3. **Data Quality**
   - Better handling of edge cases in extraction
   - Validation rules for phone numbers, addresses
   - Detection of conflicting information

### Medium Priority

4. **LLM Providers**
   - Support for additional free-tier LLMs
   - Better prompt engineering
   - Response caching to reduce API calls

5. **Output Formats**
   - Export to additional formats (YAML, CSV)
   - Better changelog formatting
   - Diff visualization tools

6. **Automation**
   - More robust n8n workflows
   - Zapier/Make blueprint alternatives
   - GitHub Actions integration

### Nice to Have

7. **UI/Dashboard**
   - Simple web interface for viewing outputs
   - Visual diff viewer for v1 vs v2
   - Batch processing dashboard

8. **Internationalization**
   - Multi-language support
   - Timezone handling improvements
   - Regional phone number formatting

9. **Integrations**
   - Actual Retell API integration (when available)
   - ServiceTrade API connector
   - Other CRM integrations

---

## Testing Guidelines

### Adding Tests

All new features should include tests:

```python
# tests/test_new_feature.py
def test_new_extraction_field():
    """Test that new field is extracted correctly"""
    sample_data = {...}
    result = extract_new_field(sample_data)
    assert result == expected_value
```

### Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/test_extraction.py -v

# Run with coverage
pytest tests/ --cov=scripts --cov-report=html
```

---

## Questions?

- Open a GitHub Discussion
- Comment on relevant issues
- Check existing documentation

---

## Code of Conduct

- Be respectful and constructive
- Focus on the code, not the person
- Help others learn and grow
- This is an educational project - perfect code is not expected

---

## License

By contributing, you agree that your contributions will be licensed under the MIT License.

---

**Thank you for making Clara Automation better!**
