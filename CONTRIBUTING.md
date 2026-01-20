# Contributing to FHIR Migration Pipeline

Thank you for your interest in contributing! This document provides guidelines for contributing to the Agentic EHR Modernization project.

## 📋 Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [How to Contribute](#how-to-contribute)
- [Development Setup](#development-setup)
- [Pull Request Process](#pull-request-process)
- [Style Guidelines](#style-guidelines)

---

## 📜 Code of Conduct

This project adheres to a Code of Conduct. By participating, you agree to uphold a welcoming, inclusive environment for everyone.

**Key principles:**
- Be respectful and constructive
- Focus on what's best for the community
- Show empathy towards others

---

## 🚀 Getting Started

### Prerequisites

- Python 3.12+
- Git
- Docker (optional, for full stack)

### Quick Setup

```bash
# Fork and clone the repository
git clone https://github.com/YOUR_USERNAME/agentic-ehr-modernization.git
cd agentic-ehr-modernization

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt  # For testing

# Run the demo
python run_demo.py
```

---

## 🤝 How to Contribute

### Reporting Bugs

1. **Check existing issues** to avoid duplicates
2. Use the [Bug Report template](.github/ISSUE_TEMPLATE.md)
3. Include:
   - Clear description
   - Steps to reproduce
   - Expected vs actual behavior
   - Environment details (OS, Python version)

### Suggesting Features

1. Open a [Feature Request](.github/ISSUE_TEMPLATE.md)
2. Describe the use case
3. Explain why it benefits the project

### Submitting Code

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Write/update tests
5. Submit a Pull Request

---

## 💻 Development Setup

### Project Structure

```
├── orchestrator/     # LangGraph workflow
├── agent/            # A2A terminology service
├── config/           # Infrastructure configs
├── scripts/          # Operational scripts
├── tests/            # Test suites
└── docs/             # Documentation
```

### Running Tests

```bash
# Unit tests
pytest tests/ -v

# With coverage
pytest tests/ --cov=orchestrator --cov=agent

# Specific module
pytest tests/test_mapping.py -v
```

### Code Quality

```bash
# Format code
black .

# Lint
ruff check .

# Type checking
mypy orchestrator agent
```

---

## 🔄 Pull Request Process

1. **Update documentation** if needed
2. **Add tests** for new features
3. **Ensure CI passes** (all tests green)
4. **Request review** from maintainers
5. **Address feedback** promptly

### PR Title Format

```
type(scope): description

Examples:
feat(agent): add SNOMED-CT support
fix(orchestrator): resolve checkpoint race condition
docs(readme): update installation steps
```

---

## 📝 Style Guidelines

### Python

- Follow [PEP 8](https://pep8.org/)
- Use type hints
- Write docstrings (Google style)
- Max line length: 100 characters

```python
def map_code(
    source_code: str,
    target_system: str,
) -> Optional[MappingResult]:
    """
    Map a source code to a target coding system.

    Args:
        source_code: The code to map.
        target_system: Target system URI.

    Returns:
        MappingResult if found, None otherwise.
    """
    ...
```

### Commits

- Use [Conventional Commits](https://conventionalcommits.org/)
- Keep commits atomic and focused
- Write clear commit messages

---

## ⚠️ Important Notes

### Healthcare Data

- **Never commit real patient data**
- Use only synthetic data (Faker library)
- All demos must use mock services

### Security

- Never commit API keys or secrets
- Use environment variables
- Report security issues privately

---

## 🙏 Thank You!

Every contribution helps make healthcare interoperability better. We appreciate your time and effort!

Questions? Open a [Discussion](https://github.com/yourusername/agentic-ehr-modernization/discussions) or reach out to the maintainers.
