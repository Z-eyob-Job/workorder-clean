# workorder-clean: Spec Review, Plan, and Tasks

Generated: 2024

---

## /spec

### Spec Review Summary

#### Strengths
1. **Excellent traceability** - FR/NFR numbering with AC-x.x sub-numbering enables direct requirement-to-test mapping
2. **Testable acceptance criteria** - Most ACs are specific and measurable (e.g., "Converts MM/DD/YYYY to YYYY-MM-DD")
3. **Clear CLI interface** - Command signatures with flags, defaults, and examples are implementation-ready
4. **User personas ground requirements** - Patricia and Marcus provide real context for design decisions
5. **Priority levels defined** - MUST/SHOULD distinction helps scope MVP
6. **Input/output examples** - Concrete examples reduce ambiguity
7. **Exit code consistency** - NFR-3 defines clear exit code semantics

#### Gaps and Ambiguities Found

| ID | Section | Issue | Impact |
|----|---------|-------|--------|
| G1 | FR-1 | Empty CSV (headers only, no data) behavior undefined | Edge case failure |
| G2 | FR-1 | Non-UTF-8 encoding handling not specified | Silent corruption |
| G3 | FR-2 | DD-MM-YYYY vs MM-DD-YYYY ambiguity for dates like "01/02/2024" | Wrong date parsing |
| G4 | FR-2 | Dates without year (e.g., "3/15") not addressed | Undefined behavior |
| G5 | FR-3 | Compass directions (NW, SE) and "PO Box" casing unclear | Inconsistent output |
| G6 | FR-5 | Keyword matching: whole word vs substring not specified | "power" matches "powerpoint" |
| G7 | FR-5 | Case sensitivity of keyword matching not stated | Missed categorizations |
| G8 | FR-6 | Category column position in output not specified | Integration issues |
| G9 | FR-8 | Error vs warning threshold undefined | Inconsistent validation |
| G10 | FR-1 | Duplicate column headers behavior undefined | Crash or wrong data |
| G11 | FR-1 | Quoted fields with embedded commas/newlines not mentioned | Parse failures |
| G12 | NFR-1 | "Standard hardware" not defined | Untestable requirement |
| G13 | - | Empty file handling for clean/summary not specified | Crash or confusing output |
| G14 | - | Maximum field length not specified | Memory issues |

#### Revisions Applied

| Gap | Fix Applied |
|-----|-------------|
| Empty CSV behavior undefined | Added AC-1.6: headers-only files handled gracefully |
| Non-UTF-8 encoding handling | AC-1.2 updated: reject with suggestion |
| Quoted fields not mentioned | Added AC-1.7: RFC 4180 compliance |
| Duplicate headers undefined | Added AC-1.8: reject with error listing duplicates |
| Date ambiguity (01/02/2024) | AC-2.1 updated: US format assumed for ambiguous dates |
| Dates without year | Added AC-2.7: assume current year |
| Invalid calendar dates | Added AC-2.8: mark as INVALID_DATE |
| Compass directions (NW, SE) | Added AC-3.9: preserve uppercase |
| PO Box casing | Added AC-3.10: normalize to "PO Box" |
| Long addresses | Added AC-3.11: truncate at 500 chars |
| Keyword case sensitivity | Added AC-5.8: case-insensitive matching |
| Substring vs whole word | Added AC-5.9: word boundary matching |
| Empty descriptions | Added AC-5.10: categorize as GENERAL |
| Category column position | AC-6.1 updated: appended as last column |
| Output encoding undefined | Added AC-6.8: UTF-8 with LF endings |
| Error vs warning unclear | Added AC-8.8, AC-8.9: explicit definitions |
| "Standard hardware" vague | NFR-1.1 updated: 4-core, 8GB RAM, SSD |
| Max field length | Added NFR-1.4: 10,000 char limit |

