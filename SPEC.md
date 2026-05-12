# workorder-clean Specification

## 1. Problem Statement

Property managers and maintenance teams often receive work order data from multiple sources - tenant portals, phone logs, email requests, and legacy systems - resulting in CSV files with inconsistent date formats (MM/DD/YYYY, YYYY-MM-DD, "March 5th"), malformed addresses, free-text status values ("done", "COMPLETED", "finished"), and missing category information. This makes reporting, trend analysis, and contractor coordination difficult. workorder-clean solves this by providing a CLI tool that normalizes messy work order CSVs into clean, consistent data with proper categorization, validation, and summary reporting.

## 2. User Personas

### Persona 1: Property Manager (Patricia)
- **Role**: Manages 50+ residential units across 5 properties
- **Technical Level**: Comfortable with basic command-line tools
- **Pain Points**: Receives work orders from 3 different systems, spends hours manually fixing data before monthly reports
- **Goals**: Quickly clean CSVs for import into property management software, get summary of work order types for budgeting
- **Usage Pattern**: Runs tool weekly on batch exports, needs reliable error messages when data is malformed

### Persona 2: Maintenance Business Owner (Marcus)
- **Role**: Owns a small maintenance company serving multiple property managers
- **Technical Level**: Basic terminal usage, runs scripts others have set up
- **Pain Points**: Receives work orders in inconsistent formats from different clients, needs to validate data before accepting jobs
- **Goals**: Validate incoming CSVs meet expected format, categorize work orders to assign to correct technicians
- **Usage Pattern**: Runs validation on every incoming file, needs clear pass/fail output for quick decisions

## 3. Functional Requirements

### FR-1: CSV Input Parsing
- **Description**: The tool shall read CSV files with configurable column mapping
- **Priority**: MUST
- **Acceptance Criteria**:
  - AC-1.1: Accepts CSV files with headers
  - AC-1.2: Handles UTF-8 encoded files; rejects non-UTF-8 with error message suggesting encoding conversion
  - AC-1.3: Handles files with up to 50 columns
  - AC-1.4: Exits with error code 1 and message if file not found
  - AC-1.5: Exits with error code 1 and message if file is not valid CSV
  - AC-1.6: Handles empty CSV (headers only, no data rows) gracefully - clean outputs empty CSV with headers, summary shows zero counts, validate passes
  - AC-1.7: Handles quoted fields containing commas, newlines, and quotes (RFC 4180 compliant)
  - AC-1.8: Exits with error code 1 if duplicate column headers detected, listing the duplicates

### FR-2: Date Normalization
- **Description**: The tool shall normalize date fields to ISO 8601 format (YYYY-MM-DD)
- **Priority**: MUST
- **Acceptance Criteria**:
  - AC-2.1: Converts MM/DD/YYYY to YYYY-MM-DD (US format assumed for ambiguous dates like 01/02/2024 = January 2nd)
  - AC-2.2: Converts DD-MM-YYYY to YYYY-MM-DD (only when day > 12, making format unambiguous)
  - AC-2.3: Converts natural language dates ("March 5, 2024") to YYYY-MM-DD
  - AC-2.4: Converts "5th March 2024" style to YYYY-MM-DD
  - AC-2.5: Preserves already-valid ISO 8601 dates
  - AC-2.6: Marks unparseable dates as "INVALID_DATE" in output
  - AC-2.7: Dates without year (e.g., "3/15", "March 5") assume current year
  - AC-2.8: Rejects invalid calendar dates (e.g., "2024-02-30") as "INVALID_DATE"

### FR-3: Address Normalization
- **Description**: The tool shall normalize address fields to a consistent format
- **Priority**: MUST
- **Acceptance Criteria**:
  - AC-3.1: Capitalizes first letter of each word (title case)
  - AC-3.2: Normalizes "St" / "St." / "Street" to "St"
  - AC-3.3: Normalizes "Ave" / "Ave." / "Avenue" to "Ave"
  - AC-3.4: Normalizes "Rd" / "Rd." / "Road" to "Rd"
  - AC-3.5: Normalizes "Dr" / "Dr." / "Drive" to "Dr"
  - AC-3.6: Normalizes "Apt" / "Apt." / "Apartment" / "Unit" / "#" to "Apt"
  - AC-3.7: Trims leading/trailing whitespace
  - AC-3.8: Collapses multiple spaces to single space
  - AC-3.9: Preserves uppercase for compass directions (N, S, E, W, NE, NW, SE, SW)
  - AC-3.10: Preserves uppercase for "PO Box" (normalized from "P.O. Box", "PO BOX", "Post Office Box")
  - AC-3.11: Truncates addresses longer than 500 characters with "..." suffix

