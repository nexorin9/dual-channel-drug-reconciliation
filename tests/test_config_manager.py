"""
Tests for Config Manager Module
"""
import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from config_manager import ConfigManager


class TestConfigManager:
    """Test ConfigManager class."""

    @pytest.fixture
    def temp_config_dir(self, tmp_path):
        """Create a temporary config directory."""
        config_dir = tmp_path / "config"
        config_dir.mkdir()
        return config_dir

    @pytest.fixture
    def config_manager(self, temp_config_dir):
        """Create a ConfigManager instance."""
        return ConfigManager(config_dir=str(temp_config_dir))

    def test_init_creates_config_dir(self, tmp_path):
        """Test initialization creates config directory."""
        config_dir = tmp_path / "config"
        cm = ConfigManager(config_dir=str(config_dir))
        assert config_dir.exists()

    def test_init_creates_versions_dir(self, temp_config_dir):
        """Test initialization creates versions directory."""
        cm = ConfigManager(config_dir=str(temp_config_dir))
        versions_dir = temp_config_dir / "versions"
        assert versions_dir.exists()

    def test_load_config_default(self, config_manager):
        """Test loading default config."""
        config = config_manager.load_config()
        assert config is not None
        assert "time_window_hours" in config

    def test_load_config_nonexistent_file(self, config_manager):
        """Test loading nonexistent config file."""
        config = config_manager.load_config("/nonexistent/config.yaml")
        assert config is not None
        assert config["time_window_hours"] == 24

    def test_save_and_load_config(self, config_manager, temp_config_dir):
        """Test saving and loading config."""
        config = {
            "mapping_table_path": "test.yaml",
            "time_window_hours": 48,
            "scoring_weights": {"exact_match": 1.0}
        }

        config_path = temp_config_dir / "test_config.yaml"
        config_manager.save_config(config, str(config_path))

        loaded = config_manager.load_config(str(config_path))
        assert loaded["time_window_hours"] == 48

    def test_validate_config_valid(self, config_manager):
        """Test validating valid config."""
        config = {
            "mapping_table_path": "test.yaml",
            "time_window_hours": 24,
            "scoring_weights": {},
            "anomaly_thresholds": {}
        }

        is_valid, error = config_manager.validate_config(config)
        assert is_valid is True
        assert error is None

    def test_validate_config_missing_required(self, config_manager):
        """Test validating config with missing required field."""
        config = {
            "time_window_hours": 24
        }

        is_valid, error = config_manager.validate_config(config)
        assert is_valid is False
        assert "mapping_table_path" in error

    def test_validate_config_invalid_type(self, config_manager):
        """Test validating config with invalid type."""
        config = {
            "mapping_table_path": "test.yaml",
            "time_window_hours": "invalid"
        }

        is_valid, error = config_manager.validate_config(config)
        assert is_valid is False

    def test_validate_config_negative_value(self, config_manager):
        """Test validating config with negative value."""
        config = {
            "mapping_table_path": "test.yaml",
            "time_window_hours": -10
        }

        is_valid, error = config_manager.validate_config(config)
        assert is_valid is False

    def test_save_version(self, config_manager, temp_config_dir):
        """Test saving config version."""
        config = {
            "mapping_table_path": "test.yaml",
            "time_window_hours": 36
        }

        version_path = config_manager.save_version(config, "v1.0")
        assert Path(version_path).exists()

    def test_list_versions(self, config_manager, temp_config_dir):
        """Test listing config versions."""
        config = {"time_window_hours": 24}

        # Save a version
        config_manager.save_version(config, "v1.0")

        versions = config_manager.list_versions()
        assert len(versions) >= 1
        assert versions[0]["label"] == "v1.0"

    def test_rollback_to(self, config_manager, temp_config_dir):
        """Test rolling back to a version."""
        config = {
            "mapping_table_path": "test.yaml",
            "time_window_hours": 48
        }

        # Save a version
        config_manager.save_version(config, "v1.0")

        # Rollback
        rolled_back = config_manager.rollback_to("v1.0")
        assert rolled_back is not None
        assert rolled_back["time_window_hours"] == 48

    def test_rollback_to_nonexistent(self, config_manager):
        """Test rolling back to nonexistent version."""
        result = config_manager.rollback_to("v99.99")
        assert result is None

    def test_get_current_config(self, config_manager):
        """Test getting current config."""
        config_manager.load_config()
        current = config_manager.get_current_config()
        assert current is not None

    def test_update_config(self, config_manager):
        """Test updating config."""
        config_manager.load_config()

        updates = {"time_window_hours": 72}
        updated = config_manager.update_config(updates)

        assert updated["time_window_hours"] == 72

    def test_create_default_config_file(self, temp_config_dir):
        """Test creating default config file."""
        config_path = temp_config_dir / "default_config.yaml"

        ConfigManager.create_default_config_file(str(config_path))

        assert config_path.exists()

        # Verify content
        import yaml
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
            assert config["time_window_hours"] == 24