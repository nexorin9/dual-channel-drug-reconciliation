"""
Logging Configuration Module
日志输出模块 - 统一管理项目日志输出
"""
import os
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional


class LoggingConfig:
    """
    日志配置管理器（单例模式）
    统一管理项目日志输出（INFO/DEBUG/WARNING/ERROR）
    日志文件存放在 logs/ 目录
    控制台彩色输出（可选）
    """

    _instance = None

    def __new__(cls, *args, **kwargs):
        """单例模式"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self, log_dir: str = "logs", level: str = "INFO", colorful: bool = True):
        """
        初始化日志配置

        Args:
            log_dir: 日志文件存放目录
            level: 日志级别（DEBUG/INFO/WARNING/ERROR）
            colorful: 是否启用彩色输出
        """
        if self._initialized:
            return

        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.level = getattr(logging, level.upper(), logging.INFO)
        self.colorful = colorful
        self._logger = None
        self._setup_logging()
        self._initialized = True

    def _setup_logging(self):
        """设置日志"""
        # 创建 logger
        self._logger = logging.getLogger("dual_channel_drug_reconciliation")
        self._logger.setLevel(self.level)

        # 清除现有 handlers
        self._logger.handlers.clear()

        # 日志文件路径
        log_filename = f"app_{datetime.now().strftime('%Y%m%d')}.log"
        log_filepath = self.log_dir / log_filename

        # 文件 handler（带日志轮转）
        file_handler = logging.handlers.RotatingFileHandler(
            log_filepath,
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=5,
            encoding='utf-8'
        )
        file_handler.setLevel(self.level)

        # 设置文件 formatter
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_formatter)

        self._logger.addHandler(file_handler)

        # 控制台 handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(self.level)

        if self.colorful:
            # 彩色 formatter
            console_formatter = ColoredFormatter(
                '%(asctime)s - %(levelname)s - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
        else:
            console_formatter = logging.Formatter(
                '%(asctime)s - %(levelname)s - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )

        console_handler.setFormatter(console_formatter)
        self._logger.addHandler(console_handler)

    def get_logger(self) -> logging.Logger:
        """获取 logger 实例"""
        return self._logger

    def debug(self, message: str):
        """记录 DEBUG 级别日志"""
        self._logger.debug(message)

    def info(self, message: str):
        """记录 INFO 级别日志"""
        self._logger.info(message)

    def warning(self, message: str):
        """记录 WARNING 级别日志"""
        self._logger.warning(message)

    def error(self, message: str):
        """记录 ERROR 级别日志"""
        self._logger.error(message)

    def set_level(self, level: str):
        """设置日志级别"""
        self.level = getattr(logging, level.upper(), logging.INFO)
        self._logger.setLevel(self.level)
        for handler in self._logger.handlers:
            handler.setLevel(self.level)

    @classmethod
    def reset_instance(cls):
        """重置单例实例（用于测试）"""
        cls._instance = None


class ColoredFormatter(logging.Formatter):
    """彩色日志 formatter"""

    # ANSI 颜色代码
    COLORS = {
        'DEBUG': '\033[36m',    # 青色
        'INFO': '\033[32m',     # 绿色
        'WARNING': '\033[33m',  # 黄色
        'ERROR': '\033[31m',   # 红色
        'CRITICAL': '\033[35m', # 紫色
    }
    RESET = '\033[0m'

    def format(self, record):
        """格式化日志"""
        if record.levelname in self.COLORS:
            record.levelname = (
                f"{self.COLORS[record.levelname]}"
                f"{record.levelname}"
                f"{self.RESET}"
            )
        return super().format(record)


# 导入 RotatingFileHandler
import logging.handlers


def setup_logging(log_dir: str = "logs", level: str = "INFO", colorful: bool = True) -> LoggingConfig:
    """
    设置日志的便捷函数

    Args:
        log_dir: 日志目录
        level: 日志级别
        colorful: 是否彩色

    Returns:
        LoggingConfig: 日志配置实例
    """
    return LoggingConfig(log_dir=log_dir, level=level, colorful=colorful)


def get_logger() -> logging.Logger:
    """
    获取 logger 的便捷函数

    Returns:
        logging.Logger: logger 实例
    """
    config = LoggingConfig()
    return config.get_logger()