#### New Acceptance Criteria Added
- **FR-1**: AC-1.6, AC-1.7, AC-1.8 (3 new)
- **FR-2**: AC-2.7, AC-2.8 (2 new)
- **FR-3**: AC-3.9, AC-3.10, AC-3.11 (3 new)
- **FR-5**: AC-5.8, AC-5.9, AC-5.10 (3 new)
- **FR-6**: AC-6.7, AC-6.8 (2 new)
- **FR-8**: AC-8.8, AC-8.9 (2 new)
- **NFR-1**: NFR-1.4 (1 new)

---

## /plan

### Architecture Overview

```
+-----------------------------------------------------------------+
|                         CLI Layer (click)                        |
|  +---------+    +---------+    +----------+                     |
|  |  clean  |    | summary |    | validate |                     |
|  +----+----+    +----+----+    +----+-----+                     |
|       |              |              |                            |
|       +--------------+--------------+                            |
|                      v                                           |
|              +---------------+                                   |
|              | Column Mapper |  (FR-9)                           |
|              +-------+-------+                                   |
+-----------------------+------------------------------------------+
                       v
+------------------------------------------------------------------+
|                      Core Processing Layer                        |
|                                                                   |
|  +------------+    +------------+    +-------------+             |
|  |  reader.py |---►| validator  |---►|  cleaner.py |             |
|  |   (FR-1)   |    |   (FR-8)   |    | (FR-2,3,4)  |             |
|  +------------+    +------------+    +------+------+             |
|                                             |                    |
|                                             v                    |
|                    +-------------+   +-------------+             |
|                    | reporter.py |◄--| categorizer |             |
|                    |   (FR-7)    |   |   (FR-5)    |             |
|                    +-------------+   +-------------+             |
+------------------------------------------------------------------+
                       |
                       v
+------------------------------------------------------------------+
|                       Output Layer                                |
|  +-------------+    +-------------+    +-------------+           |
|  | CSV Writer  |    | Text Report |    | JSON Report |           |
|  |   (FR-6)    |    |   (FR-7)    |    |   (FR-7)    |           |
|  +-------------+    +-------------+    +-------------+           |
+------------------------------------------------------------------+
```

### Data Flow

```
INPUT_CSV
    |
    v
+------------------+
| read_csv()       |  Validates encoding, structure, headers
| - UTF-8 check    |  Returns: DataFrame + ValidationResult
| - RFC 4180       |
| - Dup headers    |
+---------+--------+
          |
          v
+------------------+
| validate()       |  Checks required columns, data quality
| - Required cols  |  Returns: ValidationResult (errors/warnings)
| - Empty fields   |
| - Date parsing   |
+---------+--------+
          |
          v (if clean/summary command)
+------------------+
| clean_dataframe  |  Applies all normalizations
| - normalize_date |  Returns: Cleaned DataFrame
| - normalize_addr |
| - normalize_stat |
+---------+--------+
          |
          v
+------------------+
| categorize()     |  Adds category column
| - Keyword match  |  Returns: DataFrame with category
| - Word boundary  |
+---------+--------+
          |
          v
+------------------+
| Output           |  Write results
| - write_csv()    |
| - format_report  |
+------------------+
```

### File Structure

```
workorder-clean/
├── src/
│   └── workorder_clean/
│       ├── __init__.py           # Package init, version
│       ├── cli.py                # Click commands, global options
│       ├── reader.py             # CSV reading, encoding detection
│       ├── validator.py          # ValidationResult, validation logic
│       ├── cleaner.py            # Date/address/status normalization
│       ├── categorizer.py        # Keyword-based categorization
│       ├── reporter.py           # Summary report generation
│       ├── writer.py             # CSV output, file handling
│       └── models.py             # Dataclasses (ValidationResult, etc.)
├── tests/
│   ├── __init__.py
│   ├── conftest.py               # Pytest fixtures, sample data
│   ├── test_reader.py            # FR-1 tests
│   ├── test_validator.py         # FR-8 tests
│   ├── test_cleaner.py           # FR-2, FR-3, FR-4 tests
│   ├── test_categorizer.py       # FR-5 tests
│   ├── test_reporter.py          # FR-7 tests
│   ├── test_cli.py               # Integration tests, FR-6, FR-9, FR-10
│   └── fixtures/
│       ├── valid_workorders.csv
│       ├── messy_workorders.csv
│       ├── empty_workorders.csv
│       ├── invalid_encoding.csv
│       └── duplicate_headers.csv
├── examples/
│   └── sample_workorders.csv
├── pyproject.toml
├── CLAUDE.md
├── SPEC.md
└── README.md
```

