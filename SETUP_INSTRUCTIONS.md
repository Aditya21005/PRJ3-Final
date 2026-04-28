# Setup Instructions

## Project Structure Setup - COMPLETE ✓

The following has been successfully set up:

### Directory Structure
- ✓ `src/` - Source code directory
  - ✓ `agents/` - AI agent implementations
  - ✓ `models/` - Pydantic data models
  - ✓ `tools/` - MCP tool interfaces
  - ✓ `utils/` - Utility modules
- ✓ `tests/` - Test suite
  - ✓ `unit/` - Unit tests
  - ✓ `property/` - Property-based tests
  - ✓ `integration/` - Integration tests
  - ✓ `fixtures/` - Test data and fixtures
- ✓ `config/` - Configuration files
- ✓ `logs/` - Application logs

### Configuration Files
- ✓ `config/config.py` - Main configuration settings
- ✓ `config/logging_config.py` - Logging configuration
- ✓ `pytest.ini` - Pytest configuration
- ✓ `requirements.txt` - Python dependencies
- ✓ `setup.py` - Package setup script
- ✓ `.gitignore` - Git ignore rules
- ✓ `README.md` - Project documentation

## Next Steps: Install Dependencies

To complete the setup, you need to:

### 1. Create Virtual Environment (Recommended)

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**macOS/Linux:**
```bash
python -m venv venv
source venv/bin/activate
```

Or use the provided setup script:
```bash
setup_env.bat  # Windows only
```

### 2. Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Install Package in Development Mode

```bash
pip install -e .
```

### 4. Verify Installation

```bash
python verify_setup.py
```

## Core Dependencies

The following dependencies will be installed:

- **pydantic** (>=2.0.0) - Data validation and settings management
- **hypothesis** (>=6.0.0) - Property-based testing framework
- **crewai** (>=0.1.0) - CrewAI agent framework
- **python-dateutil** (>=2.8.0) - Date/time utilities
- **pytest** (>=7.0.0) - Testing framework
- **pytest-asyncio** (>=0.21.0) - Async testing support
- **structlog** (>=23.0.0) - Structured logging

## Special Notes

### ADK (Agent Development Kit)
ADK installation may require additional steps beyond pip. Please refer to the official ADK documentation for detailed installation instructions specific to your platform.

### CrewAI
CrewAI should install via pip, but if you encounter issues, check the official CrewAI documentation.

## Troubleshooting

### Issue: pip install fails
- Ensure you're using Python 3.9 or higher: `python --version`
- Upgrade pip: `pip install --upgrade pip`
- Try installing dependencies one at a time

### Issue: Virtual environment not activating
- On Windows, you may need to enable script execution:
  ```powershell
  Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
  ```

### Issue: Import errors
- Ensure virtual environment is activated
- Verify installation: `pip list`
- Reinstall in development mode: `pip install -e .`

## Verification

After completing the setup, run:
```bash
python verify_setup.py
```

You should see all checks passing (✓).
