"""
Tests for Degraded Matcher Module
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from degraded_matcher import DegradedMatcher, DegradedReason, DegradedMatchResult


class TestDegradedMatcher:
    """Test DegradedMatcher class."""

    @pytest.fixture
    def matcher(self):
        """Create a DegradedMatcher instance."""
        return DegradedMatcher()

    @pytest.fixture
    def sample_pharmacy_record(self):
        """Sample pharmacy record."""
        return {
            "药品编码": "P001",
            "规格": "10mg",
            "批号": "B20240115",
            "在库数量": 100
        }

    @pytest.fixture
    def sample_his_record(self):
        """Sample HIS record."""
        return {
            "药品编码": "P001",
            "规格": "10mg",
            "批号": None,  # Missing lot number
            "计费数量": 50
        }

    def test_init(self, matcher):
        """Test initialization."""
        assert matcher is not None

    def test_match_degraded_missing_lot(self, matcher, sample_pharmacy_record, sample_his_record):
        """Test degraded match with missing lot number."""
        result = matcher.match_degraded(
            sample_pharmacy_record,
            sample_his_record,
            "MISSING_LOT"
        )

        assert result.is_degraded is True
        assert result.confidence_score == 0.7
        assert result.reason == "MISSING_LOT"
        assert "药品编码" in result.matched_fields
        assert "规格" in result.matched_fields
        assert "批号" in result.unmatched_fields

    def test_match_degraded_missing_mapping(self, matcher, sample_pharmacy_record, sample_his_record):
        """Test degraded match with missing mapping."""
        result = matcher.match_degraded(
            sample_pharmacy_record,
            sample_his_record,
            "MISSING_MAPPING"
        )

        assert result.is_degraded is True
        assert result.confidence_score == 0.5

    def test_match_degraded_time_window_exceeded(self, matcher, sample_pharmacy_record, sample_his_record):
        """Test degraded match with time window exceeded."""
        result = matcher.match_degraded(
            sample_pharmacy_record,
            sample_his_record,
            "TIME_WINDOW_EXCEEDED"
        )

        assert result.is_degraded is True
        assert result.confidence_score == 0.4

    def test_parse_reason_missing_lot(self, matcher):
        """Test parsing MISSING_LOT reason."""
        reason = matcher._parse_reason("MISSING_LOT")
        assert reason == DegradedReason.MISSING_LOT

        reason = matcher._parse_reason("批号缺失")
        assert reason == DegradedReason.MISSING_LOT

    def test_parse_reason_missing_mapping(self, matcher):
        """Test parsing MISSING_MAPPING reason."""
        reason = matcher._parse_reason("MISSING_MAPPING")
        assert reason == DegradedReason.MISSING_MAPPING

        reason = matcher._parse_reason("映射缺失")
        assert reason == DegradedReason.MISSING_MAPPING

    def test_parse_reason_time_window_exceeded(self, matcher):
        """Test parsing TIME_WINDOW_EXCEEDED reason."""
        reason = matcher._parse_reason("TIME_WINDOW_EXCEEDED")
        assert reason == DegradedReason.TIME_WINDOW_EXCEEDED

        reason = matcher._parse_reason("时间窗口超期")
        assert reason == DegradedReason.TIME_WINDOW_EXCEEDED

    def test_is_degraded_match(self, matcher):
        """Test checking if match status is degraded."""
        assert matcher.is_degraded_match("DEGRADED") is True
        assert matcher.is_degraded_match("degraded") is True
        assert matcher.is_degraded_match("EXACT") is False
        assert matcher.is_degraded_match("FUZZY") is False

    def test_get_degraded_records(self, matcher):
        """Test filtering degraded records from list."""
        records = [
            {"id": 1, "match_status": "EXACT"},
            {"id": 2, "match_status": "DEGRADED"},
            {"id": 3, "match_status": "FUZZY"},
            {"id": 4, "match_status": "DEGRADED"},
            {"id": 5, "match_status": "EXACT"},
        ]

        degraded = matcher.get_degraded_records(records)
        assert len(degraded) == 2
        assert degraded[0]["id"] == 2
        assert degraded[1]["id"] == 4

    def test_annotate_degraded(self, matcher):
        """Test annotating a record with degraded info."""
        record = {"id": 1, "药品编码": "P001"}

        annotated = matcher.annotate_degraded(record, "MISSING_LOT")

        assert annotated["DEGRADED"] is True
        assert annotated["degraded_reason"] == "MISSING_LOT"
        assert annotated["confidence_score"] == 0.7

    def test_annotate_degraded_custom_score(self, matcher):
        """Test annotating with custom confidence score."""
        record = {"id": 1, "药品编码": "P001"}

        annotated = matcher.annotate_degraded(record, "MISSING_LOT", confidence_score=0.6)

        assert annotated["confidence_score"] == 0.6

    def test_confidence_scores(self, matcher):
        """Test confidence score assignments."""
        assert matcher._get_confidence_score(DegradedReason.MISSING_LOT) == 0.7
        assert matcher._get_confidence_score(DegradedReason.MISSING_MAPPING) == 0.5
        assert matcher._get_confidence_score(DegradedReason.TIME_WINDOW_EXCEEDED) == 0.4