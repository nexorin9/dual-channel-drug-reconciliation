"""
Config Manager Module
配置文件管理模块 - 管理所有配置文件
"""
import os
import yaml
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional


class ConfigManager:
    """
    配置文件管理器
    管理所有配置文件（映射表路径、时间窗口、评分权重、异常阈值）
    支持 YAML 格式；配置变更后自动记录版本
    """

    DEFAULT_CONFIG = {
        "mapping_table_path": "config/drug_code_mapping.yaml",
        "time_window_hours": 24,
        "scoring_weights": {
            "exact_match": 1.0,
            "fuzzy_match": 0.8,
            "degraded_match": 0.6,
            "time_window_bonus": 0.1,
            "time_window_penalty": 0.2,
            "missing_billing_weight": 0.3,
            "stock_mismatch_weight": 0.2,
            "in_transit_weight": 0.1
        },
        "anomaly_thresholds": {
            "quantity_diff_percent": 5.0,
            "min_confidence_threshold": 0.5,
            "max_anomalies_to_report": 100
        }
    }

    def __init__(self, config_dir: str = "config"):
        """
        初始化配置管理器

        Args:
            config_dir: 配置文件目录
        """
        self.config_dir = Path(config_dir)
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.versions_dir = self.config_dir / "versions"
        self.versions_dir.mkdir(parents=True, exist_ok=True)
        self._current_config = None

    def load_config(self, config_path: Optional[str] = None) -> Dict[str, Any]:
        """
        加载配置文件

        Args:
            config_path: 配置文件路径（如果为None则加载默认配置）

        Returns:
            Dict: 配置字典
        """
        if config_path is None:
            # 尝试加载默认配置文件
            default_path = self.config_dir / "default_config.yaml"
            if default_path.exists():
                config_path = str(default_path)
            else:
                # 返回默认配置
                self._current_config = self.DEFAULT_CONFIG.copy()
                return self._current_config.copy()

        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
                self._current_config = config
                return config
        except FileNotFoundError:
            # 文件不存在，返回默认配置
            self._current_config = self.DEFAULT_CONFIG.copy()
            return self._current_config.copy()
        except yaml.YAMLError:
            # YAML解析错误，返回默认配置
            self._current_config = self.DEFAULT_CONFIG.copy()
            return self._current_config.copy()

    def save_config(self, config: Dict[str, Any], output_path: str) -> None:
        """
        保存配置文件

        Args:
            config: 配置字典
            output_path: 输出文件路径
        """
        # 确保目录存在
        output_dir = Path(output_path).parent
        output_dir.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w', encoding='utf-8') as f:
            yaml.dump(config, f, allow_unicode=True, default_flow_style=False)

    def validate_config(self, config: Dict[str, Any]) -> tuple[bool, Optional[str]]:
        """
        校验配置格式

        Args:
            config: 配置字典

        Returns:
            (is_valid, error_message)
        """
        # 检查必填字段
        if "mapping_table_path" not in config:
            return False, "缺少必填字段: mapping_table_path"

        if "time_window_hours" not in config:
            return False, "缺少必填字段: time_window_hours"

        # 检查数据类型
        if not isinstance(config["time_window_hours"], (int, float)):
            return False, "time_window_hours 必须为数字"

        if config["time_window_hours"] <= 0:
            return False, "time_window_hours 必须大于 0"

        # 检查 scoring_weights 格式
        if "scoring_weights" in config:
            if not isinstance(config["scoring_weights"], dict):
                return False, "scoring_weights 必须为字典"

        # 检查 anomaly_thresholds 格式
        if "anomaly_thresholds" in config:
            if not isinstance(config["anomaly_thresholds"], dict):
                return False, "anomaly_thresholds 必须为字典"

        return True, None

    def save_version(self, config: Dict[str, Any], version_label: Optional[str] = None) -> str:
        """
        保存配置版本快照

        Args:
            config: 配置字典
            version_label: 版本标签（如 "v1.0"），如果为None则使用时间戳

        Returns:
            str: 版本文件路径
        """
        if version_label is None:
            timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
            version_label = f"v{timestamp}"

        version_filename = f"config_{version_label}.yaml"
        version_path = self.versions_dir / version_filename

        self.save_config(config, str(version_path))
        return str(version_path)

    def list_versions(self) -> list:
        """
        列出所有配置版本

        Returns:
            list: 版本信息列表
        """
        versions = []
        if not self.versions_dir.exists():
            return versions

        for version_file in sorted(self.versions_dir.glob("config_*.yaml")):
            # 提取版本标签
            stem = version_file.stem  # e.g., "config_v20240115"
            if stem.startswith("config_"):
                label = stem[7:]  # Remove "config_" prefix

            # 获取文件信息
            stat = version_file.stat()
            versions.append({
                "label": label,
                "path": str(version_file),
                "created": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
                "size": stat.st_size
            })

        return versions

    def rollback_to(self, version_label: str) -> Optional[Dict[str, Any]]:
        """
        回滚到指定版本

        Args:
            version_label: 版本标签

        Returns:
            Dict: 配置字典，如果版本不存在则返回None
        """
        version_filename = f"config_{version_label}.yaml"
        version_path = self.versions_dir / version_filename

        if not version_path.exists():
            return None

        return self.load_config(str(version_path))

    def get_current_config(self) -> Dict[str, Any]:
        """
        获取当前配置

        Returns:
            Dict: 当前配置字典
        """
        if self._current_config is None:
            return self.DEFAULT_CONFIG.copy()
        return self._current_config.copy()

    def update_config(self, updates: Dict[str, Any]) -> Dict[str, Any]:
        """
        更新当前配置的某些字段

        Args:
            updates: 要更新的字段

        Returns:
            Dict: 更新后的配置
        """
        if self._current_config is None:
            self._current_config = self.DEFAULT_CONFIG.copy()

        self._current_config.update(updates)
        return self._current_config.copy()

    @staticmethod
    def create_default_config_file(output_path: str) -> None:
        """
        创建默认配置文件

        Args:
            output_path: 输出文件路径
        """
        config = ConfigManager.DEFAULT_CONFIG.copy()

        # 添加注释
        config_with_comments = {
            "# 双通道药品对账配置文件": None,
            "# 版本": "1.0",
            "mapping_table_path": config["mapping_table_path"],
            "# 时间窗口（小时）": None,
            "time_window_hours": config["time_window_hours"],
            "# 评分权重": None,
            "scoring_weights": config["scoring_weights"],
            "# 异常阈值": None,
            "anomaly_thresholds": config["anomaly_thresholds"]
        }

        output_dir = Path(output_path).parent
        output_dir.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write("# 双通道药品对账配置文件\n")
            f.write("# 版本: 1.0\n\n")
            yaml.dump(config, f, allow_unicode=True, default_flow_style=False)