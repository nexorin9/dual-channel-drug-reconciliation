# Dual-Channel Drug Reconciliation System

A three-way data comparison tool for hospital dual-channel drugs (national negotiated drugs), comparing "pharmacy in-stock/in-transit → HIS billing → medical insurance upload" data, outputting anomaly ledgers and printable sign-off documents.

## Features

- **Three-way Comparison Rule DSL Engine**: Field-level precise matching by "drug code + specification + batch number", with fuzzy degraded matching when mapping tables are missing
- **Anomaly Classifier**: Classifies comparison results into missing billing, in-transit (billed but not in stock), and stock discrepancies (batch-level)
- **Reconciliation Statement Generator**: Generates printable reconciliation statements following院内公文习惯 (institutional document conventions) with signature blocks
- **CLI Entry Point**: Complete import → compare → report workflow in one command
- **Audit Logs**: Detailed records of each reconciliation operation, compliant with飞检/内审 requirements
- **Data Quality Check**: Validates field completeness on import, outputs quality reports
- **Multi-format Export**: Supports CSV/Excel/JSON export of anomaly ledgers

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run reconciliation (using sample data)
python main.py \
  --pharmacy data/sample/pharmacy_stock_sample.csv \
  --his data/sample/his_billing_sample.csv \
  --medical data/sample/medical_upload_sample.csv \
  --mapping data/sample/drug_code_mapping.yaml \
  --output output/

# 3. View output
# - Anomaly ledger: output/anomaly_records.csv
# - Reconciliation report: output/reconciliation_report.html
```

## Project Structure

```
dual-channel-drug-reconciliation/
├── src/
│   ├── __init__.py
│   ├── data_loader.py         # Data loading module
│   ├── reconciliation_engine.py # Three-way comparison rule DSL
│   ├── anomaly_classifier.py  # Anomaly classifier
│   ├── confidence_scorer.py   # Confidence scoring
│   ├── report_generator.py    # Reconciliation statement generator
│   ├── printable_output.py    # Printable format output
│   ├── audit_logger.py        # Audit logging
│   ├── code_mapper.py         # Drug code mapping
│   ├── in_transit_handler.py  # In-transit drug handler
│   ├── degraded_matcher.py   # Degraded matching
│   ├── data_validator.py      # Data quality check
│   ├── config_manager.py     # Configuration file management
│   ├── summary_stats.py      # Anomaly summary statistics
│   ├── logging_config.py     # Logging configuration
│   ├── error_handler.py      # Error handling
│   └── cli.py                # CLI entry point
├── tests/                     # Unit tests
│   ├── __init__.py
│   ├── test_data_loader.py
│   ├── test_reconciliation_engine.py
│   ├── test_anomaly_classifier.py
│   ├── test_confidence_scorer.py
│   ├── test_report_generator.py
│   ├── test_printable_output.py
│   ├── test_audit_logger.py
│   ├── test_code_mapper.py
│   ├── test_in_transit_handler.py
│   ├── test_degraded_matcher.py
│   ├── test_data_validator.py
│   ├── test_config_manager.py
│   ├── test_summary_stats.py
│   ├── test_logging_config.py
│   ├── test_error_handler.py
│   ├── test_integration.py
│   └── test_cli.py
├── data/sample/               # Desensitized sample data
│   ├── pharmacy_stock_sample.csv   # Pharmacy in-stock ledger sample
│   ├── his_billing_sample.csv     # HIS billing record sample
│   ├── medical_upload_sample.csv   # Medical insurance upload record sample
│   ├── drug_code_mapping.yaml      # Drug code mapping table sample
│   └── README.md                   # Sample data description
├── config/                    # Configuration file templates
│   ├── default_config.yaml     # Default configuration
│   ├── mapping_template.yaml  # Mapping table template
│   ├── time_windows_template.yaml  # Time window configuration template
│   ├── scoring_weights_template.yaml  # Scoring weights configuration template
│   └── anomaly_thresholds_template.yaml  # Anomaly threshold configuration template
├── templates/                 # Report templates
│   └── reconciliation_report.html  # Reconciliation statement template
├── scripts/                   # Utility scripts
│   ├── validate_end_to_end.py # End-to-end validation script
│   └── run_demo.bat           # Windows one-click run script
├── output/                    # Output directory (generated at runtime)
├── logs/                      # Log directory (generated at runtime)
├── coverage/                  # Test coverage reports
├── README.md                  # This file
├── requirements.txt           # Python dependencies
└── main.py                    # Project entry point
```

## Installation

### Environment Requirements

- Python 3.8 or higher
- Supports Windows/Linux/macOS

### Installation Steps

```bash
# 1. Clone project (omitted)
# 2. Enter project directory
cd dual-channel-drug-reconciliation

# 3. Create virtual environment (recommended)
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# 4. Install dependencies
pip install -r requirements.txt

