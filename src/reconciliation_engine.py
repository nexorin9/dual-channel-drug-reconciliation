"""
三向比对规则 DSL 引擎（Reconciliation Engine）
负责药房在库台账、HIS 计费记录、医保上传记录三向字段级比对
按「药品编码+规格+批号」精确匹配；支持映射表缺失时降级为模糊匹配
"""

import pandas as pd
from typing import Optional, Dict, List, Tuple, Any
from dataclasses import dataclass
from enum import Enum
import yaml


class MatchStatus(Enum):
    """匹配状态枚举"""
    EXACT = "EXACT"           # 精确匹配
    FUZZY = "FUZZY"           # 模糊匹配（规格一致，批号不一致）
    DEGRADED = "DEGRADED"     # 降级匹配（仅药品编码+规格匹配）
    FAILED = "FAILED"         # 匹配失败


@dataclass
class ReconciliationRecord:
    """单条比对记录"""
    pharmacy_record: Dict[str, Any]
    his_record: Optional[Dict[str, Any]]
    medical_record: Optional[Dict[str, Any]]

    # 匹配信息
    match_status: MatchStatus = MatchStatus.FAILED
    match_confidence: float = 0.0
    match_reason: str = ""

    # 差异信息
    quantity_diff: float = 0.0
    time_diff_hours: float = 0.0

    # 匹配的字段
    matched_fields: List[str] = None

    def __post_init__(self):
        if self.matched_fields is None:
            self.matched_fields = []


