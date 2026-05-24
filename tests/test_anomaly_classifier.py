"""
异常分类器单元测试
"""

import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from anomaly_classifier import (
    AnomalyClassifier,
    AnomalyRecord,
    AnomalyResult,
    AnomalyType
)


class TestAnomalyClassifier:
    """异常分类器测试类"""

    def setup_method(self):
        """每个测试方法执行前的初始化"""
        self.classifier = AnomalyClassifier()

    def test_missing_billing_classification(self):
        """测试漏计费分类：药房有库存但 HIS 无计费"""
        record = AnomalyRecord(
            pharmacy_code="P001",
            spec="10mg",
            lot_number="LOT2024001",
            pharmacy_stock=100,
            his_billing=0,
            medical_upload=0
        )
        result = self.classifier.classify_anomaly(record)

        assert result.anomaly_type == AnomalyType.MISSING_BILLING
        assert result.confidence > 0.8
        assert "漏计费" in result.reason or "无计费" in result.reason

    def test_in_transit_classification(self):
        """测试在途分类：HIS 计费数量大于药房在库量"""
        record = AnomalyRecord(
            pharmacy_code="P002",
            spec="20mg",
            lot_number="LOT2024002",
            pharmacy_stock=50,
            his_billing=80,
            medical_upload=50
        )
        result = self.classifier.classify_anomaly(record)

        assert result.anomaly_type == AnomalyType.IN_TRANSIT
        assert result.confidence > 0.7

    def test_stock_mismatch_classification(self):
        """测试在库差异分类：数量差异超过阈值"""
        record = AnomalyRecord(
            pharmacy_code="P003",
            spec="5mg",
            lot_number="LOT2024003",
            pharmacy_stock=100,
            his_billing=80,
            medical_upload=80
        )
        result = self.classifier.classify_anomaly(record)

        # 差异比例 = 20/100 = 20%，超过默认阈值 5%
        assert result.anomaly_type == AnomalyType.STOCK_MISMATCH
        assert result.confidence > 0.6

    def test_normal_classification(self):
        """测试正常分类：数量匹配"""
        record = AnomalyRecord(
            pharmacy_code="P004",
            spec="15mg",
            lot_number="LOT2024004",
            pharmacy_stock=100,
            his_billing=100,
            medical_upload=100
        )
        result = self.classifier.classify_anomaly(record)

        assert result.anomaly_type == AnomalyType.NORMAL
        assert result.confidence == 1.0

    def test_normal_within_threshold(self):
        """测试正常分类：差异在阈值内"""
        record = AnomalyRecord(
            pharmacy_code="P005",
            spec="10mg",
            lot_number="LOT2024005",
            pharmacy_stock=100,
            his_billing=99,  # 差异 1%，在 5% 阈值内
            medical_upload=99
        )
        result = self.classifier.classify_anomaly(record)
        assert result.anomaly_type == AnomalyType.NORMAL

        # 差异在阈值内，应该判定为正常
        assert result.anomaly_type == AnomalyType.NORMAL

    def test_batch_classification(self):
        """测试批量分类"""
        records = [
            AnomalyRecord("P001", "10mg", "LOT1", 100, 0, 0),
            AnomalyRecord("P002", "20mg", "LOT2", 50, 80, 50),
            AnomalyRecord("P003", "5mg", "LOT3", 100, 100, 100),
        ]
        results = self.classifier.classify_batch(records)

        assert len(results) == 3
        assert results[0].anomaly_type == AnomalyType.MISSING_BILLING
        assert results[1].anomaly_type == AnomalyType.IN_TRANSIT
        assert results[2].anomaly_type == AnomalyType.NORMAL

    def test_filter_by_type(self):
        """测试按类型过滤"""
        records = [
            AnomalyRecord("P001", "10mg", "LOT1", 100, 0, 0),
            AnomalyRecord("P002", "20mg", "LOT2", 50, 80, 50),
            AnomalyRecord("P003", "5mg", "LOT3", 100, 0, 0),
        ]
        results = self.classifier.classify_batch(records)

        missing_billing_results = self.classifier.filter_by_type(results, AnomalyType.MISSING_BILLING)
        assert len(missing_billing_results) == 2

    def test_get_statistics(self):
        """测试统计信息"""
        records = [
            AnomalyRecord("P001", "10mg", "LOT1", 100, 0, 0),
            AnomalyRecord("P002", "20mg", "LOT2", 50, 80, 50),
            AnomalyRecord("P003", "5mg", "LOT3", 100, 100, 100),
        ]
        results = self.classifier.classify_batch(records)
        stats = self.classifier.get_statistics(results)

        assert stats["total"] == 3
        assert stats["missing_billing"] == 1
        assert stats["in_transit"] == 1
        assert stats["normal"] == 1
        assert stats["stock_mismatch"] == 0

    def test_custom_config(self):
        """测试自定义配置"""
        config = {
            "time_window_hours": 48,
            "stock_diff_threshold": 0.1  # 10% 阈值
        }
        classifier = AnomalyClassifier(config)

        assert classifier.time_window_hours == 48
        assert classifier.stock_diff_threshold == 0.1

    def test_high_confidence_missing_billing(self):
        """测试高库存漏计费置信度"""
        record = AnomalyRecord(
            pharmacy_code="P001",
            spec="10mg",
            lot_number="LOT2024001",
            pharmacy_stock=150,  # 高库存
            his_billing=0,
            medical_upload=0
        )
        result = self.classifier.classify_anomaly(record)

        assert result.anomaly_type == AnomalyType.MISSING_BILLING
        assert result.confidence > 0.85  # 高库存应该有更高置信度

    def test_low_stock_zero_billing(self):
        """测试药房库存为0的无计费情况"""
        record = AnomalyRecord(
            pharmacy_code="P001",
            spec="10mg",
            lot_number="LOT2024001",
            pharmacy_stock=0,
            his_billing=0,
            medical_upload=0
        )
        result = self.classifier.classify_anomaly(record)

        # 库存为0且无计费，不是漏计费，是正常（可能已用完）
        assert result.anomaly_type == AnomalyType.NORMAL


if __name__ == "__main__":
    pytest.main([__file__, "-v"])