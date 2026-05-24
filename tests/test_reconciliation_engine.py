"""
三向比对规则引擎单元测试
覆盖精确匹配/模糊匹配/降级匹配场景
"""

import pytest
import pandas as pd
from src.reconciliation_engine import (
    ReconciliationEngine,
    ReconciliationRecord,
    MatchStatus,
    load_mapping_table
)


class TestReconciliationEngine:
    """ReconciliationEngine 单元测试"""

    @pytest.fixture
    def pharmacy_df(self):
        """药房在库台账样例"""
        return pd.DataFrame([
            {'药品编码': 'P001', '规格': '10mg*14片', '批号': '批号A001', '在库数量': 100, '有效期内': '2026-12-31'},
            {'药品编码': 'P002', '规格': '20mg*10片', '批号': '批号A002', '在库数量': 50, '有效期内': '2026-11-30'},
            {'药品编码': 'P003', '规格': '50mg*10片', '批号': '批号A003', '在库数量': 200, '有效期内': '2026-10-15'},
            {'药品编码': 'P004', '规格': '30mg*10片', '批号': '', '在库数量': 150, '有效期内': '2026-09-01'},  # 无批号
        ])

    @pytest.fixture
    def his_df(self):
        """HIS 计费记录样例"""
        return pd.DataFrame([
            {'药品编码': 'P001', '规格': '10mg*14片', '批号': '批号A001', '计费时间': '2026-05-20', '计费数量': 10, '患者ID': '患者001'},
            {'药品编码': 'P002', '规格': '20mg*10片', '批号': '批号A002-B', '计费时间': '2026-05-21', '计费数量': 5, '患者ID': '患者002'},  # 批号不一致
            {'药品编码': 'P005', '规格': '40mg*10片', '批号': '批号A005', '计费时间': '2026-05-22', '计费数量': 20, '患者ID': '患者003'},  # 无对应药房记录
        ])

    @pytest.fixture
    def medical_df(self):
        """医保上传记录样例"""
        return pd.DataFrame([
            {'药品编码': 'P001', '规格': '10mg*14片', '批号': '批号A001', '上传时间': '2026-05-20', '上传数量': 10, '医保支付金额': 80.00},
            {'药品编码': 'P002', '规格': '20mg*10片', '批号': '批号A002', '上传时间': '2026-05-21', '上传数量': 5, '医保支付金额': 120.00},
        ])

    @pytest.fixture
    def engine(self):
        """比对引擎实例"""
        return ReconciliationEngine(time_window_hours=24)

    def test_exact_match(self, engine):
        """测试：精确匹配（药品编码+规格+批号完全一致）"""
        pharmacy_record = {'药品编码': 'P001', '规格': '10mg*14片', '批号': '批号A001', '在库数量': 100}
        his_record = {'药品编码': 'P001', '规格': '10mg*14片', '批号': '批号A001', '计费数量': 10}
        medical_record = {'药品编码': 'P001', '规格': '10mg*14片', '批号': '批号A001', '上传数量': 10}

        is_exact, reason = engine.match_exact(pharmacy_record, his_record, medical_record)

        assert is_exact is True
        assert '精确匹配' in reason

    def test_fuzzy_match_different_lot(self, engine):
        """测试：模糊匹配（批号不一致但规格相同）"""
        pharmacy_record = {'药品编码': 'P002', '规格': '20mg*10片', '批号': '批号A002', '在库数量': 50}
        his_record = {'药品编码': 'P002', '规格': '20mg*10片', '批号': '批号A002-B', '计费数量': 5}

        is_fuzzy, confidence, reason = engine.match_fuzzy(pharmacy_record, his_record, None)

        assert is_fuzzy is True
        assert confidence == 0.8
        assert '批号不一致' in reason

    def test_degraded_match_missing_lot(self, engine):
        """测试：降级匹配（批号缺失）"""
        pharmacy_record = {'药品编码': 'P004', '规格': '30mg*10片', '批号': '', '在库数量': 150}
        his_record = {'药品编码': 'P004', '规格': '30mg*10片', '批号': '批号A004', '计费数量': 20}

        is_degraded, confidence, reason = engine.match_degraded(
            pharmacy_record, his_record, None, "MISSING_LOT"
        )

        assert is_degraded is True
        assert confidence == 0.7
        assert 'MISSING_LOT' in reason

    def test_match_failure_code_mismatch(self, engine):
        """测试：匹配失败（药品编码不一致）"""
        pharmacy_record = {'药品编码': 'P001', '规格': '10mg*14片', '批号': '批号A001'}
        his_record = {'药品编码': 'P999', '规格': '10mg*14片', '批号': '批号A001'}  # 编码不一致

        is_exact, reason = engine.match_exact(pharmacy_record, his_record, None)

        assert is_exact is False

    def test_in_transit_within_window(self, engine):
        """测试：在途判定（时间窗口内）"""
        his_record = {'药品编码': 'P001', '计费时间': '2026-05-25 10:00:00', '计费数量': 10}
        pharmacy_record = {'药品编码': 'P001', '在库数量': 100}

        # 假设当前时间是 2026-05-25 12:00:00（2小时后）
        from unittest.mock import patch
        from datetime import datetime

        with patch('pandas.Timestamp.now') as mock_now:
            mock_now.return_value = pd.Timestamp('2026-05-25 12:00:00')

            is_transit, remaining, reason = engine.is_in_transit(
                his_record, pharmacy_record, time_window_hours=24
            )

            assert is_transit is True
            assert remaining > 0

    def test_in_transit_exceeded_window(self, engine):
        """测试：在途判定（超出时间窗口）"""
        his_record = {'药品编码': 'P001', '计费时间': '2026-05-20 10:00:00', '计费数量': 10}
        pharmacy_record = {'药品编码': 'P001', '在库数量': 100}

        from unittest.mock import patch

        with patch('pandas.Timestamp.now') as mock_now:
            mock_now.return_value = pd.Timestamp('2026-05-26 12:00:00')  # 超过24小时

            is_transit, remaining, reason = engine.is_in_transit(
                his_record, pharmacy_record, time_window_hours=24
            )

            assert is_transit is False
            assert '超时' in reason

    def test_reconcile_full_pipeline(self, engine, pharmacy_df, his_df, medical_df):
        """测试：三向比对完整流程"""
        results = engine.reconcile(pharmacy_df, his_df, medical_df)

        assert len(results) == len(pharmacy_df)
        stats = engine.get_stats()
        assert stats['exact'] + stats['fuzzy'] + stats['degraded'] + stats['failed'] == len(pharmacy_df)

    def test_filter_anomalies(self, engine, pharmacy_df, his_df, medical_df):
        """测试：过滤异常记录"""
        results = engine.reconcile(pharmacy_df, his_df, medical_df)
        anomalies = engine.filter_anomalies(results, min_confidence=0.0)

        # 非精确匹配的记录应被识别为异常
        for record in anomalies:
            assert record.match_status != MatchStatus.EXACT

    def test_missing_his_record(self, engine):
        """测试：缺少 HIS 记录"""
        pharmacy_record = {'药品编码': 'P003', '规格': '50mg*10片', '批号': '批号A003', '在库数量': 200}

        record = engine._match_single(pharmacy_record, None, None)

        assert record.match_status == MatchStatus.FAILED
        assert record.match_confidence == 0.0

    def test_missing_medical_record(self, engine):
        """测试：缺少医保记录（HIS 有，医保无）"""
        pharmacy_record = {'药品编码': 'P002', '规格': '20mg*10片', '批号': '批号A002', '在库数量': 50}
        his_record = {'药品编码': 'P002', '规格': '20mg*10片', '批号': '批号A002', '计费数量': 5}

        is_exact, reason = engine.match_exact(pharmacy_record, his_record, None)

        # 缺少医保记录，不算精确匹配
        assert is_exact is False


