"""
Error Handler Module
错误处理与边界情况管理
"""
import os
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional


class ErrorHandler:
    """统一错误处理类，提供友好的中文错误提示"""

    _instance = None
    _error_log_path = None

    def __new__(cls):
        """单例模式"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._setup_error_log()

    def _setup_error_log(self):
        """设置错误日志路径"""
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True)
        self._error_log_path = log_dir / "errors.log"

    def _write_error_log(self, error_type: str, message: str, suggestion: str = ""):
        """写入错误日志"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] [{error_type}] {message}"
        if suggestion:
            log_entry += f" | 建议: {suggestion}"
        log_entry += "\n"

        with open(self._error_log_path, "a", encoding="utf-8") as f:
            f.write(log_entry)

    def handle_file_not_found(self, filepath: str) -> Optional[str]:
        """
        处理文件不存在错误
        Returns: 友好错误提示字符串
        """
        error_type = "FILE_NOT_FOUND"
        message = f"文件不存在: {filepath}"
        suggestion = "请检查文件路径是否正确，确认文件是否存在"
        full_message = f"错误: {message}\n建议: {suggestion}"

        self._write_error_log(error_type, message, suggestion)
        return full_message

    def handle_missing_mapping(self, pharmacy_code: str) -> Optional[str]:
        """
        处理映射表缺失错误
        Returns: 友好错误提示字符串
        """
        error_type = "MISSING_MAPPING"
        message = f"药品编码缺少映射: {pharmacy_code}"
        suggestion = "请在映射表 YAML 文件中补充该药品编码的映射关系"
        full_message = f"错误: {message}\n建议: {suggestion}"

        self._write_error_log(error_type, message, suggestion)
        return full_message

    def handle_date_parse_error(self, date_string: str, record_id: str = "") -> Optional[str]:
        """
        处理日期解析错误
        Returns: 友好错误提示字符串
        """
        error_type = "DATE_PARSE_ERROR"
        record_info = f" (记录ID: {record_id})" if record_id else ""
        message = f"日期格式解析失败: '{date_string}'{record_info}"
        suggestion = "请检查日期格式，支持 YYYY-MM-DD、YYYY/MM/DD、YYYY-MM-DD HH:MM:SS 等格式"
        full_message = f"错误: {message}\n建议: {suggestion}"

        self._write_error_log(error_type, message, suggestion)
        return full_message

    def handle_field_missing(self, field_name: str, source: str = "") -> Optional[str]:
        """
        处理字段缺失错误
        Returns: 友好错误提示字符串
        """
        error_type = "FIELD_MISSING"
        source_info = f" (来源: {source})" if source else ""
        message = f"缺少必需字段: {field_name}{source_info}"
        suggestion = "请检查 CSV/Excel 文件是否包含所有必需字段，或检查字段名别名映射配置"
        full_message = f"错误: {message}\n建议: {suggestion}"

        self._write_error_log(error_type, message, suggestion)
        return full_message

    def handle_invalid_format(self, field_name: str, invalid_value: str, expected: str = "") -> Optional[str]:
        """
        处理字段格式错误
        Returns: 友好错误提示字符串
        """
        error_type = "INVALID_FORMAT"
        expected_info = f"，期望格式: {expected}" if expected else ""
        message = f"字段 {field_name} 格式错误: '{invalid_value}'{expected_info}"
        suggestion = "请检查数据格式是否符合要求"
        full_message = f"错误: {message}\n建议: {suggestion}"

        self._write_error_log(error_type, message, suggestion)
        return full_message

    def handle_encoding_error(self, filepath: str) -> Optional[str]:
        """
        处理编码错误
        Returns: 友好错误提示字符串
        """
        error_type = "ENCODING_ERROR"
        message = f"文件编码错误或不支持: {filepath}"
        suggestion = "请将文件保存为 UTF-8 编码后重试"
        full_message = f"错误: {message}\n建议: {suggestion}"

        self._write_error_log(error_type, message, suggestion)
        return full_message

    def print_error_and_exit(self, error_message: str, exit_code: int = 1):
        """
        打印错误信息并退出（非崩溃式）
        """
        print(f"\n{'=' * 60}")
        print("操作失败")
        print("=" * 60)
        print(error_message)
        print(f"\n错误详情已记录到: {self._error_log_path}")
        print("=" * 60)
        sys.exit(exit_code)

    @staticmethod
    def get_error_log_path() -> str:
        """获取错误日志路径"""
        return str(Path("logs") / "errors.log")