"""
Tests for CLI entry point.
"""
import os
import sys
import argparse
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

# Import CLI module
import main as cli_module


class TestParseArgs:
    """Test argument parsing."""

    def test_required_arguments(self, monkeypatch):
        """Test that required arguments are parsed correctly."""
        test_args = [
            "--pharmacy", "pharmacy.csv",
            "--his", "his.csv",
            "--medical", "medical.csv"
        ]
        monkeypatch.setattr(sys, "argv", ["main.py"] + test_args)
        args = cli_module.parse_args()
        assert args.pharmacy == "pharmacy.csv"
        assert args.his == "his.csv"
        assert args.medical == "medical.csv"
        assert args.output == "output"
        assert args.format == "html"

    def test_optional_arguments(self, monkeypatch):
        """Test optional arguments."""
        test_args = [
            "--pharmacy", "pharmacy.csv",
            "--his", "his.csv",
            "--medical", "medical.csv",
            "--mapping", "custom_mapping.yaml",
            "--output", "./custom_output",
            "--format", "pdf",
            "--config", "custom_config.yaml",
            "--interactive",
            "--verbose"
        ]
        monkeypatch.setattr(sys, "argv", ["main.py"] + test_args)
        args = cli_module.parse_args()
        assert args.mapping == "custom_mapping.yaml"
        assert args.output == "./custom_output"
        assert args.format == "pdf"
        assert args.config == "custom_config.yaml"
        assert args.interactive is True
        assert args.verbose is True

    def test_default_values(self, monkeypatch):
        """Test default values."""
        test_args = [
            "--pharmacy", "pharmacy.csv",
            "--his", "his.csv",
            "--medical", "medical.csv"
        ]
        monkeypatch.setattr(sys, "argv", ["main.py"] + test_args)
        args = cli_module.parse_args()
        assert args.mapping == "config/mapping_template.yaml"
        assert args.config == "config/default_config.yaml"
        assert args.interactive is False
        assert args.verbose is False


class TestValidateArgs:
    """Test argument validation."""

    def test_missing_pharmacy_file(self, tmp_path):
        """Test validation fails when pharmacy file is missing."""
        his_file = tmp_path / "his.csv"
        medical_file = tmp_path / "medical.csv"
        his_file.write_text("dummy")
        medical_file.write_text("dummy")

        args = MagicMock()
        args.pharmacy = "nonexistent.csv"
        args.his = str(his_file)
        args.medical = str(medical_file)
        args.mapping = str(tmp_path / "mapping.yaml")
        args.config = None

        errors = cli_module.validate_args(args)
        assert any("药房在库台账文件不存在" in e for e in errors)

    def test_missing_his_file(self, tmp_path):
        """Test validation fails when HIS file is missing."""
        pharmacy_file = tmp_path / "pharmacy.csv"
        medical_file = tmp_path / "medical.csv"
        pharmacy_file.write_text("dummy")
        medical_file.write_text("dummy")

        args = MagicMock()
        args.pharmacy = str(pharmacy_file)
        args.his = "nonexistent.csv"
        args.medical = str(medical_file)
        args.mapping = str(tmp_path / "mapping.yaml")
        args.config = None

        errors = cli_module.validate_args(args)
        assert any("HIS 计费记录文件不存在" in e for e in errors)

    def test_missing_medical_file(self, tmp_path):
        """Test validation fails when medical file is missing."""
        pharmacy_file = tmp_path / "pharmacy.csv"
        his_file = tmp_path / "his.csv"
        pharmacy_file.write_text("dummy")
        his_file.write_text("dummy")

        args = MagicMock()
        args.pharmacy = str(pharmacy_file)
        args.his = str(his_file)
        args.medical = "nonexistent.csv"
        args.mapping = str(tmp_path / "mapping.yaml")
        args.config = None

        errors = cli_module.validate_args(args)
        assert any("医保上传记录文件不存在" in e for e in errors)

    def test_missing_mapping_file_warning(self, tmp_path):
        """Test validation warns about missing mapping file."""
        pharmacy_file = tmp_path / "pharmacy.csv"
        his_file = tmp_path / "his.csv"
        medical_file = tmp_path / "medical.csv"
        pharmacy_file.write_text("dummy")
        his_file.write_text("dummy")
        medical_file.write_text("dummy")

        args = MagicMock()
        args.pharmacy = str(pharmacy_file)
        args.his = str(his_file)
        args.medical = str(medical_file)
        args.mapping = str(tmp_path / "nonexistent_mapping.yaml")
        args.config = None

        errors = cli_module.validate_args(args)
        assert any("药品编码映射表文件不存在" in e for e in errors)


