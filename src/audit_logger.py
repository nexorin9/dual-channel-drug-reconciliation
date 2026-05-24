"""
Audit Logger Module
审计日志模块 - 记录每次对账操作的详细日志
符合飞检/内审要求
"""
import os
import csv
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any


class AuditLogger:
    """
    审计日志记录器
    记录每次对账操作的详细日志（导入文件名、导入时间、比结果条数、输出文件名、操作者）
    日志格式符合飞检/内审要求
    """

    def __init__(self, log_dir: str = "logs"):
        """
        初始化审计日志记录器

        Args:
            log_dir: 日志文件存放目录
        """
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)

        # 获取当前年月用于日志文件名
        now = datetime.now()
        self.log_filename = f"audit_{now.strftime('%Y%m')}.log"
        self.log_filepath = self.log_dir / self.log_filename

        # 确保日志文件存在
        if not self.log_filepath.exists():
            self.log_filepath.touch()

    def _write_log(self, log_entry: Dict[str, Any]) -> None:
        """
        写入单条日志

        Args:
            log_entry: 日志条目字典
        """
        with open(self.log_filepath, 'a', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=log_entry.keys())
            writer.writerow(log_entry)

    def log_reconciliation_run(
        self,
        pharmacy_file: str,
        his_file: str,
        medical_file: str,
        result_summary: Dict[str, Any],
        operator: str = "SYSTEM"
    ) -> str:
        """
        记录一次对账操作

        Args:
            pharmacy_file: 药房在库台账文件路径
            his_file: HIS计费记录文件路径
            medical_file: 医保上传记录文件路径
            result_summary: 对账结果摘要（包含matched/fuzzy/degraded/failed数量等）
            operator: 操作者（默认 SYSTEM）

        Returns:
            日志条目ID（时间戳）
        """
        now = datetime.now()
        log_id = now.strftime("%Y%m%d%H%M%S%f")

        # 构建日志条目
        log_entry = {
            "log_id": log_id,
            "timestamp": now.strftime("%Y-%m-%d %H:%M:%S"),
            "operation_type": "RECONCILIATION_RUN",
            "pharmacy_file": os.path.basename(pharmacy_file),
            "his_file": os.path.basename(his_file),
            "medical_file": os.path.basename(medical_file),
            "matched_count": result_summary.get("matched_count", 0),
            "fuzzy_count": result_summary.get("fuzzy_count", 0),
            "degraded_count": result_summary.get("degraded_count", 0),
            "failed_count": result_summary.get("failed_count", 0),
            "anomaly_count": result_summary.get("anomaly_count", 0),
            "output_file": result_summary.get("output_file", ""),
            "operator": operator
        }

        self._write_log(log_entry)
        return log_id

    def log_mapping_update(
        self,
        mapping_file: str,
        version: str,
        operator: str = "SYSTEM"
    ) -> str:
        """
        记录映射表更新操作

        Args:
            mapping_file: 映射表文件路径
            version: 映射表版本
            operator: 操作者

        Returns:
            日志条目ID
        """
        now = datetime.now()
        log_id = now.strftime("%Y%m%d%H%M%S%f")

        log_entry = {
            "log_id": log_id,
            "timestamp": now.strftime("%Y-%m-%d %H:%M:%S"),
            "operation_type": "MAPPING_UPDATE",
            "mapping_file": os.path.basename(mapping_file),
            "mapping_version": version,
            "operator": operator
        }

        self._write_log(log_entry)
        return log_id

    def query_by_date_range(
        self,
        start_date: str,
        end_date: str
    ) -> List[Dict[str, Any]]:
        """
        按日期范围查询日志

        Args:
            start_date: 开始日期（YYYY-MM-DD）
            end_date: 结束日期（YYYY-MM-DD）

        Returns:
            日志条目列表
        """
        results = []

        try:
            with open(self.log_filepath, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    log_date = row.get("timestamp", "")[:10]
                    if start_date <= log_date <= end_date:
                        results.append(row)
        except FileNotFoundError:
            pass

        return results

    def query_by_anomaly_type(self, anomaly_type: str) -> List[Dict[str, Any]]:
        """
        按异常类型查询日志（通过operation_type）

        Args:
            anomaly_type: 操作类型

        Returns:
            日志条目列表
        """
        results = []

        try:
            with open(self.log_filepath, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if row.get("operation_type") == anomaly_type:
                        results.append(row)
        except FileNotFoundError:
            pass

        return results

    def query_by_operator(self, operator: str) -> List[Dict[str, Any]]:
        """
        按操作者查询日志

        Args:
            operator: 操作者名称

        Returns:
            日志条目列表
        """
        results = []

        try:
            with open(self.log_filepath, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if row.get("operator") == operator:
                        results.append(row)
        except FileNotFoundError:
            pass

        return results

    def get_recent_logs(self, count: int = 10) -> List[Dict[str, Any]]:
        """
        获取最近的日志条目

        Args:
            count: 返回条目数量

        Returns:
            日志条目列表
        """
        results = []

        try:
            with open(self.log_filepath, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                all_rows = list(reader)
                results = all_rows[-count:] if len(all_rows) >= count else all_rows
        except FileNotFoundError:
            pass

        return results

    def get_statistics(self, start_date: Optional[str] = None, end_date: Optional[str] = None) -> Dict[str, Any]:
        """
        获取日志统计信息

        Args:
            start_date: 开始日期（可选）
            end_date: 结束日期（可选）

        Returns:
            统计信息字典
        """
        logs = self.query_by_date_range(start_date, end_date) if start_date and end_date else []

        if not logs:
            # 如果没有指定日期范围，读取所有日志
            try:
                with open(self.log_filepath, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    logs = list(reader)
            except FileNotFoundError:
                logs = []

        stats = {
            "total_runs": 0,
            "total_anomalies": 0,
            "operators": set(),
            "operation_types": set()
        }

        for log in logs:
            if log.get("operation_type") == "RECONCILIATION_RUN":
                stats["total_runs"] += 1
                stats["total_anomalies"] += int(log.get("anomaly_count", 0))
            stats["operators"].add(log.get("operator", "UNKNOWN"))
            stats["operation_types"].add(log.get("operation_type", "UNKNOWN"))

        stats["operators"] = list(stats["operators"])
        stats["operation_types"] = list(stats["operation_types"])

        return stats