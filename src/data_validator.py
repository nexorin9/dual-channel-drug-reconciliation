"""
Data Validator Module
数据质量校验模块 - 对导入的三份数据做字段级校验
"""
import re
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field


@dataclass
class ValidationIssue:
    """校验问题"""
    row_index: int
    field_name: str
    issue_type: str  # MISSING_REQUIRED, INVALID_FORMAT, OUT_OF_RANGE
    description: str
    value: Any = None


@dataclass
class ValidationReport:
    """校验报告"""
    total_records: int
    valid_records: int
    invalid_records: int
    issues: List[ValidationIssue] = field(default_factory=list)
    invalid_rows: List[int] = field(default_factory=list)

    def has_issues(self) -> bool:
        """是否有校验问题"""
        return len(self.issues) > 0

    def get_issue_summary(self) -> Dict[str, int]:
        """获取问题汇总"""
        summary = {}
        for issue in self.issues:
            summary[issue.issue_type] = summary.get(issue.issue_type, 0) + 1
        return summary


class DataValidator:
    """
    数据质量校验器
    对导入的三份数据（药房在库/HIS计费/医保上传）做字段级校验
    输出数据质量报告（不合格记录清单）
    """

    # 必填字段定义
    REQUIRED_FIELDS = {
        "pharmacy": ["药品编码", "规格", "批号", "在库数量", "有效期内"],
        "his": ["药品编码", "规格", "计费时间", "计费数量"],
        "medical": ["药品编码", "规格", "上传时间", "上传数量"]
    }

    # 日期格式正则
    DATE_PATTERNS = [
        r"\d{4}-\d{2}-\d{2}",           # YYYY-MM-DD
        r"\d{4}/\d{2}/\d{2}",           # YYYY/MM/DD
        r"\d{8}",                       # YYYYMMDD
        r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}",  # YYYY-MM-DD HH:MM:SS
        r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}",       # YYYY-MM-DD HH:MM
    ]

    # 批号格式（字母+数字组合）
    LOT_PATTERN = r"^[A-Z0-9]+$"

    def __init__(self):
        """初始化数据校验器"""
        pass

    def validate_pharmacy_stock(self, df) -> ValidationReport:
        """
        校验药房在库台账

        Args:
            df: pandas DataFrame

        Returns:
            ValidationReport: 校验报告
        """
        return self._validate_dataframe(
            df,
            "pharmacy",
            additional_checks={
                "批号": self._check_lot_format,
                "有效期内": self._check_date_not_expired,
                "在库数量": self._check_positive_integer
            }
        )

    def validate_his_billing(self, df) -> ValidationReport:
        """
        校验 HIS 计费记录

        Args:
            df: pandas DataFrame

        Returns:
            ValidationReport: 校验报告
        """
        return self._validate_dataframe(
            df,
            "his",
            additional_checks={
                "计费时间": self._check_datetime_format,
                "计费数量": self._check_positive_integer,
                "患者ID脱敏": lambda x: self._check_optional_string(x, "患者ID脱敏")
            }
        )

    def validate_medical_upload(self, df) -> ValidationReport:
        """
        校验医保上传记录

        Args:
            df: pandas DataFrame

        Returns:
            ValidationReport: 校验报告
        """
        return self._validate_dataframe(
            df,
            "medical",
            additional_checks={
                "上传时间": self._check_datetime_format,
                "上传数量": self._check_positive_integer,
                "医保支付金额": self._check_non_negative_number
            }
        )

    def _validate_dataframe(
        self,
        df,
        data_type: str,
        additional_checks: Optional[Dict[str, callable]] = None
    ) -> ValidationReport:
        """
        校验 DataFrame

        Args:
            df: pandas DataFrame
            data_type: 数据类型（pharmacy/his/medical）
            additional_checks: 额外校验函数

        Returns:
            ValidationReport: 校验报告
        """
        issues = []
        invalid_rows = set()
        required_fields = self.REQUIRED_FIELDS.get(data_type, [])

        # 逐行校验
        for idx, row in df.iterrows():
            row_issues = []

            # 1. 必填字段检查
            for field_name in required_fields:
                if field_name not in row or pd.isna(row[field_name]) or row[field_name] == "":
                    row_issues.append(ValidationIssue(
                        row_index=idx,
                        field_name=field_name,
                        issue_type="MISSING_REQUIRED",
                        description=f"缺少必填字段: {field_name}",
                        value=row.get(field_name)
                    ))
                    invalid_rows.add(idx)

            # 2. 额外校验
            if additional_checks:
                for field_name, check_func in additional_checks.items():
                    if field_name in row and not pd.isna(row[field_name]):
                        try:
                            is_valid, error_msg = check_func(row[field_name])
                            if not is_valid:
                                row_issues.append(ValidationIssue(
                                    row_index=idx,
                                    field_name=field_name,
                                    issue_type="INVALID_FORMAT",
                                    description=error_msg,
                                    value=row[field_name]
                                ))
                                invalid_rows.add(idx)
                        except Exception:
                            pass

            issues.extend(row_issues)

        valid_count = len(df) - len(invalid_rows)

        return ValidationReport(
            total_records=len(df),
            valid_records=valid_count,
            invalid_records=len(invalid_rows),
            issues=issues,
            invalid_rows=sorted(list(invalid_rows))
        )

    def _check_lot_format(self, value: Any) -> Tuple[bool, str]:
        """检查批号格式"""
        if value is None or value == "":
            return False, "批号不能为空"
        if not re.match(self.LOT_PATTERN, str(value)):
            return False, f"批号格式无效: {value}（应为字母+数字组合）"
        return True, ""

    def _check_date_not_expired(self, value: Any) -> Tuple[bool, str]:
        """检查日期是否已过期"""
        if value is None or value == "":
            return False, "有效期内不能为空"
        try:
            if isinstance(value, str):
                date = datetime.strptime(value, "%Y-%m-%d")
            elif isinstance(value, datetime):
                date = value
            else:
                return False, f"日期格式无效: {value}"

            if date < datetime.now():
                return False, f"有效期已过: {value}"
            return True, ""
        except ValueError:
            return False, f"日期格式无效: {value}"

    def _check_positive_integer(self, value: Any) -> Tuple[bool, str]:
        """检查正整数"""
        try:
            int_val = int(value)
            if int_val <= 0:
                return False, f"必须为正整数: {value}"
            return True, ""
        except (ValueError, TypeError):
            return False, f"必须为正整数: {value}"

    def _check_non_negative_number(self, value: Any) -> Tuple[bool, str]:
        """检查非负数"""
        try:
            float_val = float(value)
            if float_val < 0:
                return False, f"必须为非负数: {value}"
            return True, ""
        except (ValueError, TypeError):
            return False, f"必须为数字: {value}"

    def _check_datetime_format(self, value: Any) -> Tuple[bool, str]:
        """检查日期时间格式"""
        if value is None or value == "":
            return False, "日期时间不能为空"

        value_str = str(value)
        for pattern in self.DATE_PATTERNS:
            if re.match(pattern, value_str):
                return True, ""

        return False, f"日期时间格式无效: {value}"

    def _check_optional_string(self, value: Any, field_name: str) -> Tuple[bool, str]:
        """检查可选字符串字段"""
        # 可选字段，允许为空
        if value is None or value == "":
            return True, ""
        if isinstance(value, str):
            return True, ""
        return False, f"{field_name}格式无效"

    def export_quality_report(
        self,
        report: ValidationReport,
        output_path: str
    ) -> None:
        """
        导出数据质量报告到 CSV

        Args:
            report: 校验报告
            output_path: 输出文件路径
        """
        import csv

        with open(output_path, 'w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(["行号", "字段名", "问题类型", "描述", "值"])

            for issue in report.issues:
                writer.writerow([
                    issue.row_index,
                    issue.field_name,
                    issue.issue_type,
                    issue.description,
                    issue.value
                ])


# Import pandas for type checking
import pandas as pd