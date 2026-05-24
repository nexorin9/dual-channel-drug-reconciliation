"""
Degraded Matcher Module
降级匹配置信度标注模块 - 对无法精确匹配的记录进行降级匹配
"""
from enum import Enum
from typing import Optional, Dict, Any
from dataclasses import dataclass


class DegradedReason(Enum):
    """降级原因枚举"""
    MISSING_LOT = "MISSING_LOT"           # 批号缺失
    MISSING_MAPPING = "MISSING_MAPPING"   # 编码映射缺失
    TIME_WINDOW_EXCEEDED = "TIME_WINDOW_EXCEEDED"  # 时间窗口超期


@dataclass
class DegradedMatchResult:
    """降级匹配结果"""
    is_degraded: bool
    confidence_score: float
    reason: Optional[str] = None
    matched_fields: Optional[Dict[str, Any]] = None
    unmatched_fields: Optional[Dict[str, Any]] = None


class DegradedMatcher:
    """
    降级匹配处理器
    对无法精确匹配的记录进行降级匹配（药品编码+规格，不匹配批号）
    标注降级原因与置信度（< 1.0）
    """

    # 降级原因对应的置信度打分
    CONFIDENCE_SCORES = {
        DegradedReason.MISSING_LOT: 0.7,           # 批号缺失：置信度 0.7
        DegradedReason.MISSING_MAPPING: 0.5,      # 映射缺失：置信度 0.5
        DegradedReason.TIME_WINDOW_EXCEEDED: 0.4,  # 时间窗口超期：置信度 0.4
    }

    def __init__(self):
        """初始化降级匹配器"""
        pass

    def match_degraded(
        self,
        pharmacy_record: Dict[str, Any],
        his_record: Dict[str, Any],
        reason: str
    ) -> DegradedMatchResult:
        """
        执行降级匹配

        Args:
            pharmacy_record: 药房在库记录
            his_record: HIS计费记录
            reason: 降级原因字符串

        Returns:
            DegradedMatchResult: 降级匹配结果
        """
        # 解析降级原因
        degraded_reason = self._parse_reason(reason)
        confidence_score = self._get_confidence_score(degraded_reason)

        # 提取已匹配字段（药品编码+规格）
        matched_fields = {}
        unmatched_fields = {}

        # 药品编码匹配
        pharmacy_code = pharmacy_record.get("药品编码") or pharmacy_record.get("pharmacy_code")
        his_code = his_record.get("药品编码") or his_record.get("his_code")
        if pharmacy_code == his_code:
            matched_fields["药品编码"] = pharmacy_code
        else:
            unmatched_fields["药品编码"] = {"pharmacy": pharmacy_code, "his": his_code}

        # 规格匹配
        pharmacy_spec = pharmacy_record.get("规格") or pharmacy_record.get("specification")
        his_spec = his_record.get("规格") or his_record.get("specification")
        if pharmacy_spec == his_spec:
            matched_fields["规格"] = pharmacy_spec
        else:
            unmatched_fields["规格"] = {"pharmacy": pharmacy_spec, "his": his_spec}

        # 批号不匹配（这是降级的原因）
        pharmacy_lot = pharmacy_record.get("批号") or pharmacy_record.get("lot_number")
        his_lot = his_record.get("批号") or his_record.get("lot_number")
        unmatched_fields["批号"] = {"pharmacy": pharmacy_lot, "his": his_lot}

        return DegradedMatchResult(
            is_degraded=True,
            confidence_score=confidence_score,
            reason=reason,
            matched_fields=matched_fields,
            unmatched_fields=unmatched_fields
        )

    def _parse_reason(self, reason: str) -> DegradedReason:
        """解析降级原因字符串为枚举"""
        reason_upper = reason.upper()
        if "LOT" in reason_upper or "批号" in reason:
            return DegradedReason.MISSING_LOT
        elif "MAPPING" in reason_upper or "映射" in reason:
            return DegradedReason.MISSING_MAPPING
        elif "TIME" in reason_upper or "窗口" in reason:
            return DegradedReason.TIME_WINDOW_EXCEEDED
        else:
            return DegradedReason.MISSING_LOT  # 默认

    def _get_confidence_score(self, reason: DegradedReason) -> float:
        """根据降级原因获取置信度"""
        return self.CONFIDENCE_SCORES.get(reason, 0.5)

    def is_degraded_match(self, match_status: str) -> bool:
        """
        判断是否为降级匹配状态

        Args:
            match_status: 匹配状态字符串（如 'DEGRADED'）

        Returns:
            bool: 是否为降级匹配
        """
        return match_status.upper() == "DEGRADED"

    def get_degraded_records(
        self,
        records: list,
        match_status_field: str = "match_status"
    ) -> list:
        """
        从记录列表中筛选出降级匹配记录

        Args:
            records: 记录列表
            match_status_field: 匹配状态字段名

        Returns:
            list: 降级匹配记录列表
        """
        degraded_records = []
        for record in records:
            status = record.get(match_status_field, "")
            if self.is_degraded_match(status):
                degraded_records.append(record)
        return degraded_records

    def annotate_degraded(
        self,
        record: Dict[str, Any],
        reason: str,
        confidence_score: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        为记录标注降级匹配信息

        Args:
            record: 原始记录
            reason: 降级原因
            confidence_score: 置信度（如果为None则自动计算）

        Returns:
            Dict: 添加了降级标注的记录
        """
        annotated = record.copy()
        annotated["DEGRADED"] = True
        annotated["degraded_reason"] = reason

        if confidence_score is None:
            degraded_reason = self._parse_reason(reason)
            confidence_score = self._get_confidence_score(degraded_reason)

        annotated["confidence_score"] = confidence_score

        return annotated