### FR-4: Status Normalization
- **Description**: The tool shall normalize status values to a defined set
- **Priority**: MUST
- **Acceptance Criteria**:
  - AC-4.1: Maps "done" / "completed" / "finished" / "closed" (case-insensitive) to "COMPLETED"
  - AC-4.2: Maps "open" / "new" / "pending" / "submitted" (case-insensitive) to "OPEN"
  - AC-4.3: Maps "in progress" / "in-progress" / "working" / "assigned" (case-insensitive) to "IN_PROGRESS"
  - AC-4.4: Maps "cancelled" / "canceled" / "void" (case-insensitive) to "CANCELLED"
  - AC-4.5: Marks unrecognized status values as "UNKNOWN"

### FR-5: Work Order Categorization
- **Description**: The tool shall categorize work orders based on description text
- **Priority**: MUST
- **Acceptance Criteria**:
  - AC-5.1: Categorizes as "PLUMBING" when description contains: leak, faucet, toilet, drain, pipe, water heater, plumb
  - AC-5.2: Categorizes as "ELECTRICAL" when description contains: outlet, switch, light, wire, breaker, electric, power
  - AC-5.3: Categorizes as "HVAC" when description contains: heat, ac, air condition, furnace, thermostat, hvac, vent
  - AC-5.4: Categorizes as "APPLIANCE" when description contains: refrigerator, stove, oven, dishwasher, washer, dryer, microwave
  - AC-5.5: Categorizes as "STRUCTURAL" when description contains: door, window, roof, floor, wall, ceiling, foundation
  - AC-5.6: Categorizes as "GENERAL" when no other category matches
  - AC-5.7: Uses first matching category when multiple keywords present (priority order as listed)
  - AC-5.8: Keyword matching is case-insensitive ("LEAK" matches same as "leak")
  - AC-5.9: Keywords match as whole words only using word boundaries (e.g., "power" does not match "powerpoint")
  - AC-5.10: Empty or whitespace-only descriptions are categorized as "GENERAL"

### FR-6: Clean Command Output
- **Description**: The `clean` command shall output a normalized CSV file
- **Priority**: MUST
- **Acceptance Criteria**:
  - AC-6.1: Outputs CSV with all original columns plus "category" column appended as the last column
  - AC-6.2: Writes to path specified by -o/--output flag
  - AC-6.3: Defaults to "cleaned_<input_filename>.csv" if no output specified
  - AC-6.4: Overwrites existing file if --force flag provided
  - AC-6.5: Exits with error code 1 if output file exists and --force not provided
  - AC-6.6: Prints row count to stderr on success
  - AC-6.7: Preserves all non-mapped columns unchanged (pass-through)
  - AC-6.8: Output CSV uses UTF-8 encoding with LF line endings

### FR-7: Summary Command
- **Description**: The `summary` command shall generate a summary report
- **Priority**: MUST
- **Acceptance Criteria**:
  - AC-7.1: Outputs total work order count
  - AC-7.2: Outputs count by status (COMPLETED, OPEN, IN_PROGRESS, CANCELLED, UNKNOWN)
  - AC-7.3: Outputs count by category (PLUMBING, ELECTRICAL, HVAC, APPLIANCE, STRUCTURAL, GENERAL)
  - AC-7.4: Outputs count of invalid dates found
  - AC-7.5: Outputs to stdout by default
  - AC-7.6: Outputs to file if -o/--output flag provided
  - AC-7.7: Supports --format flag with values: text (default), json, csv

### FR-8: Validate Command
- **Description**: The `validate` command shall check CSV structure and data quality
- **Priority**: MUST
- **Acceptance Criteria**:
  - AC-8.1: Checks for required columns: date, address, status, description (using mapped names if provided)
  - AC-8.2: Reports missing required columns with column names - this is an ERROR
  - AC-8.3: Reports count of rows with unparseable dates - this is a WARNING
  - AC-8.4: Reports count of rows with empty required fields - this is a WARNING
  - AC-8.5: Exits with code 0 if validation passes (no ERRORS; warnings allowed)
  - AC-8.6: Exits with code 1 if validation fails (any ERRORS present)
  - AC-8.7: Supports --strict flag that treats warnings as errors (exit 1 if any warnings)
  - AC-8.8: ERRORS are: missing required columns, file not found, invalid CSV structure, non-UTF-8 encoding
  - AC-8.9: WARNINGS are: unparseable dates, empty fields, unrecognized status values

### FR-9: Column Mapping
- **Description**: The tool shall support custom column name mapping
- **Priority**: SHOULD
- **Acceptance Criteria**:
  - AC-9.1: Accepts --date-col flag to specify date column name
  - AC-9.2: Accepts --address-col flag to specify address column name
  - AC-9.3: Accepts --status-col flag to specify status column name
  - AC-9.4: Accepts --description-col flag to specify description column name
  - AC-9.5: Defaults to "date", "address", "status", "description" if not specified

