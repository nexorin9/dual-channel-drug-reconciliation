"""
异常分类器模块
将比对结果分为：漏计费、在途（在库差异）、在库差异三类
"""

from dataclasses import dataclass
from typing import Optional
from enum import Enum


class AnomalyType(Enum):
    """异常类型枚举"""
    NORMAL = "NORMAL"
    MISSING_BILLING = "MISSING_BILLING"
    IN_TRANSIT = "IN_TRANSIT"
    STOCK_MISMATCH = "STOCK_MISMATCH"


@dataclass
class AnomalyRecord:
    """异常记录数据类"""
    pharmacy_code: str
    spec: str
    lot_number: str
    pharmacy_stock: int
    his_billing: int
    medical_upload: int
    confidence: float = 1.0


@dataclass
class AnomalyResult:
    """分类结果数据类"""
    record: AnomalyRecord
    anomaly_type: AnomalyType
    confidence: float
    reason: str


class AnomalyClassifier:
    """
    异常分类器
    将三向比对结果分为：
    - MISSING_BILLING: 漏计费（药房有库存但 HIS 无计费）
    - IN_TRANSIT: 在途（已开方未计费，时间窗口内）
    - STOCK_MISMATCH: 在库差异（批号级数量不一致）
    - NORMAL: 正常
    """

    def __init__(self, config: Optional[dict] = None):
        """
        初始化异常分类器

        Args:
            config: 配置字典，包含：
                - time_window_hours: 时间窗口（默认24小时）
                - stock_diff_threshold: 在库差异阈值（默认0.05，即5%）
        """
        self.config = config or {}
        self.time_window_hours = self.config.get("time_window_hours", 24)
        self.stock_diff_threshold = self.config.get("stock_diff_threshold", 0.05)

    def classify_anomaly(self, record: AnomalyRecord) -> AnomalyResult:
        """
        对记录进行异常分类

        Args:
            record: 异常记录

        Returns:
            AnomalyResult: 分类结果
        """
        # 漏计费：药房有库存 + HIS 无计费记录 + 医保无上传记录
        if record.pharmacy_stock > 0 and record.his_billing == 0 and record.medical_upload == 0:
            confidence = self._calc_missing_billing_confidence(record)
            return AnomalyResult(
                record=record,
                anomaly_type=AnomalyType.MISSING_BILLING,
                confidence=confidence,
                reason="药房有库存但 HIS 无计费且医保无上传"
            )

        # 在途：HIS 有计费记录但数量 > 药房在库量 + 时间窗口内
        if record.his_billing > 0 and record.pharmacy_stock >= 0:
            # 如果 HIS 计费数量大于药房在库量，可能是已开方未计费（在途）
            if record.his_billing > record.pharmacy_stock:
                # 检查是否超时（这里需要时间窗口信息，暂时用简化逻辑）
                confidence = self._calc_in_transit_confidence(record)
                return AnomalyResult(
                    record=record,
                    anomaly_type=AnomalyType.IN_TRANSIT,
                    confidence=confidence,
                    reason=f"HIS 计费数量({record.his_billing}) > 药房在库量({record.pharmacy_stock})"
                )

        # 在库差异：批号级数量差异超过阈值
        if record.pharmacy_stock != record.his_billing:
            diff_ratio = abs(record.pharmacy_stock - record.his_billing) / max(record.pharmacy_stock, record.his_billing, 1)
            if diff_ratio > self.stock_diff_threshold:
                confidence = self._calc_stock_mismatch_confidence(record, diff_ratio)
                return AnomalyResult(
                    record=record,
                    anomaly_type=AnomalyType.STOCK_MISMATCH,
                    confidence=confidence,
                    reason=f"批号级数量差异{diff_ratio:.2%}，超过阈值{self.stock_diff_threshold:.2%}"
                )

        # 默认正常
        return AnomalyResult(
            record=record,
            anomaly_type=AnomalyType.NORMAL,
            confidence=1.0,
            reason="数量匹配，无异常"
        )

    def _calc_missing_billing_confidence(self, record: AnomalyRecord) -> float:
        """计算漏计费置信度"""
        confidence = 0.8
        # 库存越多，漏计费可能性越高
        if record.pharmacy_stock > 100:
            confidence += 0.1
        elif record.pharmacy_stock > 50:
            confidence += 0.05
        return min(confidence, 1.0)

    def _calc_in_transit_confidence(self, record: AnomalyRecord) -> float:
        """计算在途置信度"""
        confidence = 0.7
        # 计费数量与在库量差异越大，越可能是在途
        if record.his_billing > record.pharmacy_stock * 2:
            confidence += 0.15
        elif record.his_billing > record.pharmacy_stock:
            confidence += 0.1
        return min(confidence, 1.0)

    def _calc_stock_mismatch_confidence(self, record: AnomalyRecord, diff_ratio: float) -> float:
        """计算在库差异置信度"""
        confidence = 0.6
        # 差异比例越大，置信度越高
        if diff_ratio > 0.2:
            confidence += 0.2
        elif diff_ratio > 0.1:
            confidence += 0.1
        return min(confidence, 1.0)

    def classify_batch(self, records: list[AnomalyRecord]) -> list[AnomalyResult]:
        """
        批量分类

        Args:
            records: 异常记录列表

        Returns:
            分类结果列表
        """
        return [self.classify_anomaly(record) for record in records]

    def filter_by_type(self, results: list[AnomalyResult], anomaly_type: AnomalyType) -> list[AnomalyResult]:
        """
        按异常类型过滤结果

        Args:
            results: 分类结果列表
            anomaly_type: 异常类型

        Returns:
            过滤后的结果列表
        """
        return [r for r in results if r.anomaly_type == anomaly_type]

    def get_statistics(self, results: list[AnomalyResult]) -> dict:
        """
        获取分类统计信息

        Args:
            results: 分类结果列表

        Returns:
            统计信息字典
        """
        stats = {
            "total": len(results),
            "normal": 0,
            "missing_billing": 0,
            "in_transit": 0,
            "stock_mismatch": 0,
        }
        for r in results:
            if r.anomaly_type == AnomalyType.NORMAL:
                stats["normal"] += 1
            elif r.anomaly_type == AnomalyType.MISSING_BILLING:
                stats["missing_billing"] += 1
            elif r.anomaly_type == AnomalyType.IN_TRANSIT:
                stats["in_transit"] += 1
            elif r.anomaly_type == AnomalyType.STOCK_MISMATCH:
                stats["stock_mismatch"] += 1
        return stats