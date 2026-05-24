"""
Tests for ErrorHandler module
"""
import pytest
import os
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from error_handler import ErrorHandler


class TestErrorHandler:
    """Test ErrorHandler class"""

    def setup_method(self):
        """Setup for each test"""
        # Reset singleton instance for clean tests
        ErrorHandler._instance = None
        # Clear log file for clean state
        log_path = Path("logs/errors.log")
        if log_path.exists():
            log_path.unlink()
        self.handler = ErrorHandler()

    def test_handle_file_not_found(self):
        """Test file not found error handling"""
        filepath = "/nonexistent/file.csv"
        result = self.handler.handle_file_not_found(filepath)

        assert result is not None
        assert "文件不存在" in result
        assert filepath in result
        assert "请检查文件路径" in result

    def test_handle_missing_mapping(self):
        """Test missing mapping error handling"""
        pharmacy_code = "ABC123"
        result = self.handler.handle_missing_mapping(pharmacy_code)

        assert result is not None
        assert "药品编码缺少映射" in result
        assert pharmacy_code in result
        assert "请在映射表" in result

    def test_handle_date_parse_error(self):
        """Test date parse error handling"""
        date_string = "2024-13-45"
        result = self.handler.handle_date_parse_error(date_string, "REC001")

        assert result is not None
        assert "日期格式解析失败" in result
        assert date_string in result
        assert "YYYY-MM-DD" in result

    def test_handle_date_parse_error_without_record_id(self):
        """Test date parse error without record ID"""
        date_string = "invalid-date"
        result = self.handler.handle_date_parse_error(date_string)

        assert result is not None
        assert "日期格式解析失败" in result

    def test_handle_field_missing(self):
        """Test field missing error handling"""
        field_name = "药品编码"
        result = self.handler.handle_field_missing(field_name)

        assert result is not None
        assert "缺少必需字段" in result
        assert field_name in result

    def test_handle_field_missing_with_source(self):
        """Test field missing error with source"""
        field_name = "批号"
        source = "pharmacy_stock"
        result = self.handler.handle_field_missing(field_name, source)

        assert result is not None
        assert "缺少必需字段" in result
        assert source in result

    def test_handle_invalid_format(self):
        """Test invalid format error handling"""
        result = self.handler.handle_invalid_format("数量", "abc", "正整数")

        assert result is not None
        assert "格式错误" in result
        assert "数量" in result
        assert "abc" in result

    def test_handle_encoding_error(self):
        """Test encoding error handling"""
        filepath = "data/test.csv"
        result = self.handler.handle_encoding_error(filepath)

        assert result is not None
        assert "编码错误" in result
        assert filepath in result

    def test_error_log_file_created(self):
        """Test that error log file is created"""
        filepath = "/test/path.csv"
        self.handler.handle_file_not_found(filepath)

        log_path = Path("logs/errors.log")
        assert log_path.exists(), "Error log file should be created"

        # Check log content
        with open(log_path, "r", encoding="utf-8") as f:
            content = f.read()
            assert "FILE_NOT_FOUND" in content
            assert filepath in content

    def test_get_error_log_path(self):
        """Test static method to get error log path"""
        log_path = ErrorHandler.get_error_log_path()
        assert log_path is not None
        assert "errors.log" in log_path

    def test_singleton_pattern(self):
        """Test that ErrorHandler uses singleton pattern"""
        handler1 = ErrorHandler()
        handler2 = ErrorHandler()
        assert handler1 is handler2, "ErrorHandler should be singleton"

    def test_multiple_errors_logged(self):
        """Test that multiple errors are logged correctly"""
        # Generate multiple errors
        self.handler.handle_file_not_found("/test1.csv")
        self.handler.handle_file_not_found("/test2.csv")
        self.handler.handle_missing_mapping("CODE001")

        log_path = Path("logs/errors.log")
        with open(log_path, "r", encoding="utf-8") as f:
            content = f.read()
            assert content.count("[FILE_NOT_FOUND]") == 2
            assert content.count("[MISSING_MAPPING]") == 1