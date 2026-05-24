"""
置信度打分与异常排序模块
对每条异常记录打分（考虑匹配方式、时间窗口、分类类型）
按置信度降序输出异常台账
支持用户配置排序权重
"""

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from enum import Enum

from src.anomaly_classifier import AnomalyResult, AnomalyType, AnomalyRecord


class MatchStatus(Enum):
    """匹配状态枚举（与 reconciliation_engine.py 保持一致）"""
    EXACT = "EXACT"
    FUZZY = "FUZZY"
    DEGRADED = "DEGRADED"
    FAILED = "FAILED"


@dataclass
class ScoredAnomaly:
    """带置信度分数的异常记录"""
    # 来源数据
    pharmacy_code: str
    spec: str
    lot_number: str
    pharmacy_stock: int = 0
    his_billing: int = 0
    medical_upload: int = 0

    # 匹配信息
    match_status: MatchStatus = MatchStatus.FAILED
    match_confidence: float = 0.0

    # 分类信息
    anomaly_type: AnomalyType = AnomalyType.NORMAL

    # 最终打分
    final_confidence: float = 0.0
    score_breakdown: Dict[str, float] = field(default_factory=dict)
    score_reason: str = ""

    @property
    def display_type(self) -> str:
        """可读的异常类型"""
        mapping = {
            AnomalyType.NORMAL: "正常",
            AnomalyType.MISSING_BILLING: "漏计费",
            AnomalyType.IN_TRANSIT: "在途",
            AnomalyType.STOCK_MISMATCH: "在库差异",
        }
        return mapping.get(self.anomaly_type, "未知")

    @property
    def display_status(self) -> str:
        """可读的匹配状态"""
        mapping = {
            MatchStatus.EXACT: "精确",
            MatchStatus.FUZZY: "模糊",
            MatchStatus.DEGRADED: "降级",
            MatchStatus.FAILED: "失败",
        }
        return mapping.get(self.match_status, "未知")