### FR-10: Quiet and Verbose Modes
- **Description**: The tool shall support different output verbosity levels
- **Priority**: SHOULD
- **Acceptance Criteria**:
  - AC-10.1: --quiet/-q flag suppresses all non-error output
  - AC-10.2: --verbose/-v flag shows detailed processing information
  - AC-10.3: Default mode shows summary information only

## 4. Non-Functional Requirements

### NFR-1: Performance
- **Description**: The tool shall process files efficiently
- **Criteria**:
  - NFR-1.1: Process 10,000 rows in under 5 seconds on reference hardware (4-core CPU, 8GB RAM, SSD)
  - NFR-1.2: Memory usage shall not exceed 500MB for 10,000 row file
  - NFR-1.3: Startup time shall be under 1 second
  - NFR-1.4: Field length limit of 10,000 characters per cell; longer fields truncated with warning

### NFR-2: Error Handling
- **Description**: The tool shall handle errors gracefully
- **Criteria**:
  - NFR-2.1: All errors shall be written to stderr
  - NFR-2.2: Error messages shall include actionable guidance
  - NFR-2.3: Stack traces shall only appear in --verbose mode
  - NFR-2.4: Tool shall never crash with unhandled exception

### NFR-3: Exit Codes
- **Description**: The tool shall use consistent exit codes
- **Criteria**:
  - NFR-3.1: Exit code 0 for success
  - NFR-3.2: Exit code 1 for user error (bad input, missing file)
  - NFR-3.3: Exit code 2 for system error (permissions, disk full)

### NFR-4: Logging
- **Description**: The tool shall provide structured logging
- **Criteria**:
  - NFR-4.1: Use Python logging module, not print()
  - NFR-4.2: Support --log-level flag (DEBUG, INFO, WARNING, ERROR)
  - NFR-4.3: Log to stderr by default
  - NFR-4.4: Support --log-file flag for file output

### NFR-5: Compatibility
- **Description**: The tool shall be cross-platform
- **Criteria**:
  - NFR-5.1: Run on Python 3.11+
  - NFR-5.2: Run on macOS, Linux, and Windows
  - NFR-5.3: Handle both LF and CRLF line endings in input

## 5. CLI Interface Spec

### Global Options
```
workorder-clean [OPTIONS] COMMAND [ARGS]

Options:
  --version          Show version and exit
  --help             Show help message and exit
  -q, --quiet        Suppress non-error output
  -v, --verbose      Show detailed output
  --log-level LEVEL  Set log level [DEBUG|INFO|WARNING|ERROR]
  --log-file PATH    Write logs to file
```

### clean Command
```
workorder-clean clean [OPTIONS] INPUT_CSV

Clean and normalize a work order CSV file.

Arguments:
  INPUT_CSV           Path to input CSV file [required]

Options:
  -o, --output PATH       Output file path [default: cleaned_<input>.csv]
  --force                 Overwrite output file if exists
  --date-col NAME         Date column name [default: date]
  --address-col NAME      Address column name [default: address]
  --status-col NAME       Status column name [default: status]
  --description-col NAME  Description column name [default: description]
  --help                  Show help message and exit

Examples:
  workorder-clean clean workorders.csv
  workorder-clean clean workorders.csv -o clean_output.csv
  workorder-clean clean workorders.csv --date-col "Work Date" --force
```

### summary Command
```
workorder-clean summary [OPTIONS] INPUT_CSV

Generate a summary report from a work order CSV.

Arguments:
  INPUT_CSV           Path to input CSV file [required]

Options:
  -o, --output PATH   Write report to file instead of stdout
  --format FORMAT     Output format [text|json|csv] [default: text]
  --date-col NAME     Date column name [default: date]
  --address-col NAME  Address column name [default: address]
  --status-col NAME   Status column name [default: status]
  --description-col NAME  Description column name [default: description]
  --help              Show help message and exit

Examples:
  workorder-clean summary workorders.csv
  workorder-clean summary workorders.csv --format json
  workorder-clean summary workorders.csv -o report.txt
```

### validate Command
```
workorder-clean validate [OPTIONS] INPUT_CSV

Validate CSV structure and data quality.

Arguments:
  INPUT_CSV           Path to input CSV file [required]

Options:
  --strict            Treat warnings as errors
  --date-col NAME     Date column name [default: date]
  --address-col NAME  Address column name [default: address]
  --status-col NAME   Status column name [default: status]
  --description-col NAME  Description column name [default: description]
  --help              Show help message and exit

Examples:
  workorder-clean validate workorders.csv
  workorder-clean validate workorders.csv --strict
  workorder-clean validate incoming.csv --status-col "Status Code"
```

## 6. Input/Output Examples

