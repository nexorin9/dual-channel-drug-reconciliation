"""
Tests for Audit Logger Module
"""
import os
import csv
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock
import tempfile

import pytest

import sys
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from audit_logger import AuditLogger


class TestAuditLogger:
    """Test AuditLogger class."""

    @pytest.fixture
    def temp_log_dir(self, tmp_path):
        """Create a temporary log directory."""
        log_dir = tmp_path / "logs"
        log_dir.mkdir()
        return log_dir

    @pytest.fixture
    def audit_logger(self, temp_log_dir):
        """Create an AuditLogger instance."""
        return AuditLogger(log_dir=str(temp_log_dir))

    def test_init_creates_log_dir(self, tmp_path):
        """Test that initialization creates log directory."""
        log_dir = tmp_path / "audit_logs"
        logger = AuditLogger(log_dir=str(log_dir))
        assert log_dir.exists()

    def test_init_creates_log_file(self, temp_log_dir):
        """Test that initialization creates log file."""
        logger = AuditLogger(log_dir=str(temp_log_dir))
        now = datetime.now()
        expected_filename = f"audit_{now.strftime('%Y%m')}.log"
        assert (temp_log_dir / expected_filename).exists()

    def test_log_reconciliation_run(self, audit_logger, temp_log_dir):
        """Test logging a reconciliation run."""
        result_summary = {
            "matched_count": 50,
            "fuzzy_count": 20,
            "degraded_count": 10,
            "failed_count": 15,
            "anomaly_count": 25,
            "output_file": "output/report.html"
        }

        log_id = audit_logger.log_reconciliation_run(
            pharmacy_file="/data/pharmacy.csv",
            his_file="/data/his.csv",
            medical_file="/data/medical.csv",
            result_summary=result_summary,
            operator="TEST_USER"
        )

        assert log_id is not None
        assert len(log_id) > 0

        # Verify log file content
        log_files = list(temp_log_dir.glob("audit_*.log"))
        assert len(log_files) == 1

        with open(log_files[0], 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            assert len(rows) == 1
            assert rows[0]["operation_type"] == "RECONCILIATION_RUN"
            assert rows[0]["pharmacy_file"] == "pharmacy.csv"
            assert rows[0]["operator"] == "TEST_USER"
            assert int(rows[0]["anomaly_count"]) == 25

    def test_log_mapping_update(self, audit_logger, temp_log_dir):
        """Test logging a mapping update."""
        log_id = audit_logger.log_mapping_update(
            mapping_file="/config/mapping.yaml",
            version="1.0",
            operator="ADMIN"
        )

        assert log_id is not None

        # Verify log file content
        log_files = list(temp_log_dir.glob("audit_*.log"))
        with open(log_files[0], 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            assert len(rows) == 1
            assert rows[0]["operation_type"] == "MAPPING_UPDATE"
            assert rows[0]["mapping_version"] == "1.0"

    def test_query_by_date_range(self, audit_logger, temp_log_dir):
        """Test querying logs by date range."""
        # Log some entries
        audit_logger.log_reconciliation_run(
            pharmacy_file="p1.csv",
            his_file="h1.csv",
            medical_file="m1.csv",
            result_summary={"anomaly_count": 10}
        )

        now = datetime.now()
        today = now.strftime("%Y-%m-%d")
        tomorrow = (now.replace(day=now.day + 1)).strftime("%Y-%m-%d") if now.day < 28 else today

        results = audit_logger.query_by_date_range(today, today)
        assert len(results) >= 1

    def test_query_by_operator(self, audit_logger, temp_log_dir):
        """Test querying logs by operator."""
        audit_logger.log_reconciliation_run(
            pharmacy_file="p1.csv",
            his_file="h1.csv",
            medical_file="m1.csv",
            result_summary={"anomaly_count": 5},
            operator="SPECIAL_USER"
        )

        results = audit_logger.query_by_operator("SPECIAL_USER")
        assert len(results) >= 1
        assert results[0]["operator"] == "SPECIAL_USER"

    def test_get_recent_logs(self, audit_logger, temp_log_dir):
        """Test getting recent logs."""
        # Log multiple entries
        for i in range(15):
            audit_logger.log_reconciliation_run(
                pharmacy_file=f"p{i}.csv",
                his_file=f"h{i}.csv",
                medical_file=f"m{i}.csv",
                result_summary={"anomaly_count": i}
            )

        recent = audit_logger.get_recent_logs(count=10)
        assert len(recent) == 10

    def test_get_statistics(self, audit_logger, temp_log_dir):
        """Test getting statistics."""
        # Log several runs
        for i in range(3):
            audit_logger.log_reconciliation_run(
                pharmacy_file=f"p{i}.csv",
                his_file=f"h{i}.csv",
                medical_file=f"m{i}.csv",
                result_summary={"anomaly_count": 10 + i}
            )

        stats = audit_logger.get_statistics()
        assert stats["total_runs"] == 3
        assert stats["total_anomalies"] == 33  # 10 + 11 + 12
        assert "SYSTEM" in stats["operators"]
        assert "RECONCILIATION_RUN" in stats["operation_types"]

    def test_log_reconciliation_run_file_not_found(self, audit_logger, temp_log_dir):
        """Test that logging works even when file path is empty."""
        log_id = audit_logger.log_reconciliation_run(
            pharmacy_file="",
            his_file="",
            medical_file="",
            result_summary={},
            operator="TEST"
        )
        assert log_id is not None

    def test_multiple_operations(self, audit_logger, temp_log_dir):
        """Test multiple logging operations."""
        # Log reconciliation runs
        for i in range(5):
            audit_logger.log_reconciliation_run(
                pharmacy_file=f"p{i}.csv",
                his_file=f"h{i}.csv",
                medical_file=f"m{i}.csv",
                result_summary={"anomaly_count": i * 10}
            )

        # Log mapping updates
        for i in range(3):
            audit_logger.log_mapping_update(
                mapping_file=f"mapping{i}.yaml",
                version=f"1.{i}"
            )

        # Verify total entries
        log_files = list(temp_log_dir.glob("audit_*.log"))
        with open(log_files[0], 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            assert len(rows) == 8  # 5 reconciliation + 3 mapping