"""
对账说明单生成器测试
验证 HTML 输出格式
"""

import pytest
from src.report_generator import ReportGenerator, ReconciliationSummary
from src.anomaly_classifier import AnomalyType, AnomalyResult, AnomalyRecord
from src.confidence_scorer import ScoredAnomaly, MatchStatus


@pytest.fixture
def sample_scored_anomalies():
    """创建测试用带分数异常列表"""
    records = [
        AnomalyRecord(
            pharmacy_code="P001",
            spec="10mg",
            lot_number="LOT2024001",
            pharmacy_stock=100,
            his_billing=0,
            medical_upload=0,
            confidence=0.9
        ),
        AnomalyRecord(
            pharmacy_code="P002",
            spec="20mg",
            lot_number="LOT2024002",
            pharmacy_stock=50,
            his_billing=80,
            medical_upload=75,
            confidence=0.8
        ),
    ]

    scored = []
    for record in records:
        anomaly_result = AnomalyResult(
            record=record,
            anomaly_type=AnomalyType.MISSING_BILLING if record.his_billing == 0 else AnomalyType.IN_TRANSIT,
            confidence=record.confidence,
            reason="测试异常"
        )
        scored_anomaly = ScoredAnomaly(
            pharmacy_code=record.pharmacy_code,
            spec=record.spec,
            lot_number=record.lot_number,
            pharmacy_stock=record.pharmacy_stock,
            his_billing=record.his_billing,
            medical_upload=record.medical_upload,
            match_status=MatchStatus.EXACT,
            match_confidence=1.0,
            anomaly_type=anomaly_result.anomaly_type,
            final_confidence=0.85,
            score_breakdown={"test": 1.0},
            score_reason="测试评分"
        )
        scored.append(scored_anomaly)

    return scored


@pytest.fixture
def report_generator():
    """创建报告生成器实例"""
    return ReportGenerator(template_dir="templates")


class TestReportGenerator:
    """报告生成器测试类"""

    def test_init(self):
        """测试初始化"""
        gen = ReportGenerator()
        assert gen is not None

    def test_generate_reconciliation_report_html(self, report_generator, sample_scored_anomalies):
        """测试生成 HTML 报告"""
        html = report_generator.generate_reconciliation_report(
            scored_anomalies=sample_scored_anomalies,
            output_format='html',
            date_range='2024-01-01 至 2024-01-31',
            operator='测试操作员'
        )

        assert html is not None
        assert '对账说明单' in html
        assert '测试操作员' in html
        assert '2024-01-01 至 2024-01-31' in html
        # 验证会签栏
        assert '药房管理员' in html
        assert '科主任' in html
        assert '医保办' in html

    def test_generate_reconciliation_report_to_file(self, report_generator, sample_scored_anomalies, tmp_path):
        """测试生成报告到文件"""
        output_file = tmp_path / "test_report.html"
        result = report_generator.generate_reconciliation_report(
            scored_anomalies=sample_scored_anomalies,
            output_format='html',
            output_path=str(output_file),
            date_range='2024-01',
            operator='测试员'
        )

        assert output_file.exists()
        content = output_file.read_text(encoding='utf-8')
        assert '对账说明单' in content
        assert '测试员' in content

    def test_generate_summary(self, report_generator, sample_scored_anomalies):
        """测试汇总信息生成"""
        summary = report_generator._generate_summary(
            scored_anomalies=sample_scored_anomalies,
            date_range='2024-01'
        )

        assert summary.total_records == 2
        assert summary.anomaly_count == 2
        assert summary.date_range == '2024-01'

    def test_prepare_template_data(self, report_generator, sample_scored_anomalies):
        """测试模板数据准备"""
        summary = report_generator._generate_summary(sample_scored_anomalies, '2024-01')
        data = report_generator._prepare_template_data(
            scored_anomalies=sample_scored_anomalies,
            summary=summary,
            operator='测试员'
        )

        assert data['title'] == '双通道药品对账说明单'
        assert data['operator'] == '测试员'
        assert len(data['anomaly_details']) == 2
        assert len(data['type_stats']) == 3

    def test_anomaly_details_content(self, report_generator, sample_scored_anomalies):
        """测试异常明细内容"""
        summary = report_generator._generate_summary(sample_scored_anomalies, '2024-01')
        data = report_generator._prepare_template_data(
            scored_anomalies=sample_scored_anomalies,
            summary=summary,
            operator='测试员'
        )

        # 检查第一条异常明细
        detail1 = data['anomaly_details'][0]
        assert detail1['pharmacy_code'] == 'P001'
        assert detail1['spec'] == '10mg'
        assert detail1['lot_number'] == 'LOT2024001'
        assert detail1['pharmacy_stock'] == 100

    def test_empty_anomalies(self, report_generator):
        """测试空异常列表"""
        html = report_generator.generate_reconciliation_report(
            scored_anomalies=[],
            output_format='html'
        )

        assert html is not None
        assert '对账说明单' in html
        # 汇总应为0
        assert '0' in html

    def test_inline_html_fallback(self):
        """测试内联 HTML 回退（当模板目录不存在时）"""
        import os
        original_exists = os.path.exists

        # 模拟模板目录不存在
        os.path.exists = lambda x: False

        try:
            gen = ReportGenerator(template_dir="nonexistent")
            scored = [
                ScoredAnomaly(
                    pharmacy_code="P001",
                    spec="10mg",
                    lot_number="LOT001",
                    pharmacy_stock=10,
                    his_billing=0,
                    medical_upload=0,
                    match_status=MatchStatus.EXACT,
                    match_confidence=1.0,
                    anomaly_type=AnomalyType.MISSING_BILLING,
                    final_confidence=0.9,
                    score_breakdown={},
                    score_reason="test"
                )
            ]
            html = gen.generate_reconciliation_report(scored, 'html')

            assert html is not None
            assert '对账说明单' in html
            assert '药房管理员' in html  # 会签栏
        finally:
            os.path.exists = original_exists


class TestReconciliationSummary:
    """对账汇总信息测试"""

    def test_summary_creation(self):
        """测试汇总对象创建"""
        summary = ReconciliationSummary(
            total_records=100,
            normal_count=80,
            anomaly_count=20,
            missing_billing_count=10,
            in_transit_count=5,
            stock_mismatch_count=5,
            avg_confidence=0.85,
            date_range='2024-01'
        )

        assert summary.total_records == 100
        assert summary.anomaly_count == 20
        assert summary.date_range == '2024-01'


if __name__ == '__main__':
    pytest.main([__file__, '-v'])