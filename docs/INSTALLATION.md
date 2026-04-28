# Installation Guide

## Table of Contents

1. [System Requirements](#system-requirements)
2. [Quick Installation](#quick-installation)
3. [Detailed Installation Steps](#detailed-installation-steps)
4. [Verification](#verification)
5. [Configuration](#configuration)
6. [Troubleshooting](#troubleshooting)
7. [Uninstallation](#uninstallation)

## System Requirements

### Minimum Requirements

- **Operating System**: Windows 10+, macOS 10.14+, or Linux (Ubuntu 18.04+, CentOS 7+)
- **Python**: 3.9 or higher
- **RAM**: 2 GB minimum, 4 GB recommended
- **Disk Space**: 500 MB for installation, 1 GB recommended for data and logs
- **Internet**: Required for initial installation and MCP tool setup

### Recommended Requirements

- **Python**: 3.10 or 3.11
- **RAM**: 8 GB for large datasets
- **Disk Space**: 2 GB for extensive logging and reports
- **CPU**: Multi-core processor for parallel processing

### Dependencies

The following will be installed automatically:
- ADK (Agent Development Kit)
- CrewAI
- Pydantic v2.x
- Hypothesis (for testing)
- pytest and related testing tools
- Additional Python packages (see requirements.txt)

## Quick Installation

For experienced users, here's the quick setup:

```bash
# Clone repository
git clone <repository-url>
cd smart-budget-advisor

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install package
pip install -e .

# Verify installation
smart-budget-advisor --version

# Run with sample data
smart-budget-advisor data/sample_transactions.csv
```

## Detailed Installation Steps

### Step 1: Install Python

#### Windows

1. Download Python from [python.org](https://www.python.org/downloads/)
2. Run the installer
3. **Important**: Check "Add Python to PATH"
4. Verify installation:
   ```cmd
   python --version
   ```

#### macOS

Using Homebrew:
```bash
brew install python@3.11
python3 --version
```

Or download from [python.org](https://www.python.org/downloads/)

#### Linux

Ubuntu/Debian:
```bash
sudo apt update
sudo apt install python3.11 python3.11-venv python3-pip
python3 --version
```

CentOS/RHEL:
```bash
sudo yum install python39 python39-pip
python3 --version
```

### Step 2: Clone Repository

```bash
# Using HTTPS
git clone https://github.com/your-org/smart-budget-advisor.git

# Or using SSH
git clone git@github.com:your-org/smart-budget-advisor.git

# Navigate to directory
cd smart-budget-advisor
```

If you don't have git:
- Download ZIP from GitHub
- Extract to desired location
- Navigate to extracted directory

### Step 3: Create Virtual Environment

#### Windows

```cmd
# Create virtual environment
python -m venv venv

# Activate virtual environment
venv\Scripts\activate

# Verify activation (should show venv path)
where python
```

#### macOS/Linux

```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate

# Verify activation (should show venv path)
which python
```

**Note**: You'll need to activate the virtual environment each time you open a new terminal.

### Step 4: Install Dependencies

```bash
# Upgrade pip
pip install --upgrade pip

# Install requirements
pip install -r requirements.txt

# This will install:
# - ADK and CrewAI frameworks
# - Pydantic for data validation
# - Hypothesis for property-based testing
# - pytest and testing utilities
# - Other required packages
```

**Expected output**:
```
Collecting adk>=1.0.0
Collecting crewai>=0.1.0
Collecting pydantic>=2.0.0
...
Successfully installed adk-1.0.0 crewai-0.1.0 pydantic-2.5.0 ...
```

### Step 5: Install Package

```bash
# Install in development mode
pip install -e .

# This makes the 'smart-budget-advisor' command available
```

**Expected output**:
```
Obtaining file:///path/to/smart-budget-advisor
Installing collected packages: smart-budget-advisor
Successfully installed smart-budget-advisor-1.0.0
```

### Step 6: Verify Installation

```bash
# Check version
smart-budget-advisor --version

# Expected output:
# Smart Budget and Expense Advisor v1.0.0

# Show help
smart-budget-advisor --help

# Run tests
pytest

# Expected output:
# ===== test session starts =====
# ...
# ===== X passed in Y seconds =====
```

## Verification

### Basic Verification

Test with sample data:

```bash
# Run with sample CSV
smart-budget-advisor data/sample_transactions.csv

# Expected output:
# Smart Budget and Expense Advisor v1.0.0
# ========================================
# Processing transactions from: data/sample_transactions.csv
# ...
# ✓ Analysis complete! Reports saved to: output/
```

### Verify Output Files

```bash
# Check output directory
ls output/

# Expected files:
# financial_report_YYYY-MM-DD.json
# financial_report_YYYY-MM-DD.md
```

### Run Test Suite

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=term-missing

# Expected: >90% coverage
```

## Configuration

### Basic Configuration

Configuration file: `config/config.py`

```python
# Base currency
BASE_CURRENCY = "USD"

# Exchange rates (update as needed)
EXCHANGE_RATES = {
    "USD": 1.0,
    "EUR": 1.18,
    "GBP": 1.38,
    "INR": 0.013
}

# Anomaly detection threshold (standard deviations)
ANOMALY_THRESHOLD = 2.0

# A2A protocol settings
A2A_RETRY_ATTEMPTS = 3
A2A_RETRY_BACKOFF = 2  # seconds

# MCP tool timeouts (milliseconds)
MCP_TIMEOUT = 5000
```

### MCP Tool Configuration

For local development, MCP tools run on localhost:

```python
MCP_TOOLS = {
    "nlp_categorization": {
        "endpoint": "http://localhost:8001/categorize",
        "timeout": 5000
    },
    "visualization": {
        "endpoint": "http://localhost:8002/visualize",
        "timeout": 10000
    },
    "calculator": {
        "endpoint": "http://localhost:8003/calculate",
        "timeout": 3000
    }
}
```

For production, update with actual endpoints:

```python
MCP_TOOLS = {
    "nlp_categorization": {
        "endpoint": "https://api.example.com/nlp/categorize",
        "api_key": os.getenv("NLP_API_KEY"),
        "timeout": 5000
    },
    # ... other tools
}
```

### Environment Variables

Create `.env` file in project root:

```bash
# MCP Tool API Keys
NLP_API_KEY=your_nlp_api_key_here
VIZ_API_KEY=your_viz_api_key_here
CALC_API_KEY=your_calc_api_key_here

# MCP Tool Endpoints (optional)
NLP_ENDPOINT=http://localhost:8001
VIZ_ENDPOINT=http://localhost:8002
CALC_ENDPOINT=http://localhost:8003

# Logging level
LOG_LEVEL=INFO

# Output directory
OUTPUT_DIR=./output
```

Load environment variables:

```bash
# Linux/macOS
export $(cat .env | xargs)

# Windows (PowerShell)
Get-Content .env | ForEach-Object {
    $name, $value = $_.split('=')
    Set-Content env:\$name $value
}
```

### Logging Configuration

Configuration file: `config/logging_config.py`

```python
LOGGING_CONFIG = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'standard': {
            'format': '%(asctime)s [%(levelname)s] %(name)s: %(message)s'
        },
    },
    'handlers': {
        'file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': 'logs/smart_budget_advisor.log',
            'maxBytes': 10485760,  # 10MB
            'backupCount': 5,
            'formatter': 'standard'
        },
    },
    'root': {
        'level': 'INFO',
        'handlers': ['file']
    }
}
```

## Troubleshooting

### Common Installation Issues

#### Issue: Python version too old

**Error**:
```
ERROR: This package requires Python 3.9 or higher
```

**Solution**:
```bash
# Check Python version
python --version

# Install Python 3.9+ from python.org
# Or use pyenv to manage multiple versions
pyenv install 3.11.0
pyenv local 3.11.0
```

#### Issue: pip not found

**Error**:
```
'pip' is not recognized as an internal or external command
```

**Solution**:
```bash
# Windows
python -m ensurepip --upgrade

# Linux/macOS
sudo apt install python3-pip  # Ubuntu/Debian
sudo yum install python3-pip  # CentOS/RHEL
```

#### Issue: Permission denied during installation

**Error**:
```
ERROR: Could not install packages due to an EnvironmentError: [Errno 13] Permission denied
```

**Solution**:
```bash
# Don't use sudo with virtual environment
# Instead, ensure virtual environment is activated
source venv/bin/activate  # Linux/macOS
venv\Scripts\activate     # Windows

# Then install
pip install -r requirements.txt
```

#### Issue: Virtual environment activation fails

**Windows Error**:
```
cannot be loaded because running scripts is disabled on this system
```

**Solution**:
```powershell
# Run PowerShell as Administrator
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# Then activate
venv\Scripts\activate
```

#### Issue: Module not found after installation

**Error**:
```
ModuleNotFoundError: No module named 'src'
```

**Solution**:
```bash
# Ensure package is installed in development mode
pip install -e .

# Verify installation
pip list | grep smart-budget-advisor
```

#### Issue: ADK installation fails

**Error**:
```
ERROR: Could not find a version that satisfies the requirement adk
```

**Solution**:
```bash
# ADK may require additional setup
# Follow ADK-specific installation instructions
# Or install from source if needed

# Alternatively, check requirements.txt for correct package name
cat requirements.txt | grep -i adk
```

### Testing Issues

#### Issue: Tests fail with import errors

**Solution**:
```bash
# Ensure package is installed
pip install -e .

# Run tests from project root
cd /path/to/smart-budget-advisor
pytest
```

#### Issue: Hypothesis tests are slow

**Solution**:
```bash
# Reduce number of examples for faster testing
pytest --hypothesis-profile=dev

# Or configure in pytest.ini
```

### Runtime Issues

#### Issue: MCP tools not available

**Warning**:
```
Warning: NLP Categorization Tool unavailable
Falling back to rule-based categorization
```

**Solution**:
- For local development: Start MCP mock servers
- For production: Verify MCP endpoints in config
- System will continue with fallback behavior

#### Issue: Out of memory with large datasets

**Error**:
```
MemoryError: Unable to allocate array
```

**Solution**:
```bash
# Process data in smaller batches
# Split large CSV files
split -l 1000 large_file.csv batch_

# Process each batch
for file in batch_*; do
    smart-budget-advisor "$file" -o "output/${file}"
done
```

## Uninstallation

### Remove Package

```bash
# Deactivate virtual environment
deactivate

# Remove virtual environment
rm -rf venv  # Linux/macOS
rmdir /s venv  # Windows

# Remove package
pip uninstall smart-budget-advisor

# Remove project directory
cd ..
rm -rf smart-budget-advisor
```

### Clean Up

```bash
# Remove logs
rm -rf logs/

# Remove output files
rm -rf output/

# Remove cache
rm -rf __pycache__
rm -rf .pytest_cache
rm -rf .hypothesis
```

## Next Steps

After installation:

1. **Read Documentation**: Review [README.md](../README.md) and [USAGE_EXAMPLES.md](USAGE_EXAMPLES.md)
2. **Try Sample Data**: Run with provided sample files
3. **Configure MCP Tools**: Set up external services if needed
4. **Prepare Your Data**: Format your transactions as CSV or JSON
5. **Run Analysis**: Process your financial data
6. **Review Reports**: Examine generated insights and recommendations

## Getting Help

If you encounter issues:

1. Check this troubleshooting section
2. Review [USAGE_EXAMPLES.md](USAGE_EXAMPLES.md)
3. Run with `--verbose` flag for detailed logging
4. Check log files in `logs/` directory
5. Verify all dependencies are installed: `pip list`
6. Ensure Python version is 3.9+: `python --version`
7. Try with sample data to isolate issues

## Additional Resources

- [Architecture Documentation](ARCHITECTURE.md)
- [MCP Tools Guide](MCP_TOOLS.md)
- [A2A Protocol Documentation](A2A_PROTOCOL.md)
- [Usage Examples](USAGE_EXAMPLES.md)
- [Main README](../README.md)
