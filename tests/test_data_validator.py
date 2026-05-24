"""
Tests for Data Validator Module
"""
import sys
from pathlib import Path
from datetime import datetime, timedelta

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from data_validator import DataValidator, ValidationIssue, ValidationReport


class TestDataValidator:
    """Test DataValidator class."""

    @pytest.fixture
    def validator(self):
        """Create a DataValidator instance."""
        return DataValidator()

    @pytest.fixture
    def sample_pharmacy_df(self):
        """Sample pharmacy DataFrame."""
        import pandas as pd
        return pd.DataFrame([
            {"药品编码": "P001", "规格": "10mg", "批号": "B20240115", "在库数量": 100, "有效期内": "2025-12-31"},
            {"药品编码": "P002", "规格": "20mg", "批号": "B20240116", "在库数量": 50, "有效期内": "2025-12-31"},
            {"药品编码": "P003", "规格": "5mg", "批号": "B20240117", "在库数量": 200, "有效期内": "2025-11-30"},
        ])

    @pytest.fixture
    def sample_his_df(self):
        """Sample HIS DataFrame."""
        import pandas as pd
        return pd.DataFrame([
            {"药品编码": "P001", "规格": "10mg", "计费时间": "2024-01-15 10:00", "计费数量": 50, "患者ID脱敏": "PT001"},
            {"药品编码": "P002", "规格": "20mg", "计费时间": "2024-01-15 11:00", "计费数量": 30, "患者ID脱敏": "PT002"},
        ])

    @pytest.fixture
    def sample_medical_df(self):
        """Sample medical DataFrame."""
        import pandas as pd
        return pd.DataFrame([
            {"药品编码": "P001", "规格": "10mg", "上传时间": "2024-01-15 10:30", "上传数量": 50, "医保支付金额": 1500.00},
            {"药品编码": "P002", "规格": "20mg", "上传时间": "2024-01-15 11:30", "上传数量": 30, "医保支付金额": 1200.00},
        ])

    def test_validate_pharmacy_stock(self, validator, sample_pharmacy_df):
        """Test pharmacy stock validation."""
        report = validator.validate_pharmacy_stock(sample_pharmacy_df)

        assert report.total_records == 3
        assert report.valid_records == 3
        assert report.invalid_records == 0

    def test_validate_his_billing(self, validator, sample_his_df):
        """Test HIS billing validation."""
        report = validator.validate_his_billing(sample_his_df)

        assert report.total_records == 2
        assert report.valid_records == 2

    def test_validate_medical_upload(self, validator, sample_medical_df):
        """Test medical upload validation."""
        report = validator.validate_medical_upload(sample_medical_df)

        assert report.total_records == 2
        assert report.valid_records == 2

    def test_validate_missing_required_field(self, validator):
        """Test validation with missing required field."""
        import pandas as pd
        df = pd.DataFrame([
            {"药品编码": "P001", "规格": "10mg"},  # Missing 批号, 在库数量, 有效期内
        ])

        report = validator.validate_pharmacy_stock(df)

        assert report.total_records == 1
        assert report.invalid_records == 1
        assert len(report.issues) > 0
        assert any("MISSING_REQUIRED" in str(issue) for issue in report.issues)

    def test_validate_invalid_lot_format(self, validator):
        """Test validation with invalid lot format."""
        import pandas as pd
        df = pd.DataFrame([
            {"药品编码": "P001", "规格": "10mg", "批号": "invalid!", "在库数量": 100, "有效期内": "2025-12-31"},
        ])

        report = validator.validate_pharmacy_stock(df)

        assert report.invalid_records == 1

    def test_validate_expired_date(self, validator):
        """Test validation with expired date."""
        import pandas as pd
        df = pd.DataFrame([
            {"药品编码": "P001", "规格": "10mg", "批号": "B20240115", "在库数量": 100, "有效期内": "2020-01-01"},
        ])

        report = validator.validate_pharmacy_stock(df)

        assert report.invalid_records == 1

    def test_validate_negative_quantity(self, validator):
        """Test validation with negative quantity."""
        import pandas as pd
        df = pd.DataFrame([
            {"药品编码": "P001", "规格": "10mg", "计费时间": "2024-01-15 10:00", "计费数量": -10, "患者ID脱敏": "PT001"},
        ])

        report = validator.validate_his_billing(df)

        assert report.invalid_records == 1

    def test_validation_report_summary(self, validator):
        """Test validation report summary."""
        import pandas as pd
        df = pd.DataFrame([
            {"药品编码": "P001", "规格": "10mg"},  # Missing required
        ])

        report = validator.validate_pharmacy_stock(df)

        summary = report.get_issue_summary()
        assert isinstance(summary, dict)

    def test_validation_report_has_issues(self, validator):
        """Test has_issues method."""
        import pandas as pd
        df_valid = pd.DataFrame([
            {"药品编码": "P001", "规格": "10mg", "批号": "B20240115", "在库数量": 100, "有效期内": "2025-12-31"},
        ])

        df_invalid = pd.DataFrame([
            {"药品编码": "P001", "规格": "10mg"},  # Missing required
        ])

        report_valid = validator.validate_pharmacy_stock(df_valid)
        report_invalid = validator.validate_pharmacy_stock(df_invalid)

        assert report_valid.has_issues() is False
        assert report_invalid.has_issues() is True