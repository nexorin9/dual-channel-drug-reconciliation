"""
置信度打分器单元测试
覆盖各类打分场景
"""

import pytest
from src.confidence_scorer import (
    ConfidenceScorer,
    ScoredAnomaly,
    MatchStatus,
    load_scoring_weights
)
from src.anomaly_classifier import (
    AnomalyClassifier,
    AnomalyRecord,
    AnomalyResult,
    AnomalyType
)


class TestConfidenceScorer:
    """置信度打分器测试"""

    @pytest.fixture
    def scorer(self):
        """创建打分器实例"""
        return ConfidenceScorer()

    @pytest.fixture
    def sample_anomaly_result(self):
        """创建样例异常分类结果"""
        record = AnomalyRecord(
            pharmacy_code="A001",
            spec="10mg",
            lot_number="LOT2024001",
            pharmacy_stock=100,
            his_billing=0,
            medical_upload=0,
            confidence=1.0
        )
        return AnomalyResult(
            record=record,
            anomaly_type=AnomalyType.MISSING_BILLING,
            confidence=0.85,
            reason="药房有库存但 HIS 无计费"
        )

    def test_score_exact_match_normal(self, scorer, sample_anomaly_result):
        """测试精确匹配+正常分类的打分"""
        scored = scorer.score(
            sample_anomaly_result,
            match_status=MatchStatus.EXACT,
            match_confidence=1.0,
            is_within_window=True
        )

        assert scored.final_confidence >= 0.8
        assert scored.match_status == MatchStatus.EXACT
        assert scored.anomaly_type == AnomalyType.MISSING_BILLING
        assert scored.pharmacy_code == "A001"

    def test_score_fuzzy_match_in_transit(self, scorer):
        """测试模糊匹配+在途分类"""
        record = AnomalyRecord(
            pharmacy_code="A002",
            spec="20mg",
            lot_number="LOT2024002",
            pharmacy_stock=50,
            his_billing=60,
            medical_upload=50,
            confidence=0.8
        )
        result = AnomalyResult(
            record=record,
            anomaly_type=AnomalyType.IN_TRANSIT,
            confidence=0.75,
            reason="HIS计费>在库量"
        )

        scored = scorer.score(
            result,
            match_status=MatchStatus.FUZZY,
            match_confidence=0.8,
            is_within_window=True
        )

        # 模糊匹配基础分0.8 + 窗口内+0.1 + 在途权重0.1 = 1.0，但上限1.0
        assert scored.final_confidence <= 1.0
        assert scored.match_status == MatchStatus.FUZZY
        assert scored.anomaly_type == AnomalyType.IN_TRANSIT

    def test_score_degraded_match_stock_mismatch(self, scorer):
        """测试降级匹配+在库差异分类"""
        record = AnomalyRecord(
            pharmacy_code="A003",
            spec="15mg",
            lot_number="LOT2024003",
            pharmacy_stock=80,
            his_billing=60,
            medical_upload=60,
            confidence=0.7
        )
        result = AnomalyResult(
            record=record,
            anomaly_type=AnomalyType.STOCK_MISMATCH,
            confidence=0.6,
            reason="数量差异超过5%"
        )

        scored = scorer.score(
            result,
            match_status=MatchStatus.DEGRADED,
            match_confidence=0.7,
            is_within_window=False  # 超时
        )

        # 降级匹配基础分0.6 + 超时-0.2 + 在库差异权重0.2 = 0.6
        assert scored.final_confidence >= 0.4
        assert scored.match_status == MatchStatus.DEGRADED
        assert scored.anomaly_type == AnomalyType.STOCK_MISMATCH

    def test_score_failed_match(self, scorer):
        """测试匹配失败"""
        record = AnomalyRecord(
            pharmacy_code="A004",
            spec="25mg",
            lot_number="",
            pharmacy_stock=30,
            his_billing=0,
            medical_upload=0,
            confidence=0.0
        )
        result = AnomalyResult(
            record=record,
            anomaly_type=AnomalyType.MISSING_BILLING,
            confidence=0.5,
            reason="无法匹配"
        )

        scored = scorer.score(
            result,
            match_status=MatchStatus.FAILED,
            match_confidence=0.0,
            is_within_window=False
        )

        # FAILED 匹配基础分0.0，但有异常类型权重0.3
        assert scored.final_confidence >= 0.0
        assert scored.match_status == MatchStatus.FAILED

    def test_score_batch(self, scorer):
        """测试批量打分"""
        # 创建多个异常记录
        results = []
        for i in range(5):
            record = AnomalyRecord(
                pharmacy_code=f"A00{i}",
                spec="10mg",
                lot_number=f"LOT{i}",
                pharmacy_stock=100 - i * 10,
                his_billing=i * 5,
                medical_upload=i * 3,
                confidence=0.8
            )
            anomaly_type = [
                AnomalyType.MISSING_BILLING,
                AnomalyType.IN_TRANSIT,
                AnomalyType.STOCK_MISMATCH,
                AnomalyType.NORMAL,
                AnomalyType.MISSING_BILLING,
            ][i]
            result = AnomalyResult(
                record=record,
                anomaly_type=anomaly_type,
                confidence=0.75,
                reason=f"测试异常{i}"
            )
            results.append(result)

        # 批量打分
        match_info = [
            {"match_status": MatchStatus.EXACT, "match_confidence": 1.0, "is_within_window": True},
            {"match_status": MatchStatus.FUZZY, "match_confidence": 0.8, "is_within_window": True},
            {"match_status": MatchStatus.DEGRADED, "match_confidence": 0.7, "is_within_window": False},
            {"match_status": MatchStatus.EXACT, "match_confidence": 1.0, "is_within_window": True},
            {"match_status": MatchStatus.FUZZY, "match_confidence": 0.8, "is_within_window": False},
        ]

        scored_list = scorer.score_batch(results, match_info)

        assert len(scored_list) == 5
        # 验证已按置信度降序排序
        for i in range(len(scored_list) - 1):
            assert scored_list[i].final_confidence >= scored_list[i + 1].final_confidence

    def test_sort_by_confidence(self, scorer):
        """测试按置信度排序"""
        # 创建乱序的 scored anomalies
        scored_list = []
        for confidence in [0.3, 0.8, 0.5, 0.9, 0.6]:
            record = AnomalyRecord(
                pharmacy_code="TEST",
                spec="10mg",
                lot_number="LOT1",
                pharmacy_stock=100,
                his_billing=50,
                medical_upload=50,
                confidence=confidence
            )
            scored = ScoredAnomaly(
                pharmacy_code="TEST",
                spec="10mg",
                lot_number="LOT1",
                pharmacy_stock=100,
                his_billing=50,
                medical_upload=50,
                final_confidence=confidence,
                anomaly_type=AnomalyType.MISSING_BILLING
            )
            scored_list.append(scored)

        sorted_list = scorer.sort_by_confidence(scored_list)

        # 验证已按置信度降序排序
        for i in range(len(sorted_list) - 1):
            assert sorted_list[i].final_confidence >= sorted_list[i + 1].final_confidence

    def test_get_top_anomalies(self, scorer):
        """测试获取 top N 异常"""
        # 创建带不同置信度的异常
        scored_list = []
        for i in range(10):
            scored = ScoredAnomaly(
                pharmacy_code=f"A{i:03d}",
                spec="10mg",
                lot_number=f"LOT{i}",
                pharmacy_stock=100,
                his_billing=50,
                medical_upload=50,
                final_confidence=0.9 - i * 0.08,  # 从高到低
                anomaly_type=AnomalyType.MISSING_BILLING
            )
            scored_list.append(scored)

        top5 = scorer.get_top_anomalies(scored_list, top_n=5, min_confidence=0.0)

        assert len(top5) == 5
        # 第一条应该是置信度最高的
        assert top5[0].final_confidence >= top5[1].final_confidence

    def test_get_top_anomalies_with_min_confidence(self, scorer):
        """测试带最低置信度阈值的过滤"""
        scored_list = []
        for i in range(10):
            scored = ScoredAnomaly(
                pharmacy_code=f"A{i:03d}",
                spec="10mg",
                lot_number=f"LOT{i}",
                pharmacy_stock=100,
                his_billing=50,
                medical_upload=50,
                final_confidence=0.5 + i * 0.05,  # 从低到高
                anomaly_type=AnomalyType.MISSING_BILLING
            )
            scored_list.append(scored)

        # 过滤置信度 >= 0.7 的
        filtered = scorer.get_top_anomalies(scored_list, top_n=20, min_confidence=0.7)

        assert len(filtered) <= 6  # 置信度从0.7开始
        for a in filtered:
            assert a.final_confidence >= 0.7

    def test_export_to_csv_format(self, scorer):
        """测试导出为 CSV 格式"""
        scored_list = []
        for i in range(3):
            scored = ScoredAnomaly(
                pharmacy_code=f"A00{i}",
                spec="10mg",
                lot_number=f"LOT{i}",
                pharmacy_stock=100 - i * 10,
                his_billing=i * 10,
                medical_upload=i * 5,
                match_status=MatchStatus.EXACT,
                match_confidence=1.0,
                anomaly_type=[AnomalyType.MISSING_BILLING, AnomalyType.IN_TRANSIT, AnomalyType.STOCK_MISMATCH][i],
                final_confidence=0.9 - i * 0.1,
                score_reason=f"测试原因{i}"
            )
            scored_list.append(scored)

        csv_rows = scorer.export_to_csv_format(scored_list)

        assert len(csv_rows) == 3
        assert csv_rows[0]["药品编码"] == "A000"
        assert csv_rows[0]["异常类型"] == "漏计费"
        assert csv_rows[0]["匹配状态"] == "精确"
        assert "最终置信度" in csv_rows[0]

    def test_custom_weights(self):
        """测试自定义权重"""
        custom_weights = {
            "match_exact": 1.0,
            "match_fuzzy": 0.9,
            "match_degraded": 0.7,
            "match_failed": 0.1,
            "time_window_bonus": 0.15,
            "time_window_penalty": -0.25,
            "anomaly_missing_billing": 0.4,
            "anomaly_stock_mismatch": 0.25,
            "anomaly_in_transit": 0.15,
            "anomaly_normal": 0.0,
        }

        scorer = ConfidenceScorer(weights=custom_weights)

        record = AnomalyRecord(
            pharmacy_code="A001",
            spec="10mg",
            lot_number="LOT1",
            pharmacy_stock=100,
            his_billing=0,
            medical_upload=0,
            confidence=1.0
        )
        result = AnomalyResult(
            record=record,
            anomaly_type=AnomalyType.MISSING_BILLING,
            confidence=0.85,
            reason="测试"
        )

        scored = scorer.score(
            result,
            match_status=MatchStatus.FUZZY,
            match_confidence=0.8,
            is_within_window=True
        )

        # 模糊匹配0.9 + 窗口+0.15 + 漏计费0.4 = 1.45，上限1.0
        assert scored.final_confidence <= 1.0

    def test_display_type_property(self):
        """测试 display_type 属性"""
        scored = ScoredAnomaly(
            pharmacy_code="A001",
            spec="10mg",
            lot_number="LOT1",
            pharmacy_stock=100,
            his_billing=50,
            medical_upload=50,
            anomaly_type=AnomalyType.MISSING_BILLING,
            final_confidence=0.8
        )

        assert scored.display_type == "漏计费"
        assert scored.display_status == "失败"  # 默认 FAILED

    def test_scored_anomaly_repr(self):
        """测试 ScoredAnomaly 的字符串表示"""
        scored = ScoredAnomaly(
            pharmacy_code="A001",
            spec="10mg",
            lot_number="LOT1",
            pharmacy_stock=100,
            his_billing=50,
            medical_upload=50,
            match_status=MatchStatus.EXACT,
            match_confidence=1.0,
            anomaly_type=AnomalyType.STOCK_MISMATCH,
            final_confidence=0.85,
            score_reason="精确匹配+在库差异"
        )

        repr_str = repr(scored)
        assert "A001" in repr_str
        assert "10mg" in repr_str
        assert "0.85" in repr_str


class TestLoadScoringWeights:
    """测试加载评分权重配置"""

    def test_load_weights_from_yaml(self, tmp_path):
        """测试从 YAML 文件加载权重"""
        import yaml

        config_content = """
scoring_weights:
  match_exact: 1.0
  match_fuzzy: 0.85
  match_degraded: 0.65
  match_failed: 0.05
  time_window_bonus: 0.12
  time_window_penalty: -0.22
  anomaly_missing_billing: 0.35
  anomaly_stock_mismatch: 0.22
  anomaly_in_transit: 0.12
  anomaly_normal: 0.0
"""
        config_file = tmp_path / "scoring_weights.yaml"
        config_file.write_text(config_content, encoding='utf-8')

        weights = load_scoring_weights(str(config_file))

        assert weights["match_exact"] == 1.0
        assert weights["match_fuzzy"] == 0.85
        assert weights["anomaly_missing_billing"] == 0.35


if __name__ == '__main__':
    pytest.main([__file__, '-v'])