# 5. Verify installation
python main.py --help
```

### Dependency Reference

| Package | Version | Purpose |
|--------|---------|---------|
| pandas | >=2.0.0 | Data loading and processing |
| pyyaml | >=6.0 | Configuration file parsing |
| pytest | >=7.0.0 | Unit test framework |
| pytest-cov | >=4.0.0 | Test coverage |
| jinja2 | >=3.0.0 | Report template rendering |

## Usage

### Basic Usage

```bash
python main.py \
  --pharmacy <pharmacy in-stock ledger CSV path> \
  --his <HIS billing record CSV path> \
  --medical <medical insurance upload record CSV path> \
  --mapping <drug code mapping YAML path> \
  --output <output directory path>
```

### Full Parameter Reference

| Parameter | Required | Description | Example |
|-----------|----------|-------------|
| `--pharmacy` | Yes | Pharmacy in-stock ledger CSV file path | `data/stock.csv` |
| `--his` | Yes | HIS billing record CSV file path | `data/his.csv` |
| `--medical` | Yes | Medical insurance upload record CSV file path | `data/medical.csv` |
| `--mapping` | Yes | Drug code mapping YAML file path | `config/mapping.yaml` |
| `--output` | Yes | Output directory path (auto-created) | `output/` |
| `--format` | No | Report output format, default `html` | `html` / `pdf` |
| `--config` | No | Configuration file path, default `config/default_config.yaml` | `config/custom.yaml` |
| `--interactive` | No | Enable interactive confirmation mode | - |
| `--verbose` | No | Show detailed logs | - |
| `--chunk-size` | No | Batch size for large file processing, default 10000 | `20000` |

### Data Format Reference

#### Pharmacy In-Stock Ledger CSV Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| Drug Code | String | Yes | Unique drug code in pharmacy system |
| Specification | String | Yes | Drug specification, e.g. `0.25g*24capsules` |
| Batch Number | String | Yes | Drug batch number for traceability |
| Stock Quantity | Integer | Yes | Current inventory quantity |
| Expiry Date | Date | Yes | Drug expiry date, format YYYY-MM-DD |

#### HIS Billing Record CSV Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| Drug Code | String | Yes | Drug code in HIS system |
| Specification | String | Yes | Drug specification |
| Billing Time | DateTime | Yes | Billing timestamp, format YYYY-MM-DD HH:MM:SS |
| Billing Quantity | Integer | Yes | Billing quantity for this entry |
| Patient ID (desensitized) | String | No | Desensitized patient identifier |

#### Medical Insurance Upload Record CSV Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| Drug Code | String | Yes | Drug code in medical insurance system |
| Specification | String | Yes | Drug specification |
| Upload Time | DateTime | Yes | Upload timestamp to medical insurance platform |
| Upload Quantity | Integer | Yes | Upload quantity for this entry |
| Medical Insurance Payment Amount | Float | Yes | Medical insurance payment amount (CNY) |

### Configuration Reference

#### Drug Code Mapping Table (YAML)

```yaml
version: "1.0"

mappings:
  - pharmacy_code: "P001"        # Pharmacy code
    his_code: "H001"             # HIS code
    medical_code: "M001"         # Medical insurance code
    drug_name: "Amoxicillin Capsules"      # Drug name (optional)
    specification: "0.25g*24capsules"  # Specification (optional)
    unit: "box"                    # Unit (optional)
    version: "1.0"
    created_at: "2026-01-01"
    updated_at: "2026-01-01"
```

#### Time Window Configuration

Configure in-transit drug判定时间窗口 in `config/default_config.yaml`:

```yaml
time_window_hours: 24  # Default 24 hours, in-transit within window is normal
```

#### Anomaly Classification Thresholds

```yaml
anomaly_thresholds:
  quantity_diff_ratio: 0.05   # Quantity difference threshold (5%)
  confidence_threshold: 0.6   # Confidence threshold
```

#### Scoring Weights Configuration

```yaml
scoring_weights:
  exact_match: 1.0           # Exact match
  fuzzy_match: 0.8           # Fuzzy match
  degraded_match: 0.6         # Degraded match
  time_window_bonus: 0.1      # Time window bonus
  time_window_penalty: -0.2   # Time window penalty
  missing_billing: 0.3        # Missing billing weight
  stock_mismatch: 0.2         # Stock mismatch weight
  in_transit: 0.1             # In-transit weight
```

### Output Reference

#### Anomaly Ledger CSV

Fields include:

- `Drug Code` / `Drug Name` / `Specification` / `Batch Number`
- `Anomaly Type`: MISSING_BILLING, IN_TRANSIT, STOCK_MISMATCH
- `Confidence`: 0.0-1.0, higher score means higher confidence of anomaly
- `Match Status`: EXACT, FUZZY, DEGRADED
- `Anomaly Description`: Brief description of discrepancy cause

#### Reconciliation Statement HTML

Contains:

- Title: Reconciliation Statement
- Date Range: Reconciliation time period
- Anomaly Summary: Statistics of various anomaly types
- Anomaly Detail Table: Detailed information for each anomaly
- Signature Block: Department director signature, Medical insurance office signature, Date field

## FAQ

### Q1: Error "File does not exist" when running

**A**: Please check if the file path is correct. The path should be relative to the current working directory, or use an absolute path.

```bash
# Wrong example (file doesn't exist)
python main.py --pharmacy data/stock.csv ...