### Dependencies

```toml
[project]
name = "workorder-clean"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
    "click>=8.1.0",
    "pandas>=2.0.0",
    "python-dateutil>=2.8.0",  # For natural language date parsing
]

[project.optional-dependencies]
dev = [
    "pytest>=7.0.0",
    "pytest-cov>=4.0.0",
]

[project.scripts]
workorder-clean = "workorder_clean.cli:main"
```

### Testing Strategy

| Layer | Test Type | Coverage Target | Tools |
|-------|-----------|-----------------|-------|
| Models | Unit | 100% | pytest |
| reader.py | Unit | 100% | pytest + fixtures |
| validator.py | Unit | 100% | pytest |
| cleaner.py | Unit | 100% (each AC) | pytest, parametrize |
| categorizer.py | Unit | 100% | pytest, parametrize |
| reporter.py | Unit | 100% | pytest |
| cli.py | Integration | All commands | click.testing.CliRunner |
| End-to-end | E2E | Happy path + errors | subprocess |

**Test naming convention**: `test_<module>_<function>_<scenario>`

**Parametrized tests for normalizations**:
```python
@pytest.mark.parametrize("input_date,expected", [
    ("3/15/2024", "2024-03-15"),      # AC-2.1
    ("01/02/2024", "2024-01-02"),     # AC-2.1 (US format)
    ("15-03-2024", "2024-03-15"),     # AC-2.2
    ("March 5, 2024", "2024-03-05"),  # AC-2.3
    ("2024-02-30", "INVALID_DATE"),   # AC-2.8
])
def test_normalize_date(input_date, expected):
    assert normalize_date(input_date) == expected
```

### Traceability Matrix

| Module | FRs Satisfied | NFRs Satisfied |
|--------|---------------|----------------|
| `models.py` | - | NFR-2 |
| `reader.py` | FR-1 (AC-1.1 to AC-1.8) | NFR-5.3 |
| `validator.py` | FR-8 (AC-8.1 to AC-8.9) | NFR-2, NFR-3 |
| `cleaner.py` | FR-2, FR-3, FR-4 | NFR-1.4 |
| `categorizer.py` | FR-5 (AC-5.1 to AC-5.10) | - |
| `reporter.py` | FR-7 (AC-7.1 to AC-7.7) | - |
| `writer.py` | FR-6 (AC-6.1 to AC-6.8) | NFR-5.2 |
| `cli.py` | FR-9, FR-10 | NFR-2, NFR-3, NFR-4 |

---

## /tasks