class ConfidenceScorer:
    """
    置信度打分器
    综合匹配方式、时间窗口、分类类型计算最终置信度
    """

    # 默认权重配置
    DEFAULT_WEIGHTS = {
        # 匹配方式基础分
        "match_exact": 1.0,
        "match_fuzzy": 0.8,
        "match_degraded": 0.6,
        "match_failed": 0.0,

        # 时间窗口调整
        "time_window_bonus": 0.1,    # 在窗口内 +0.1
        "time_window_penalty": -0.2,  # 超出窗口 -0.2

        # 异常类型严重度权重
        "anomaly_missing_billing": 0.3,
        "anomaly_stock_mismatch": 0.2,
        "anomaly_in_transit": 0.1,
        "anomaly_normal": 0.0,
    }

    def __init__(self, weights: Optional[Dict[str, float]] = None):
        """
        初始化置信度打分器

        Args:
            weights: 自定义权重配置，若为 None 则使用默认配置
        """
        self.weights = weights or self.DEFAULT_WEIGHTS.copy()

    def score(
        self,
        anomaly_result: AnomalyResult,
        match_status: MatchStatus = MatchStatus.EXACT,
        match_confidence: float = 1.0,
        time_window_hours: Optional[float] = None,
        is_within_window: bool = True
    ) -> ScoredAnomaly:
        """
        对单条异常记录打分

        Args:
            anomaly_result: 异常分类结果
            match_status: 匹配状态
            match_confidence: 匹配置信度（来自 reconciliation_engine）
            time_window_hours: 时间窗口（小时），用于判断是否超时
            is_within_window: 是否在时间窗口内

        Returns:
            ScoredAnomaly: 带分数的异常记录
        """
        record = anomaly_result.record
        anomaly_type = anomaly_result.anomaly_type

        # 构建分数明细
        breakdown = {}
        reason_parts = []

        # 1. 匹配方式基础分
        match_key = f"match_{match_status.value.lower()}"
        base_score = self.weights.get(match_key, 0.0)
        breakdown["match_base"] = base_score
        reason_parts.append(f"匹配={match_status.value}({base_score:.1f})")

        # 2. 时间窗口调整
        time_adjustment = 0.0
        if match_status != MatchStatus.EXACT:
            if is_within_window:
                time_adjustment = self.weights.get("time_window_bonus", 0.1)
                breakdown["time_window"] = time_adjustment
                reason_parts.append(f"窗口内+{time_adjustment:.1f}")
            else:
                time_adjustment = self.weights.get("time_window_penalty", -0.2)
                breakdown["time_window"] = time_adjustment
                reason_parts.append(f"超时{time_adjustment:.1f}")

        # 3. 异常类型权重
        anomaly_key = f"anomaly_{anomaly_type.value.lower()}"
        anomaly_weight = self.weights.get(anomaly_key, 0.0)
        breakdown["anomaly_weight"] = anomaly_weight
        reason_parts.append(f"异常权重={anomaly_weight:.1f}")

        # 计算最终分数
        final_confidence = base_score + time_adjustment + anomaly_weight

        # 如果匹配置信度 < 1.0，调整最终分数
        if match_confidence < 1.0:
            adjustment = match_confidence - 1.0
            final_confidence += adjustment * 0.3  # 匹配置信度的影响因子
            breakdown["match_confidence_adj"] = adjustment * 0.3
            reason_parts.append(f"匹配置信度调整={adjustment*0.3:.2f}")

        # 确保分数在 [0.0, 1.0] 范围内
        final_confidence = max(0.0, min(1.0, final_confidence))

        # 构建 ScoredAnomaly
        scored = ScoredAnomaly(
            pharmacy_code=record.pharmacy_code,
            spec=record.spec,
            lot_number=record.lot_number,
            pharmacy_stock=record.pharmacy_stock,
            his_billing=record.his_billing,
            medical_upload=record.medical_upload,
            match_status=match_status,
            match_confidence=match_confidence,
            anomaly_type=anomaly_type,
            final_confidence=round(final_confidence, 4),
            score_breakdown=breakdown,
            score_reason="; ".join(reason_parts)
        )

        return scored

    def score_batch(
        self,
        anomaly_results: List[AnomalyResult],
        match_info_list: Optional[List[Dict[str, Any]]] = None
    ) -> List[ScoredAnomaly]:
        """
        批量打分

        Args:
            anomaly_results: 异常分类结果列表
            match_info_list: 每个结果的匹配信息列表（可选）
                若提供，应包含：match_status, match_confidence, is_within_window

        Returns:
            排序后的带分数异常列表（按 final_confidence 降序）
        """
        scored_list = []

        for i, anomaly_result in enumerate(anomaly_results):
            # 获取匹配信息
            if match_info_list and i < len(match_info_list):
                info = match_info_list[i]
                match_status = info.get("match_status", MatchStatus.FAILED)
                match_confidence = info.get("match_confidence", 0.0)
                is_within_window = info.get("is_within_window", True)
            else:
                # 默认值
                match_status = MatchStatus.FAILED
                match_confidence = 0.0
                is_within_window = True

            scored = self.score(
                anomaly_result,
                match_status,
                match_confidence,
                is_within_window=is_within_window
            )
            scored_list.append(scored)

        # 按最终置信度降序排序
        scored_list.sort(key=lambda x: x.final_confidence, reverse=True)

        return scored_list

    def sort_by_confidence(
        self,
        scored_anomalies: List[ScoredAnomaly]
    ) -> List[ScoredAnomaly]:
        """
        按置信度降序排序

        Args:
            scored_anomalies: 带分数的异常列表

        Returns:
            排序后的列表
        """
        return sorted(scored_anomalies, key=lambda x: x.final_confidence, reverse=True)

    def get_top_anomalies(
        self,
        scored_anomalies: List[ScoredAnomaly],
        top_n: int = 10,
        min_confidence: float = 0.0
    ) -> List[ScoredAnomaly]:
        """
        获取置信度最高的前 N 条异常

        Args:
            scored_anomalies: 带分数的异常列表
            top_n: 返回数量
            min_confidence: 最低置信度阈值

        Returns:
            过滤并截取后的列表
        """
        filtered = [a for a in scored_anomalies if a.final_confidence >= min_confidence]
        return filtered[:top_n]

    def export_to_csv_format(
        self,
        scored_anomalies: List[ScoredAnomaly]
    ) -> List[Dict[str, Any]]:
        """
        导出为 CSV 格式的数据

        Args:
            scored_anomalies: 带分数的异常列表

        Returns:
            字典列表（可用于 pandas DataFrame）
        """
        rows = []
        for a in scored_anomalies:
            rows.append({
                "药品编码": a.pharmacy_code,
                "规格": a.spec,
                "批号": a.lot_number,
                "药房在库": a.pharmacy_stock,
                "HIS计费": a.his_billing,
                "医保上传": a.medical_upload,
                "异常类型": a.display_type,
                "匹配状态": a.display_status,
                "匹配置信度": a.match_confidence,
                "最终置信度": a.final_confidence,
                "评分说明": a.score_reason,
            })
        return rows


def load_scoring_weights(yaml_path: str) -> Dict[str, float]:
    """
    从 YAML 文件加载评分权重配置

    Args:
        yaml_path: 配置文件路径

    Returns:
        权重配置字典
    """
    import yaml
    with open(yaml_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    return config.get('scoring_weights', {})


if __name__ == '__main__':
    print("ConfidenceScorer 模块已加载")
    print("可用权重:", list(ConfidenceScorer.DEFAULT_WEIGHTS.keys()))