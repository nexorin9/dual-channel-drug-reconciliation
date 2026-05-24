"""
Tests for Summary Statistics Module
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from summary_stats import SummaryStats, AnomalyGroup


class TestSummaryStats:
    """Test SummaryStats class."""

    @pytest.fixture
    def stats(self):
        """Create a SummaryStats instance."""
        return SummaryStats()

    @pytest.fixture
    def sample_anomaly_list(self):
        """Sample anomaly list."""
        return [
            {"药品编码": "P001", "规格": "10mg", "anomaly_type": "MISSING_BILLING", "confidence_score": 0.9, "计费时间": "2024-01-15 10:00"},
            {"药品编码": "P002", "规格": "20mg", "anomaly_type": "STOCK_MISMATCH", "confidence_score": 0.7, "计费时间": "2024-01-15 11:00"},
            {"药品编码": "P003", "规格": "5mg", "anomaly_type": "IN_TRANSIT", "confidence_score": 0.5, "计费时间": "2024-01-16 10:00"},
            {"药品编码": "P004", "规格": "15mg", "anomaly_type": "MISSING_BILLING", "confidence_score": 0.8, "计费时间": "2024-01-16 11:00"},
            {"药品编码": "P005", "规格": "25mg", "anomaly_type": "STOCK_MISMATCH", "confidence_score": 0.6, "计费时间": "2024-01-17 10:00"},
        ]

    def test_generate_summary_by_anomaly_type(self, stats, sample_anomaly_list):
        """Test generating summary by anomaly type."""
        groups = stats.generate_summary(sample_anomaly_list, group_by="anomaly_type")

        assert len(groups) >= 2
        # Find MISSING_BILLING group
        missing_group = next((g for g in groups if g.group_key == "MISSING_BILLING"), None)
        assert missing_group is not None
        assert missing_group.count == 2

    def test_generate_summary_by_drug_type(self, stats, sample_anomaly_list):
        """Test generating summary by drug type."""
        groups = stats.generate_summary(sample_anomaly_list, group_by="drug_type")

        assert len(groups) >= 1

    def test_generate_summary_by_time_period(self, stats, sample_anomaly_list):
        """Test generating summary by time period."""
        groups = stats.generate_summary(sample_anomaly_list, group_by="time_period")

        assert len(groups) >= 2

    def test_generate_summary_empty_list(self, stats):
        """Test generating summary with empty list."""
        groups = stats.generate_summary([], group_by="anomaly_type")
        assert len(groups) == 0

    def test_export_to_csv(self, stats, sample_anomaly_list, tmp_path):
        """Test exporting to CSV."""
        output_path = tmp_path / "summary.csv"
        stats.export_to_csv(sample_anomaly_list, "anomaly_type", str(output_path))

        assert output_path.exists()

        # Read and verify content
        content = output_path.read_text(encoding='utf-8')
        assert "MISSING_BILLING" in content

    def test_generate_department_view(self, stats, sample_anomaly_list):
        """Test generating department view."""
        view = stats.generate_department_view(sample_anomaly_list)

        assert "departments" in view
        assert "total_anomalies" in view
        assert view["total_anomalies"] == 5

    def test_generate_html_report(self, stats, sample_anomaly_list, tmp_path):
        """Test generating HTML report."""
        output_path = tmp_path / "report.html"
        stats.generate_html_report(sample_anomaly_list, str(output_path), "anomaly_type")

        assert output_path.exists()

        content = output_path.read_text(encoding='utf-8')
        assert "异常汇总统计报告" in content

    def test_get_top_anomalies_by_confidence(self, stats, sample_anomaly_list):
        """Test getting top anomalies by confidence."""
        top = stats.get_top_anomalies(sample_anomaly_list, by_confidence=True, limit=3)

        assert len(top) == 3
        # First one should have highest confidence
        assert top[0]["confidence_score"] >= top[1]["confidence_score"]

    def test_get_top_anomalies_by_count(self, stats, sample_anomaly_list):
        """Test getting top anomalies by count."""
        top = stats.get_top_anomalies(sample_anomaly_list, by_confidence=False, limit=3)
        assert len(top) <= 3

    def test_anomaly_group_dataclass(self):
        """Test AnomalyGroup dataclass."""
        group = AnomalyGroup(
            group_key="TEST",
            group_label="Test Group",
            count=10,
            percentage=50.0,
            avg_confidence=0.8,
            items=[]
        )

        assert group.group_key == "TEST"
        assert group.count == 10
        assert group.percentage == 50.0