| ID | Title | Description | FRs | Complexity | Dependencies |
|----|-------|-------------|-----|------------|--------------|
| **T-01** | Project scaffolding | Create directory structure, pyproject.toml with dependencies (click, pandas, python-dateutil, pytest), src/workorder_clean/__init__.py with version. Verify `pip install -e .` works. | - | S | - |
| **T-02** | Models and validation dataclasses | Create models.py with `ValidationError` and `ValidationResult` dataclasses per the CSV validation skill. Include `add_error()`, `add_warning()` methods. | FR-8 | S | T-01 |
| **T-03** | CSV reader module | Implement reader.py: `read_csv()` function handling UTF-8 validation, RFC 4180 parsing, duplicate header detection, empty file handling. Return DataFrame + ValidationResult. | FR-1 | M | T-02 |
| **T-04** | Date normalization | Implement `normalize_date()` in cleaner.py: US format assumption for ambiguous dates, natural language parsing with python-dateutil, current year for year-less dates, INVALID_DATE for unparseable. | FR-2 | M | T-01 |
| **T-05** | Address normalization | Implement `normalize_address()` in cleaner.py: title case, street suffix normalization, compass direction preservation, PO Box handling, whitespace cleanup, 500-char truncation. | FR-3 | M | T-01 |
| **T-06** | Status normalization | Implement `normalize_status()` in cleaner.py: case-insensitive mapping to COMPLETED/OPEN/IN_PROGRESS/CANCELLED/UNKNOWN. | FR-4 | S | T-01 |
| **T-07** | Work order categorizer | Implement categorizer.py: keyword-to-category mapping with word boundary matching (regex `\b`), case-insensitive, priority order, GENERAL fallback. | FR-5 | M | T-01 |
| **T-08** | Validator module | Implement validator.py: `validate_csv()` checking required columns, empty fields, date parseability. Classify errors vs warnings per AC-8.8/AC-8.9. | FR-8 | M | T-02, T-03 |
| **T-09** | Reporter module | Implement reporter.py: `generate_summary()` returning counts by status/category, invalid dates. Support text/json/csv output formats. | FR-7 | M | T-04, T-06, T-07 |
| **T-10** | Writer module | Implement writer.py: `write_csv()` with UTF-8/LF output, --force overwrite logic, category column appending. | FR-6 | S | T-01 |
| **T-11** | CLI clean command | Implement `clean` command in cli.py with Click: INPUT_CSV arg, -o/--output, --force, column mapping flags, call reader->cleaner->categorizer->writer pipeline. | FR-6, FR-9, FR-10 | M | T-03, T-04, T-05, T-06, T-07, T-10 |
| **T-12** | CLI summary command | Implement `summary` command: INPUT_CSV arg, -o/--output, --format flag, column mapping. Call reader->cleaner->categorizer->reporter pipeline. | FR-7, FR-9, FR-10 | M | T-03, T-09 |
| **T-13** | CLI validate command | Implement `validate` command: INPUT_CSV arg, --strict flag, column mapping. Call reader->validator, format and print results, set exit codes. | FR-8, FR-9, FR-10 | M | T-03, T-08 |
| **T-14** | Test suite | Create comprehensive tests: unit tests for each module (parametrized for normalizations), CLI integration tests with CliRunner, test fixtures for edge cases. Target 90%+ coverage. | All | L | T-11, T-12, T-13 |
| **T-15** | Documentation and examples | Create README.md with installation, usage examples, sample output. Add examples/sample_workorders.csv with realistic test data. Verify all --help text is present. | - | S | T-14 |

### Task Dependency Graph

```
T-01 (scaffolding)
 |-- T-02 (models)
 |    |-- T-03 (reader)
 |    |    |-- T-08 (validator)
 |    |    |    +-- T-13 (validate cmd)
 |    |    |-- T-11 (clean cmd)
 |    |    +-- T-12 (summary cmd)
 |    +-- T-08 (validator)
 |-- T-04 (date norm)
 |    |-- T-09 (reporter)
 |    |    +-- T-12 (summary cmd)
 |    +-- T-11 (clean cmd)
 |-- T-05 (address norm)
 |    +-- T-11 (clean cmd)
 |-- T-06 (status norm)
 |    |-- T-09 (reporter)
 |    +-- T-11 (clean cmd)
 |-- T-07 (categorizer)
 |    |-- T-09 (reporter)
 |    +-- T-11 (clean cmd)
 +-- T-10 (writer)
      +-- T-11 (clean cmd)

T-11, T-12, T-13 --> T-14 (tests) --> T-15 (docs)
```

### Suggested Implementation Order

1. **Phase 1 - Foundation**: T-01, T-02
2. **Phase 2 - Core Logic** (parallelizable): T-03, T-04, T-05, T-06, T-07
3. **Phase 3 - Integration**: T-08, T-09, T-10
4. **Phase 4 - CLI**: T-11, T-12, T-13
5. **Phase 5 - Quality**: T-14, T-15