class TestReconciliationRecord:
    """ReconciliationRecord 数据类测试"""

    def test_record_creation(self):
        """测试：记录创建"""
        record = ReconciliationRecord(
            pharmacy_record={'药品编码': 'P001'},
            his_record={'药品编码': 'P001'},
            medical_record={'药品编码': 'P001'},
            match_status=MatchStatus.EXACT,
            match_confidence=1.0,
            match_reason="精确匹配"
        )

        assert record.match_status == MatchStatus.EXACT
        assert record.match_confidence == 1.0
        assert record.matched_fields == []

    def test_record_default_values(self):
        """测试：记录默认值"""
        record = ReconciliationRecord(
            pharmacy_record={'药品编码': 'P001'},
            his_record=None,
            medical_record=None
        )

        assert record.match_status == MatchStatus.FAILED
        assert record.match_confidence == 0.0
        assert record.his_record is None


class TestMatchStatus:
    """MatchStatus 枚举测试"""

    def test_match_status_values(self):
        """测试：枚举值"""
        assert MatchStatus.EXACT.value == "EXACT"
        assert MatchStatus.FUZZY.value == "FUZZY"
        assert MatchStatus.DEGRADED.value == "DEGRADED"
        assert MatchStatus.FAILED.value == "FAILED"


if __name__ == '__main__':
    pytest.main([__file__, '-v'])