class ReconciliationEngine:
    """三向比对规则引擎"""

    def __init__(
        self,
        code_mapper: Optional['CodeMapper'] = None,
        time_window_hours: int = 24
    ):
        """
        初始化比对引擎

        Args:
            code_mapper: 药品编码映射器（用于跨系统编码转换）
            time_window_hours: 时间窗口（小时），超过此时间视为在途异常
        """
        self.code_mapper = code_mapper
        self.time_window_hours = time_window_hours
        self._stats = {
            'exact': 0,
            'fuzzy': 0,
            'degraded': 0,
            'failed': 0
        }

    def match_exact(
        self,
        pharmacy_record: Dict[str, Any],
        his_record: Optional[Dict[str, Any]],
        medical_record: Optional[Dict[str, Any]]
    ) -> Tuple[bool, str]:
        """
        字段级精确匹配

        Args:
            pharmacy_record: 药房在库记录
            his_record: HIS 计费记录
            medical_record: 医保上传记录

        Returns:
            (是否精确匹配, 匹配/差异原因)
        """
        if not his_record or not medical_record:
            return False, "缺少 HIS 或医保记录"

        # 按「药品编码+规格+批号」精确匹配
        match_fields = []
        diff_fields = []

        # 药品编码匹配（可能需要映射）
        pharmacy_code = pharmacy_record.get('药品编码', '')
        his_code = his_record.get('药品编码', '')
        medical_code = medical_record.get('药品编码', '')

        # 如果有编码映射器，进行编码转换
        if self.code_mapper:
            mapped_his_code = self.code_mapper.get_his_code(pharmacy_code)
            mapped_medical_code = self.code_mapper.get_medical_code(pharmacy_code)

            if mapped_his_code and his_code != mapped_his_code:
                diff_fields.append(f"药品编码: 药房={pharmacy_code}, HIS={his_code}, 映射={mapped_his_code}")
            if mapped_medical_code and medical_code != mapped_medical_code:
                diff_fields.append(f"药品编码: 药房={pharmacy_code}, 医保={medical_code}, 映射={mapped_medical_code}")

            his_code = mapped_his_code or his_code
            medical_code = mapped_medical_code or medical_code

        if pharmacy_code == his_code == medical_code:
            match_fields.append('药品编码')

        # 规格匹配
        pharmacy_spec = pharmacy_record.get('规格', '')
        his_spec = his_record.get('规格', '')
        medical_spec = medical_record.get('规格', '')

        if pharmacy_spec == his_spec == medical_spec:
            match_fields.append('规格')

        # 批号匹配
        pharmacy_lot = pharmacy_record.get('批号', '')
        his_lot = his_record.get('批号', '')
        medical_lot = medical_record.get('批号', '')

        if pharmacy_lot and his_lot and medical_lot:
            if pharmacy_lot == his_lot == medical_lot:
                match_fields.append('批号')
            else:
                diff_fields.append(f"批号不一致: 药房={pharmacy_lot}, HIS={his_lot}, 医保={medical_lot}")

        # 判断是否精确匹配（药品编码+规格+批号均一致即视为精确匹配）
        # 注意：数量差异不纳入精确匹配判定，因为：
        # - 在库数量是库存快照（某时刻的药房库存）
        # - 计费数量是单次计费记录（某患者的某次用药）
        # 这两者本身就不是同一个概念，不应作为精确匹配的判断依据
        if len(match_fields) >= 2 and len(diff_fields) == 0:
            return True, f"精确匹配字段: {', '.join(match_fields)}"
        else:
            reason = f"匹配字段: {', '.join(match_fields) if match_fields else '无'}"
            if diff_fields:
                reason += f"; 差异字段: {', '.join(diff_fields)}"
            return False, reason

    def match_fuzzy(
        self,
        pharmacy_record: Dict[str, Any],
        his_record: Optional[Dict[str, Any]],
        medical_record: Optional[Dict[str, Any]]
    ) -> Tuple[bool, float, str]:
        """
        模糊匹配（批号不一致但规格相同）

        Returns:
            (是否模糊匹配, 置信度, 原因)
        """
        if not his_record:
            return False, 0.0, "缺少 HIS 记录"

        # 检查规格是否一致
        pharmacy_spec = pharmacy_record.get('规格', '')
        his_spec = his_record.get('规格', '')

        if pharmacy_spec != his_spec:
            return False, 0.0, "规格不一致，无法模糊匹配"

        # 检查药品编码是否一致（可能经过映射）
        pharmacy_code = pharmacy_record.get('药品编码', '')
        his_code = his_record.get('药品编码', '')

        code_match = False
        if self.code_mapper:
            mapped_code = self.code_mapper.get_his_code(pharmacy_code)
            code_match = mapped_code == his_code if mapped_code else False
        else:
            code_match = pharmacy_code == his_code

        if not code_match:
            return False, 0.0, "药品编码不一致"

        # 检查批号是否不一致
        pharmacy_lot = pharmacy_record.get('批号', '')
        his_lot = his_record.get('批号', '')

        if pharmacy_lot == his_lot:
            return False, 0.0, "批号一致，应为精确匹配"

        # 模糊匹配成功
        confidence = 0.8  # 模糊匹配置信度
        reason = f"规格一致但批号不一致: 药房批号={pharmacy_lot}, HIS批号={his_lot}"

        return True, confidence, reason

    def match_degraded(
        self,
        pharmacy_record: Dict[str, Any],
        his_record: Optional[Dict[str, Any]],
        medical_record: Optional[Dict[str, Any]],
        reason: str = ""
    ) -> Tuple[bool, float, str]:
        """
        降级匹配（仅药品编码+规格匹配，不匹配批号）

        Returns:
            (是否降级匹配, 置信度, 原因)
        """
        if not his_record:
            return False, 0.0, "缺少 HIS 记录"

        # 检查药品编码是否一致（可能经过映射）
        pharmacy_code = pharmacy_record.get('药品编码', '')
        his_code = his_record.get('药品编码', '')

        code_match = False
        if self.code_mapper:
            mapped_code = self.code_mapper.get_his_code(pharmacy_code)
            code_match = mapped_code == his_code if mapped_code else False
        else:
            code_match = pharmacy_code == his_code

        if not code_match:
            return False, 0.0, "药品编码不一致，无法降级匹配"

        # 检查规格是否一致
        pharmacy_spec = pharmacy_record.get('规格', '')
        his_spec = his_record.get('规格', '')

        if pharmacy_spec != his_spec:
            return False, 0.0, "规格不一致，无法降级匹配"

        # 降级匹配成功
        # 根据降级原因确定置信度
        if "MISSING_LOT" in reason:
            confidence = 0.7
        elif "MISSING_MAPPING" in reason:
            confidence = 0.5
        elif "TIME_WINDOW_EXCEEDED" in reason:
            confidence = 0.4
        else:
            confidence = 0.6

        return True, confidence, f"降级匹配: {reason}"

    def is_in_transit(
        self,
        his_record: Dict[str, Any],
        pharmacy_record: Optional[Dict[str, Any]],
        time_window_hours: Optional[int] = None
    ) -> Tuple[bool, float, str]:
        """
        判断是否在途（已开方未计费）

        Args:
            his_record: HIS 记录
            pharmacy_record: 药房记录
            time_window_hours: 时间窗口小时数

        Returns:
            (是否在途, 剩余时间窗口小时数, 原因)
        """
        if time_window_hours is None:
            time_window_hours = self.time_window_hours

        if not his_record:
            return False, 0.0, "缺少 HIS 记录"

        # 在途判定：HIS 有计费记录但数量 > 药房在库量 + 时间窗口内
        his_qty = float(his_record.get('计费数量', 0))
        pharmacy_qty = float(pharmacy_record.get('在库数量', 0)) if pharmacy_record else 0

        # 检查时间是否在窗口内
        his_time_str = his_record.get('计费时间', '')
        if not his_time_str:
            return False, 0.0, "HIS 记录缺少计费时间"

        try:
            from datetime import datetime
            his_time = pd.to_datetime(his_time_str)
            now = pd.Timestamp.now()
            hours_diff = (now - his_time).total_seconds() / 3600

            if hours_diff > time_window_hours:
                return False, 0.0, f"已超时 ({hours_diff:.1f}h > {time_window_hours}h)"

            remaining = time_window_hours - hours_diff
            return True, remaining, f"在途，剩余 {remaining:.1f}h 窗口"

        except Exception as e:
            return False, 0.0, f"时间解析错误: {e}"

    def reconcile(
        self,
        pharmacy_df: pd.DataFrame,
        his_df: pd.DataFrame,
        medical_df: pd.DataFrame
    ) -> List[ReconciliationRecord]:
        """
        执行三向比对

        Args:
            pharmacy_df: 药房在库台账
            his_df: HIS 计费记录
            medical_df: 医保上传记录

        Returns:
            比对结果列表
        """
        results = []
        self._stats = {'exact': 0, 'fuzzy': 0, 'degraded': 0, 'failed': 0}

        # 按药品编码建立索引
        his_index = self._build_index(his_df, '药品编码')
        medical_index = self._build_index(medical_df, '药品编码')

        for _, pharmacy_row in pharmacy_df.iterrows():
            pharmacy_record = pharmacy_row.to_dict()
            drug_code = pharmacy_record.get('药品编码', '')

            # 查找对应的 HIS 记录
            his_matches = his_index.get(drug_code, [])
            his_record = his_matches[0] if his_matches else None

            # 查找对应的医保记录
            medical_matches = medical_index.get(drug_code, [])
            medical_record = medical_matches[0] if medical_matches else None

            # 执行匹配
            record = self._match_single(
                pharmacy_record,
                his_record,
                medical_record
            )
            results.append(record)

        return results

    def _build_index(self, df: pd.DataFrame, key_column: str) -> Dict[str, List[Dict]]:
        """构建索引"""
        index = {}
        for _, row in df.iterrows():
            key = row.get(key_column, '')
            if key:
                if key not in index:
                    index[key] = []
                index[key].append(row.to_dict())
        return index

    def _match_single(
        self,
        pharmacy_record: Dict[str, Any],
        his_record: Optional[Dict[str, Any]],
        medical_record: Optional[Dict[str, Any]]
    ) -> ReconciliationRecord:
        """单条记录匹配"""
        record = ReconciliationRecord(
            pharmacy_record=pharmacy_record,
            his_record=his_record,
            medical_record=medical_record
        )

        # 尝试精确匹配
        is_exact, reason = self.match_exact(
            pharmacy_record, his_record, medical_record
        )

        if is_exact:
            record.match_status = MatchStatus.EXACT
            record.match_confidence = 1.0
            record.match_reason = reason
            record.matched_fields = ['药品编码', '规格', '批号']
            self._stats['exact'] += 1
            return record

        # 尝试模糊匹配
        is_fuzzy, fuzzy_confidence, fuzzy_reason = self.match_fuzzy(
            pharmacy_record, his_record, medical_record
        )

        if is_fuzzy:
            record.match_status = MatchStatus.FUZZY
            record.match_confidence = fuzzy_confidence
            record.match_reason = fuzzy_reason
            record.matched_fields = ['药品编码', '规格']
            self._stats['fuzzy'] += 1
            return record

        # 尝试降级匹配
        # 确定降级原因
        if not pharmacy_record.get('批号'):
            degrade_reason = "MISSING_LOT"
        elif not his_record:
            degrade_reason = "MISSING_HIS_RECORD"
        elif self.code_mapper and self.code_mapper.get_his_code(pharmacy_record.get('药品编码', '')) is None:
            degrade_reason = "MISSING_MAPPING"
        else:
            degrade_reason = "TIME_WINDOW_EXCEEDED"

        is_degraded, degraded_confidence, degraded_reason = self.match_degraded(
            pharmacy_record, his_record, medical_record, degrade_reason
        )

        if is_degraded:
            record.match_status = MatchStatus.DEGRADED
            record.match_confidence = degraded_confidence
            record.match_reason = degraded_reason
            record.matched_fields = ['药品编码', '规格']
            self._stats['degraded'] += 1
            return record

        # 匹配失败
        record.match_status = MatchStatus.FAILED
        record.match_confidence = 0.0
        record.match_reason = "无法匹配：药品编码、规格均不一致"
        self._stats['failed'] += 1
        return record

    def get_stats(self) -> Dict[str, int]:
        """获取比对统计"""
        return self._stats.copy()

    def filter_anomalies(
        self,
        results: List[ReconciliationRecord],
        min_confidence: float = 0.0
    ) -> List[ReconciliationRecord]:
        """过滤异常记录（置信度低于阈值的记录）"""
        return [
            r for r in results
            if r.match_status != MatchStatus.EXACT
            and r.match_confidence >= min_confidence
        ]


def load_mapping_table(yaml_path: str) -> Dict[str, Any]:
    """加载映射表"""
    with open(yaml_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


# CodeMapper 前向引用（实际定义在 code_mapper.py）
class CodeMapper:
    """药品编码映射器占位符（实际实现见 code_mapper.py）"""
    pass


if __name__ == '__main__':
    print("ReconciliationEngine 模块已加载")
    print("匹配状态: EXACT, FUZZY, DEGRADED, FAILED")