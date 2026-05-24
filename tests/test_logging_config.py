"""
Tests for Logging Configuration Module
"""
import sys
from pathlib import Path
import logging

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from logging_config import LoggingConfig, setup_logging, get_logger


class TestLoggingConfig:
    """Test LoggingConfig class."""

    @pytest.fixture(autouse=True)
    def reset_singleton(self):
        """Reset singleton before each test."""
        LoggingConfig.reset_instance()
        yield
        LoggingConfig.reset_instance()

    @pytest.fixture
    def temp_log_dir(self, tmp_path):
        """Create a temporary log directory."""
        log_dir = tmp_path / "logs"
        log_dir.mkdir()
        return log_dir

    def test_singleton_pattern(self, temp_log_dir):
        """Test singleton pattern."""
        config1 = LoggingConfig(log_dir=str(temp_log_dir))
        config2 = LoggingConfig(log_dir=str(temp_log_dir))

        assert config1 is config2

    def test_init_creates_log_dir(self, tmp_path):
        """Test initialization creates log directory."""
        log_dir = tmp_path / "app_logs"
        config = LoggingConfig(log_dir=str(log_dir))
        assert log_dir.exists()

    def test_get_logger(self, temp_log_dir):
        """Test getting logger instance."""
        config = LoggingConfig(log_dir=str(temp_log_dir))
        logger = config.get_logger()

        assert logger is not None
        assert isinstance(logger, logging.Logger)

    def test_debug_log(self, temp_log_dir, caplog):
        """Test debug logging."""
        config = LoggingConfig(log_dir=str(temp_log_dir), level="DEBUG")

        with caplog.at_level(logging.DEBUG):
            config.debug("Debug message")
            assert any("Debug message" in r.message for r in caplog.records)

    def test_info_log(self, temp_log_dir, caplog):
        """Test info logging."""
        config = LoggingConfig(log_dir=str(temp_log_dir), level="INFO")

        with caplog.at_level(logging.INFO):
            config.info("Info message")
            assert any("Info message" in r.message for r in caplog.records)

    def test_warning_log(self, temp_log_dir, caplog):
        """Test warning logging."""
        config = LoggingConfig(log_dir=str(temp_log_dir), level="WARNING")

        with caplog.at_level(logging.WARNING):
            config.warning("Warning message")
            assert any("Warning message" in r.message for r in caplog.records)

    def test_error_log(self, temp_log_dir, caplog):
        """Test error logging."""
        config = LoggingConfig(log_dir=str(temp_log_dir), level="ERROR")

        with caplog.at_level(logging.ERROR):
            config.error("Error message")
            assert any("Error message" in r.message for r in caplog.records)

    def test_set_level(self, temp_log_dir, caplog):
        """Test setting log level."""
        config = LoggingConfig(log_dir=str(temp_log_dir), level="INFO")

        # Try to log DEBUG (should not appear)
        config.debug("This should not appear")

        # Set level to DEBUG
        config.set_level("DEBUG")

        # Now DEBUG should appear
        with caplog.at_level(logging.DEBUG):
            config.debug("Now this should appear")
            assert any("Now this should appear" in r.message for r in caplog.records)

    def test_setup_logging_function(self, temp_log_dir):
        """Test setup_logging convenience function."""
        config = setup_logging(log_dir=str(temp_log_dir), level="INFO", colorful=True)

        assert config is not None
        assert isinstance(config, LoggingConfig)

    def test_get_logger_function(self, temp_log_dir):
        """Test get_logger convenience function."""
        setup_logging(log_dir=str(temp_log_dir))

        logger = get_logger()
        assert logger is not None

    def test_log_file_created(self, temp_log_dir):
        """Test that log file is created."""
        config = LoggingConfig(log_dir=str(temp_log_dir), level="INFO")
        config.info("Test message")

        log_files = list(temp_log_dir.glob("app_*.log"))
        assert len(log_files) >= 1

    def test_colorful_output(self, temp_log_dir):
        """Test colorful output setting."""
        config = LoggingConfig(log_dir=str(temp_log_dir), colorful=True)
        assert config.colorful is True

        config2 = LoggingConfig(log_dir=str(temp_log_dir), colorful=False)
        assert config2.colorful is False