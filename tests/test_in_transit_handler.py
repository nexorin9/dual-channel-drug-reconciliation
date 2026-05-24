"""
Tests for In-Transit Handler Module
"""
import sys
from pathlib import Path
from datetime import datetime, timedelta
from unittest.mock import MagicMock

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from in_transit_handler import InTransitHandler, InTransitResult


class TestInTransitHandler:
    """Test InTransitHandler class."""

    @pytest.fixture
    def handler(self):
        """Create an InTransitHandler instance."""
        return InTransitHandler(default_time_window_hours=24)

    def test_init_default_time_window(self):
        """Test initialization with default time window."""
        handler = InTransitHandler()
        assert handler.default_time_window_hours == 24

    def test_init_custom_time_window(self):
        """Test initialization with custom time window."""
        handler = InTransitHandler(default_time_window_hours=48)
        assert handler.default_time_window_hours == 48

    def test_is_in_transit_within_window(self, handler):
        """Test in-transit判定 within time window."""
        # Recent billing (within 24 hours)
        recent_time = (datetime.now() - timedelta(hours=12)).strftime("%Y-%m-%d %H:%M:%S")
        his_record = {
            "计费时间": recent_time,
            "计费数量": 100
        }
        pharmacy_record = {
            "在库数量": 50  # Insufficient stock
        }

        result = handler.is_in_transit(his_record, pharmacy_record)

        assert result.is_in_transit is True
        assert "在时间窗口内" in result.reason
        assert result.hours_elapsed is not None
        assert result.hours_elapsed <= 24

    def test_is_in_transit_exceeds_window(self, handler):
        """Test in-transit判定 exceeds time window."""
        # Old billing (more than 24 hours ago)
        old_time = (datetime.now() - timedelta(hours=48)).strftime("%Y-%m-%d %H:%M:%S")
        his_record = {
            "计费时间": old_time,
            "计费数量": 100
        }
        pharmacy_record = {
            "在库数量": 50
        }

        result = handler.is_in_transit(his_record, pharmacy_record)

        assert result.is_in_transit is False
        assert "超出时间窗口" in result.reason

    def test_not_in_transit_sufficient_stock(self, handler):
        """Test when stock is sufficient."""
        recent_time = (datetime.now() - timedelta(hours=12)).strftime("%Y-%m-%d %H:%M:%S")
        his_record = {
            "计费时间": recent_time,
            "计费数量": 50
        }
        pharmacy_record = {
            "在库数量": 100  # Sufficient stock
        }

        result = handler.is_in_transit(his_record, pharmacy_record)

        assert result.is_in_transit is False
        assert "库存充足" in result.reason

    def test_is_in_transit_no_pharmacy_record(self, handler):
        """Test when pharmacy record is None."""
        recent_time = (datetime.now() - timedelta(hours=12)).strftime("%Y-%m-%d %H:%M:%S")
        his_record = {
            "计费时间": recent_time,
            "计费数量": 100
        }

        result = handler.is_in_transit(his_record, None)

        assert result.is_in_transit is False
        assert "库存不足" in result.reason or "在时间窗口内" in result.reason

    def test_missing_billing_time(self, handler):
        """Test handling missing billing time."""
        his_record = {
            "计费数量": 100
        }

        result = handler.is_in_transit(his_record, {"在库数量": 50})

        assert result.is_in_transit is False
        assert "缺少计费时间" in result.reason

    def test_custom_time_window(self, handler):
        """Test custom time window override."""
        # 12 hours ago (within 48h window but beyond 24h default)
        recent_time = (datetime.now() - timedelta(hours=30)).strftime("%Y-%m-%d %H:%M:%S")
        his_record = {
            "计费时间": recent_time,
            "计费数量": 100
        }
        pharmacy_record = {
            "在库数量": 50
        }

        # With 48h window, should be in-transit
        result = handler.is_in_transit(his_record, pharmacy_record, time_window_hours=48)

        assert result.is_in_transit is True

        # With 24h window, should not be in-transit
        result = handler.is_in_transit(his_record, pharmacy_record, time_window_hours=24)

        assert result.is_in_transit is False

    def test_classify_as_anomaly_in_transit(self, handler):
        """Test classification when in-transit."""
        recent_time = (datetime.now() - timedelta(hours=12)).strftime("%Y-%m-%d %H:%M:%S")
        his_record = {
            "计费时间": recent_time,
            "计费数量": 100
        }
        pharmacy_record = {
            "在库数量": 50
        }

        classification = handler.classify_as_anomaly(his_record, pharmacy_record)

        assert classification == 'IN_TRANSIT'

    def test_classify_as_anomaly_timeout(self, handler):
        """Test classification when timeout."""
        old_time = (datetime.now() - timedelta(hours=48)).strftime("%Y-%m-%d %H:%M:%S")
        his_record = {
            "计费时间": old_time,
            "计费数量": 100
        }
        pharmacy_record = {
            "在库数量": 50
        }

        classification = handler.classify_as_anomaly(his_record, pharmacy_record)

        assert classification == 'TIMEOUT_ANOMALY'

    def test_get_time_window_default(self, handler):
        """Test getting time window with default."""
        window = handler.get_time_window()
        assert window == 24

    def test_get_time_window_custom(self, handler):
        """Test getting time window with config."""
        # Should return default when config file doesn't exist
        window = handler.get_time_window("/nonexistent/path.yaml")
        assert window == 24

    def test_datetime_object_billing_time(self, handler):
        """Test handling datetime object for billing time."""
        billing_time = datetime.now() - timedelta(hours=12)
        his_record = {
            "计费时间": billing_time,
            "计费数量": 100
        }
        pharmacy_record = {
            "在库数量": 50
        }

        result = handler.is_in_transit(his_record, pharmacy_record)

        assert result.is_in_transit is True