### Sample Input CSV (multiple rows showing edge cases)
```csv
id,date,address,status,description,tenant_name
1001,3/15/2024,123 main street apt 4b,Done,Kitchen faucet leaking under sink,John Smith
1002,01/02/2024,456 oak avenue NW,in progress,No heat in unit,Jane Doe
1003,March 5th 2024,789 elm rd. unit #12,pending,,Bob Wilson
1004,2024-13-45,100 pine st,completed,Replace outlet,Alice Brown
```

### clean Command Output
```csv
id,date,address,status,description,tenant_name,category
1001,2024-03-15,123 Main St Apt 4b,COMPLETED,Kitchen faucet leaking under sink,John Smith,PLUMBING
1002,2024-01-02,456 Oak Ave NW,IN_PROGRESS,No heat in unit,Jane Doe,HVAC
1003,2024-03-05,789 Elm Rd Apt 12,OPEN,,Bob Wilson,GENERAL
1004,INVALID_DATE,100 Pine St,COMPLETED,Replace outlet,Alice Brown,ELECTRICAL
```

Note: Row 1002 date "01/02/2024" parsed as January 2nd (US format). Row 1003 empty description categorized as GENERAL. Row 1004 invalid date preserved as INVALID_DATE.

### summary Command Output (text format)
```
Work Order Summary Report
=========================

Total Work Orders: 1

By Status:
  COMPLETED:   1
  OPEN:        0
  IN_PROGRESS: 0
  CANCELLED:   0
  UNKNOWN:     0

By Category:
  PLUMBING:    1
  ELECTRICAL:  0
  HVAC:        0
  APPLIANCE:   0
  STRUCTURAL:  0
  GENERAL:     0

Data Quality:
  Invalid Dates: 0
```

### summary Command Output (json format)
```json
{
  "total": 1,
  "by_status": {
    "COMPLETED": 1,
    "OPEN": 0,
    "IN_PROGRESS": 0,
    "CANCELLED": 0,
    "UNKNOWN": 0
  },
  "by_category": {
    "PLUMBING": 1,
    "ELECTRICAL": 0,
    "HVAC": 0,
    "APPLIANCE": 0,
    "STRUCTURAL": 0,
    "GENERAL": 0
  },
  "data_quality": {
    "invalid_dates": 0
  }
}
```

### validate Command Output (pass)
```
Validation PASSED

Checked: 1 rows
Required columns: OK
Date parsing: 1/1 valid (100%)
Empty fields: 0
```
Exit code: 0

### validate Command Output (fail)
```
Validation FAILED

Errors:
  - Missing required column: status

Warnings:
  - 3 rows have unparseable dates
  - 2 rows have empty description field

Checked: 100 rows
```
Exit code: 1

## 7. Acceptance Criteria Checklist

### Core Functionality
- [ ] FR-1: CSV files are parsed correctly with headers (AC-1.1 - AC-1.8)
- [ ] FR-2: Dates are normalized to ISO 8601 format (AC-2.1 - AC-2.8)
- [ ] FR-3: Addresses are normalized consistently (AC-3.1 - AC-3.11)
- [ ] FR-4: Status values are mapped to standard set (AC-4.1 - AC-4.5)
- [ ] FR-5: Work orders are categorized by description (AC-5.1 - AC-5.10)

### Commands
- [ ] FR-6: clean command outputs normalized CSV (AC-6.1 - AC-6.8)
- [ ] FR-7: summary command generates report in all formats (AC-7.1 - AC-7.7)
- [ ] FR-8: validate command checks structure and quality (AC-8.1 - AC-8.9)

### Configuration
- [ ] FR-9: Custom column mapping works for all columns (AC-9.1 - AC-9.5)
- [ ] FR-10: Quiet and verbose modes work correctly (AC-10.1 - AC-10.3)

### Non-Functional
- [ ] NFR-1: Performance meets requirements (10k rows < 5 sec on reference hardware)
- [ ] NFR-2: Errors are handled gracefully with guidance
- [ ] NFR-3: Exit codes are consistent
- [ ] NFR-4: Logging is properly implemented
- [ ] NFR-5: Tool works cross-platform

### Edge Cases (derived from ACs)
- [ ] Empty CSV file (headers only) handled gracefully (AC-1.6)
- [ ] Quoted fields with embedded delimiters parsed correctly (AC-1.7)
- [ ] Duplicate column headers rejected with clear error (AC-1.8)
- [ ] Ambiguous dates parsed as US format MM/DD/YYYY (AC-2.1)
- [ ] Dates without year assume current year (AC-2.7)
- [ ] Compass directions preserved uppercase in addresses (AC-3.9)
- [ ] Keyword matching uses word boundaries (AC-5.9)
- [ ] Long fields truncated with warning (NFR-1.4)

### Documentation
- [ ] All commands have --help text
- [ ] README includes installation and usage examples
- [ ] Error messages are actionable
