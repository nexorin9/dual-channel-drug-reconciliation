"""
测试报告图表功能
验证 Chart.js 图表数据生成
"""
import pytest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.report_generator import ReportGenerator, ReconciliationSummary
from src.anomaly_classifier import AnomalyType
from src.confidence_scorer import ScoredAnomaly


class MockAnomalyResult:
    """模拟异常结果"""
    def __init__(self, anomaly_type):
        self.anomaly_type = anomaly_type
        self.pharmacy_code = "TEST001"
        self.spec = "10mg"
        self.lot_number = "LOT2024001"
        self.pharmacy_stock = 100
        self.his_billing = 80
        self.medical_upload = 80
        self.display_type = "漏计费" if anomaly_type == AnomalyType.MISSING_BILLING else "在途"
        self.display_status = "精确匹配"
        self.final_confidence = 0.85
        self.score_reason = "精确匹配，置信度1.0"


def test_report_generator_template_data():
    """测试报告生成器的模板数据准备"""
    from src.confidence_scorer import MatchStatus

    generator = ReportGenerator()

    # 创建模拟异常列表 - display_type 和 display_status 是属性，不是构造参数
    scored_anomalies = [
        ScoredAnomaly(
            anomaly_type=AnomalyType.MISSING_BILLING,
            pharmacy_code="P001",
            spec="10mg",
            lot_number="L2024001",
            pharmacy_stock=100,
            his_billing=0,
            medical_upload=0,
            match_status=MatchStatus.EXACT,
            match_confidence=1.0,
            final_confidence=0.95,
            score_reason="测试"
        ),
        ScoredAnomaly(
            anomaly_type=AnomalyType.IN_TRANSIT,
            pharmacy_code="P002",
            spec="20mg",
            lot_number="L2024002",
            pharmacy_stock=50,
            his_billing=60,
            medical_upload=60,
            match_status=MatchStatus.FUZZY,
            match_confidence=0.8,
            final_confidence=0.75,
            score_reason="测试"
        ),
    ]

    # 生成汇总
    summary = generator._generate_summary(scored_anomalies, "2024-01")

    # 准备模板数据
    template_data = generator._prepare_template_data(scored_anomalies, summary, "测试操作员")

    # 验证趋势数据
    assert 'trend_months' in template_data
    assert 'trend_values' in template_data
    assert len(template_data['trend_months']) == 6
    assert len(template_data['trend_values']) == 6

    # 验证图表数据
    assert 'type_stats' in template_data
    type_stats = template_data['type_stats']

    # 找到漏计费统计
    missing_billing = next((s for s in type_stats if s['type'] == '漏计费'), None)
    assert missing_billing is not None
    assert missing_billing['count'] == 1

    # 找到在途统计
    in_transit = next((s for s in type_stats if s['type'] == '在途'), None)
    assert in_transit is not None
    assert in_transit['count'] == 1


def test_chart_data_generation():
    """测试图表数据生成"""
    from src.confidence_scorer import MatchStatus

    generator = ReportGenerator()

    scored_anomalies = [
        ScoredAnomaly(
            anomaly_type=AnomalyType.MISSING_BILLING,
            pharmacy_code="P001",
            spec="10mg",
            lot_number="L2024001",
            pharmacy_stock=100,
            his_billing=0,
            medical_upload=0,
            match_status=MatchStatus.EXACT,
            match_confidence=1.0,
            final_confidence=0.95,
            score_reason="测试"
        ),
    ]

    summary = generator._generate_summary(scored_anomalies, "2024-01")
    template_data = generator._prepare_template_data(scored_anomalies, summary, "测试")

    # 验证趋势数据包含6个月
    assert len(template_data['trend_months']) == 6
    assert len(template_data['trend_values']) == 6

    # 验证月份格式
    for month in template_data['trend_months']:
        assert len(month) == 7  # YYYY-MM 格式
        assert month.startswith("202")


if __name__ == '__main__':
    pytest.main([__file__, '-v'])