class TestRunReconciliation:
    """Test reconciliation process."""

    def test_reconciliation_with_mock_data(self, tmp_path, monkeypatch):
        """Test reconciliation with mocked data loader."""
        # Create mock CSV files
        pharmacy_csv = tmp_path / "pharmacy.csv"
        his_csv = tmp_path / "his.csv"
        medical_csv = tmp_path / "medical.csv"

        pharmacy_csv.write_text("""药品编码,规格,批号,在库数量,有效期内
P001,10mg,B20240115,100,2025-12-31
P002,20mg,B20240116,50,2025-12-31""")

        his_csv.write_text("""药品编码,规格,计费时间,计费数量,患者ID脱敏
P001,10mg,2024-01-15 10:00,50,PT001
P002,20mg,2024-01-15 11:00,30,PT002""")

        medical_csv.write_text("""药品编码,规格,上传时间,上传数量,医保支付金额
P001,10mg,2024-01-15 10:30,50,1500.00
P002,20mg,2024-01-15 11:30,30,1200.00""")

        mapping_yaml = tmp_path / "mapping.yaml"
        mapping_yaml.write_text("""version: "1.0"
mappings:
  - pharmacy_code: P001
    his_code: H001
    medical_code: M001
  - pharmacy_code: P002
    his_code: H002
    medical_code: M002""")

        # Create mock classes
        mock_data_loader = MagicMock()
        mock_code_mapper = MagicMock()
        mock_engine = MagicMock()
        mock_classifier = MagicMock()
        mock_scorer = MagicMock()
        mock_report_gen = MagicMock()

        # Set up mock returns
        mock_data_loader.load_pharmacy_stock.return_value = MagicMock()
        mock_data_loader.load_his_billing.return_value = MagicMock()
        mock_data_loader.load_medical_upload.return_value = MagicMock()

        mock_engine.reconcile.return_value = MagicMock(
            matched=[],
            fuzzy=[],
            degraded=[],
            failed=[]
        )

        mock_classifier.classify_anomaly.return_value = MagicMock(anomaly_type='NORMAL')

        mock_scorer.score_batch.return_value = []
        mock_scorer.sort_by_confidence.return_value = []
        mock_scorer.export_to_csv_format.return_value = None

        mock_report_gen.generate_reconciliation_report.return_value = str(tmp_path / "report.html")

        # Apply mocks via patch
        import src.data_loader as dl
        import src.code_mapper as cm
        import src.reconciliation_engine as re
        import src.anomaly_classifier as ac
        import src.confidence_scorer as cs
        import src.report_generator as rg

        monkeypatch.setattr(dl, 'DataLoader', lambda: mock_data_loader)
        monkeypatch.setattr(cm, 'CodeMapper', lambda: mock_code_mapper)
        monkeypatch.setattr(re, 'ReconciliationEngine', lambda code_mapper=None: mock_engine)
        monkeypatch.setattr(ac, 'AnomalyClassifier', lambda: mock_classifier)
        monkeypatch.setattr(cs, 'ConfidenceScorer', lambda: mock_scorer)
        monkeypatch.setattr(rg, 'ReportGenerator', lambda: mock_report_gen)

        args = MagicMock()
        args.pharmacy = str(pharmacy_csv)
        args.his = str(his_csv)
        args.medical = str(medical_csv)
        args.mapping = str(mapping_yaml)
        args.output = str(tmp_path / "output")
        args.format = "html"
        args.verbose = False

        success, anomalies, report_path = cli_module.run_reconciliation(args)
        assert success is True
        assert report_path is not None


class TestPrintProgressBar:
    """Test progress bar printing."""

    def test_progress_bar_output(self, capsys):
        """Test that progress bar is printed correctly."""
        cli_module.print_progress_bar(50, 100, prefix='Test', length=30)
        captured = capsys.readouterr()
        assert 'Test' in captured.out
        assert '50/100' in captured.out

    def test_progress_bar_complete(self, capsys):
        """Test progress bar at 100%."""
        cli_module.print_progress_bar(100, 100, prefix='Complete', length=30)
        captured = capsys.readouterr()
        assert 'Complete' in captured.out
        assert '100.0%' in captured.out