# Correct example
python main.py --pharmacy data/sample/pharmacy_stock_sample.csv ...
```

### Q2: What to do when mapping table is missing drug codes?

**A**: The program will generate `unmapped_codes.csv` listing all unmapped drug codes. Please supplement the mapping table and rerun.

### Q3: How to adjust anomaly detection thresholds?

**A**: Modify the `anomaly_thresholds` configuration in `config/default_config.yaml`.

### Q4: Report generation failed, what to do?

**A**: Check if `templates/reconciliation_report.html` template exists in the `templates/` directory. The program has a fallback mechanism - even if the template is missing, it will generate a basic HTML report.

### Q5: Out of memory when processing large files?

**A**: Use `--chunk-size` parameter for batch processing:

```bash
python main.py ... --chunk-size 5000
```

### Q6: How to view detailed logs?

**A**: Use `--verbose` parameter:

```bash
python main.py ... --verbose
```

Log files are saved in the `logs/` directory.

## Applicable Roles

- **Pharmacy Administrator**: Monthly reconciliation, check dual-channel drug inventory and billing discrepancies
- **Medical Insurance Office Staff**: Anomaly alert investigation, prepare reconciliation statements for sign-off
- **Head Nurse**: Self-inspection before飞检 (spot inspection), verify drug usage compliance
- **IT Department**: System integration, interface configuration, data quality monitoring

## Business Scenario Reference

### Scenario 1: Month-End Reconciliation (Pharmacy Administrator)

1. At end of each month, export in-stock ledger from pharmacy system
2. Export monthly billing records from HIS system
3. Export monthly upload records from medical insurance platform
4. Run this tool to generate anomaly ledger
5. Investigate anomalous drugs, fill out reconciliation statement
6. Submit for department director signature and archive

### Scenario 2: Anomaly Alert (Medical Insurance Office Staff)

1. Receive drug anomaly alert notification
2. Import three data files for relevant time period
3. View anomaly ledger, quickly locate problem drugs
4. Generate reconciliation statement for sign-off
5. Follow up on handling results

### Scenario 3:飞检 Self-Inspection (Head Nurse)

1. After receiving飞检 notice, download inspection checklist
2. Import data for self-inspection time period
3. Run reconciliation tool to generate report
4. Verify anomaly items, prepare explanatory materials
5. Print reconciliation statement for reference

## Technical Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                         CLI Entry                          │
│                        (main.py)                            │
└─────────────────────────────────────────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
┌───────────────┐   ┌─────────────────┐   ┌───────────────┐
│  Data Loader  │   │  Code Mapper    │   │ Config Manager │
│(data_loader)  │   │ (code_mapper)   │   │(config_manager)│
└───────────────┘   └─────────────────┘   └───────────────┘
        │                     │                     │
        └─────────────────────┼─────────────────────┘
                              ▼
              ┌───────────────────────────┐
              │  Three-way Comparison     │
              │  Rule DSL Engine          │
              │(reconciliation_engine)    │
              └───────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
┌───────────────┐   ┌─────────────────┐   ┌───────────────┐
│ Anomaly       │   │ In-Transit      │   │ Degraded      │
│ Classifier    │   │ Handler         │   │ Matcher       │
│(anomaly_class)│   │(in_transit_hdlr)│   │(degraded_match)│
└───────────────┘   └─────────────────┘   └───────────────┘
        │
        ▼
┌───────────────┐   ┌─────────────────┐   ┌───────────────┐
│ Confidence    │   │ Audit Logger    │   │ Data          │
│ Scorer        │   │ (audit_logger)  │   │ Validator     │
│(confid_scorer)│   │                 │   │(data_validator)│
└───────────────┘   └─────────────────┘   └───────────────┘
        │
        ▼
┌───────────────┐   ┌─────────────────┐   ┌───────────────┐
│ Report        │   │ Printable       │   │ Summary       │
│ Generator     │   │ Output          │   │ Statistics    │
│(report_gen)   │   │(printable_output)│   │(summary_stats)│
└───────────────┘   └─────────────────┘   └───────────────┘
```

## Testing

### Run Unit Tests

```bash
# Run all tests
pytest -v

# Run specific module test
pytest tests/test_data_loader.py -v

# Run with coverage
pytest --cov=src --cov-report=term-missing
```

### End-to-End Validation

```bash
# Run validation script
python scripts/validate_end_to_end.py

# Or use shortcut script (Windows)
scripts\run_demo.bat
```

## License

This project is for learning and research purposes only.

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
