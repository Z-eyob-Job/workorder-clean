# workorder-clean

## Overview

A Python CLI tool that cleans and normalizes messy property work order CSVs. It standardizes dates, addresses, and status values, categorizes work orders by type (plumbing, electrical, general, etc.), and outputs cleaned data with summary reports.

## Tech Stack

- Python 3.11+
- click - CLI framework
- pandas - CSV processing
- pytest - testing

## Coding Conventions

- Type hints required on all functions
- No em-dashes in output or docstrings - use regular dashes only
- snake_case for functions and variables
- Descriptive variable names (no single letters except loop counters)
- Docstrings on every public function

## Project Structure

```
workorder-clean/
├── src/
│   └── workorder_clean/
│       ├── __init__.py
│       ├── cli.py          # click commands
│       ├── cleaner.py      # data cleaning logic
│       ├── categorizer.py  # work order categorization
│       └── reporter.py     # summary report generation
├── tests/
│   ├── __init__.py
│   ├── test_cleaner.py
│   ├── test_categorizer.py
│   └── test_reporter.py
├── examples/
│   └── sample_workorders.csv
├── pyproject.toml
└── CLAUDE.md
```

## Commands

- `workorder-clean clean <input.csv> -o <output.csv>` - Clean and normalize CSV
- `workorder-clean summary <input.csv>` - Generate summary report
- `workorder-clean validate <input.csv>` - Validate CSV structure and data

## Running and Testing

```bash
# Install in dev mode
pip install -e .

# Run CLI
workorder-clean --help
workorder-clean clean examples/sample_workorders.csv -o cleaned.csv

# Run tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=src/workorder_clean
```

## Guardrails

- Never commit secrets or credentials
- Never use print() in library code - use logging module
- Every CLI command must have --help text
- Every CLI command must have proper error handling with user-friendly messages
- Validate inputs before processing
