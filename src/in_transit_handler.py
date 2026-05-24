"""
In-Transit Handler Module
在途药品处理模块 - 处理"已开方但未计费"的药品判定
"""
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from dataclasses import dataclass


@dataclass
class InTransitResult:
    """在途判定结果"""
    is_in_transit: bool
    reason: str
    hours_elapsed: Optional[float] = None
    time_window_hours: Optional[int] = None


class InTransitHandler:
    """
    在途药品处理器
    处理"已开方但未计费"的在途药品判定
    时间窗口可配置；超时后自动重新分类为"异常"而非"在途"
    """

    def __init__(self, default_time_window_hours: int = 24):
        """
        初始化在途处理器

        Args:
            default_time_window_hours: 默认时间窗口（小时）
        """
        self.default_time_window_hours = default_time_window_hours

    def is_in_transit(
        self,
        his_record: Dict[str, Any],
        pharmacy_record: Optional[Dict[str, Any]],
        time_window_hours: Optional[int] = None
    ) -> InTransitResult:
        """
        判断药品是否处于在途状态

        在途定义：
        - HIS 有计费记录（已开方）
        - 药房在库数量不足以覆盖计费数量（已开方但未及时补货/计费）
        - 且时间在窗口范围内

        Args:
            his_record: HIS计费记录（包含计费时间、计费数量等）
            pharmacy_record: 药房在库记录（包含在库数量等），可以为None
            time_window_hours: 时间窗口小时数（默认从配置读取）

        Returns:
            InTransitResult: 在途判定结果
        """
        if time_window_hours is None:
            time_window_hours = self.default_time_window_hours

        # 获取计费时间
        billing_time = his_record.get("计费时间") or his_record.get("billing_time")
        if not billing_time:
            return InTransitResult(
                is_in_transit=False,
                reason="HIS记录缺少计费时间"
            )

        # 解析计费时间
        if isinstance(billing_time, str):
            try:
                billing_datetime = datetime.strptime(billing_time, "%Y-%m-%d %H:%M:%S")
            except ValueError:
                try:
                    billing_datetime = datetime.strptime(billing_time, "%Y-%m-%d")
                except ValueError:
                    return InTransitResult(
                        is_in_transit=False,
                        reason=f"计费时间格式无法解析: {billing_time}"
                    )
        else:
            billing_datetime = billing_time

        # 计算时间差
        now = datetime.now()
        time_diff = now - billing_datetime
        hours_elapsed = time_diff.total_seconds() / 3600

        # 获取计费数量
        billing_quantity = his_record.get("计费数量") or his_record.get("billing_quantity", 0)

        # 获取在库数量
        if pharmacy_record:
            stock_quantity = pharmacy_record.get("在库数量") or pharmacy_record.get("stock_quantity", 0)
        else:
            stock_quantity = 0

        # 判定逻辑：
        # 1. 如果计费数量 <= 在库数量，说明库存充足，不是"在途"（虽然可能已计费）
        # 2. 如果计费数量 > 在库数量，说明库存不足，可能处于"在途"状态
        # 3. 如果在时间窗口内，标记为"在途"；如果超时，标记为"非在途"（异常）

        if billing_quantity <= stock_quantity:
            return InTransitResult(
                is_in_transit=False,
                reason="库存充足，无需在途",
                hours_elapsed=hours_elapsed,
                time_window_hours=time_window_hours
            )

        # 计费数量 > 在库数量，检查时间窗口
        if hours_elapsed <= time_window_hours:
            return InTransitResult(
                is_in_transit=True,
                reason=f"在时间窗口内（{hours_elapsed:.1f}小时 ≤ {time_window_hours}小时）",
                hours_elapsed=hours_elapsed,
                time_window_hours=time_window_hours
            )
        else:
            return InTransitResult(
                is_in_transit=False,
                reason=f"超出时间窗口（{hours_elapsed:.1f}小时 > {time_window_hours}小时）",
                hours_elapsed=hours_elapsed,
                time_window_hours=time_window_hours
            )

    def classify_as_anomaly(
        self,
        his_record: Dict[str, Any],
        pharmacy_record: Optional[Dict[str, Any]] = None,
        time_window_hours: Optional[int] = None
    ) -> str:
        """
        根据在途判定结果决定分类

        如果在途处理器返回False（非在途），说明已经超时，
        应该由调用方将其归类为异常（而非"在途"）

        Args:
            his_record: HIS计费记录
            pharmacy_record: 药房在库记录
            time_window_hours: 时间窗口小时数

        Returns:
            str: 'IN_TRANSIT' 或 'TIMEOUT_ANOMALY'
        """
        result = self.is_in_transit(his_record, pharmacy_record, time_window_hours)

        if result.is_in_transit:
            return 'IN_TRANSIT'
        else:
            return 'TIMEOUT_ANOMALY'

    def get_time_window(self, config_path: Optional[str] = None) -> int:
        """
        从配置文件读取时间窗口设置

        Args:
            config_path: 配置文件路径（YAML格式）

        Returns:
            int: 时间窗口小时数
        """
        if config_path is None:
            return self.default_time_window_hours

        # 简单的配置文件读取（支持 YAML）
        try:
            import yaml
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
                return config.get('time_window_hours', self.default_time_window_hours)
        except Exception:
            # 如果读取失败，使用默认值
            return self.default_time_window_hours