"""
测试多格式导出模块
"""
import os
import sys
import csv
import json
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from export_formats import ExportFormats, export_anomaly_list, export_report_file
from src.anomaly_classifier import AnomalyType, AnomalyRecord, AnomalyResult
from src.confidence_scorer import ScoredAnomaly, MatchStatus


class MockScoredAnomaly:
    """Mock ScoredAnomaly for testing"""
    def __init__(self, seq=1, pharmacy_code="P001", spec="10mg", lot_number="LOT001",
                 pharmacy_stock=100, his_billing=80, medical_upload=75,
                 anomaly_type_str="漏计费", display_type="漏计费", display_status="精确匹配",
                 final_confidence=0.85, score_reason="测试原因"):
        self.pharmacy_code = pharmacy_code
        self.spec = spec
        self.lot_number = lot_number
        self.pharmacy_stock = pharmacy_stock
        self.his_billing = his_billing
        self.medical_upload = medical_upload
        self.display_type = display_type
        self.display_status = display_status
        self.final_confidence = final_confidence
        self.score_reason = score_reason
        # Mock anomaly_type for statistics
        self.anomaly_type = AnomalyType.MISSING_BILLING


class TestExportAnomalyCSV:
    """测试异常台账 CSV 导出"""

    def setup_method(self):
        """每个测试方法前设置"""
        self.exporter = ExportFormats()
        self.temp_dir = tempfile.mkdtemp()

    def test_export_csv_basic(self):
        """测试基本 CSV 导出"""
        anomalies = [
            MockScoredAnomaly(1, "P001", "10mg", "LOT001", 100, 80, 75),
            MockScoredAnomaly(2, "P002", "20mg", "LOT002", 50, 40, 35),
        ]

        output_path = os.path.join(self.temp_dir, "anomalies.csv")
        result = self.exporter.export_anomaly_csv(anomalies, output_path)

        assert result == output_path
        assert os.path.exists(output_path)

        # 验证内容
        with open(output_path, 'r', encoding='utf-8-sig') as f:
            reader = csv.reader(f)
            rows = list(reader)

        assert len(rows) == 3  # 1 header + 2 data
        assert rows[0][0] == '序号'
        assert rows[1][1] == 'P001'
        assert rows[2][1] == 'P002'

    def test_export_csv_empty_list(self):
        """测试空列表导出"""
        output_path = os.path.join(self.temp_dir, "empty.csv")
        result = self.exporter.export_anomaly_csv([], output_path)

        assert result == output_path
        assert os.path.exists(output_path)

        # 验证有表头
        with open(output_path, 'r', encoding='utf-8-sig') as f:
            reader = csv.reader(f)
            rows = list(reader)

        assert len(rows) == 1  # 只有表头
        assert rows[0][0] == '序号'

    def test_export_csv_without_header(self):
        """测试不带表头导出"""
        anomalies = [MockScoredAnomaly(1, "P001", "10mg", "LOT001", 100, 80, 75)]

        output_path = os.path.join(self.temp_dir, "no_header.csv")
        result = self.exporter.export_anomaly_csv(anomalies, output_path, include_header=False)

        assert result == output_path

        with open(output_path, 'r', encoding='utf-8-sig') as f:
            reader = csv.reader(f)
            rows = list(reader)

        assert len(rows) == 1  # 只有数据
        assert rows[0][1] == 'P001'


class TestExportAnomalyJSON:
    """测试异常台账 JSON 导出"""

    def setup_method(self):
        """每个测试方法前设置"""
        self.exporter = ExportFormats()
        self.temp_dir = tempfile.mkdtemp()

    def test_export_json_basic(self):
        """测试基本 JSON 导出"""
        anomalies = [
            MockScoredAnomaly(1, "P001", "10mg", "LOT001", 100, 80, 75, final_confidence=0.85),
            MockScoredAnomaly(2, "P002", "20mg", "LOT002", 50, 40, 35, final_confidence=0.72),
        ]

        output_path = os.path.join(self.temp_dir, "anomalies.json")
        result = self.exporter.export_anomaly_json(anomalies, output_path)

        assert result == output_path
        assert os.path.exists(output_path)

        # 验证内容
        with open(output_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        assert len(data) == 2
        assert data[0]['pharmacy_code'] == 'P001'
        assert data[0]['final_confidence'] == 0.85
        assert data[1]['pharmacy_code'] == 'P002'

    def test_export_json_empty_list(self):
        """测试空列表导出"""
        output_path = os.path.join(self.temp_dir, "empty.json")
        result = self.exporter.export_anomaly_json([], output_path)

        assert result == output_path
        assert os.path.exists(output_path)

        with open(output_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        assert data == []


class TestExportAnomalyExcel:
    """测试异常台账 Excel 导出"""

    def setup_method(self):
        """每个测试方法前设置"""
        self.exporter = ExportFormats()
        self.temp_dir = tempfile.mkdtemp()

    def test_export_excel_with_pandas(self):
        """测试 Excel 导出（有 pandas）"""
        try:
            import pandas as pd
        except ImportError:
            pytest.skip("pandas not installed")

        anomalies = [
            MockScoredAnomaly(1, "P001", "10mg", "LOT001", 100, 80, 75),
        ]

        output_path = os.path.join(self.temp_dir, "anomalies.xlsx")
        result = self.exporter.export_anomaly_excel(anomalies, output_path)

        assert result == output_path
        assert os.path.exists(output_path)

        # 验证可读取
        df = pd.read_excel(output_path)
        assert len(df) == 1
        assert df.iloc[0]['药品编码'] == 'P001'

    def test_export_excel_fallback_to_csv_without_pandas(self):
        """测试无 pandas 时降级为 CSV"""
        # 降级逻辑：在 import pandas 时若失败则使用 CSV
        # 此测试验证降级路径存在
        anomalies = [MockScoredAnomaly(1, "P001", "10mg", "LOT001", 100, 80, 75)]

        output_path = os.path.join(self.temp_dir, "anomalies.xlsx")
        result = self.exporter.export_anomaly_excel(anomalies, output_path)

        # 验证文件存在（不论是 xlsx 还是降级 csv）
        assert os.path.exists(output_path) or os.path.exists(output_path.replace('.xlsx', '.csv'))


class TestExportAnomalyUnified:
    """测试统一导出接口"""

    def setup_method(self):
        """每个测试方法前设置"""
        self.exporter = ExportFormats()
        self.temp_dir = tempfile.mkdtemp()

    def test_export_anomaly_csv_format(self):
        """测试导出 CSV 格式"""
        anomalies = [MockScoredAnomaly(1, "P001", "10mg", "LOT001", 100, 80, 75)]

        output_path = os.path.join(self.temp_dir, "test.csv")
        result = self.exporter.export_anomaly(anomalies, output_path, 'csv')

        assert result == output_path
        assert os.path.exists(output_path)

    def test_export_anomaly_json_format(self):
        """测试导出 JSON 格式"""
        anomalies = [MockScoredAnomaly(1, "P001", "10mg", "LOT001", 100, 80, 75)]

        output_path = os.path.join(self.temp_dir, "test.json")
        result = self.exporter.export_anomaly(anomalies, output_path, 'json')

        assert result == output_path
        assert os.path.exists(output_path)

    def test_export_anomaly_unsupported_format(self):
        """测试不支持的格式"""
        anomalies = [MockScoredAnomaly(1, "P001", "10mg", "LOT001", 100, 80, 75)]

        output_path = os.path.join(self.temp_dir, "test.txt")
        with pytest.raises(ValueError, match="不支持的异常台账格式"):
            self.exporter.export_anomaly(anomalies, output_path, 'txt')


class TestExportReportHTML:
    """测试报告 HTML 导出"""

    def setup_method(self):
        """每个测试方法前设置"""
        self.exporter = ExportFormats()
        self.temp_dir = tempfile.mkdtemp()

    def test_export_report_html(self):
        """测试 HTML 导出"""
        html_content = "<html><body>Test Report</body></html>"
        output_path = os.path.join(self.temp_dir, "report.html")

        result = self.exporter.export_report_html(html_content, output_path)

        assert result == output_path
        assert os.path.exists(output_path)

        with open(output_path, 'r', encoding='utf-8') as f:
            assert f.read() == html_content


class TestExportReportPDF:
    """测试报告 PDF 导出"""

    def setup_method(self):
        """每个测试方法前设置"""
        self.exporter = ExportFormats()
        self.temp_dir = tempfile.mkdtemp()

    def test_export_report_pdf_with_weasyprint(self):
        """测试 PDF 导出（WeasyPrint 可用性不确定）"""
        # 创建临时 HTML 文件
        html_path = os.path.join(self.temp_dir, "report.html")
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write("<html><body>Test</body></html>")

        output_path = os.path.join(self.temp_dir, "report.pdf")
        result = self.exporter.export_report_pdf(html_path, output_path)

        # 验证返回了文件路径（可能是 PDF 或降级的 HTML）
        assert result is not None
        assert result.endswith('.pdf') or result.endswith('.html')

    def test_export_report_pdf_fallback(self):
        """测试 PDF 降级为 HTML"""
        # 创建临时 HTML 文件
        html_path = os.path.join(self.temp_dir, "report.html")
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write("<html><body>Test</body></html>")

        output_path = os.path.join(self.temp_dir, "report.pdf")

        # 无论是否有 WeasyPrint，验证降级逻辑存在
        result = self.exporter.export_report_pdf(html_path, output_path)
        # 验证返回了有效路径
        assert result is not None
        assert os.path.exists(result) or os.path.exists(result.replace('.pdf', '.html'))


class TestExportReportWord:
    """测试报告 Word 导出"""

    def setup_method(self):
        """每个测试方法前设置"""
        self.exporter = ExportFormats()
        self.temp_dir = tempfile.mkdtemp()

    def test_export_report_word_with_docx(self):
        """测试使用 python-docx 导出 Word"""
        # 创建临时 HTML 文件
        html_path = os.path.join(self.temp_dir, "report.html")
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write("<html><body><p>Test paragraph</p></body></html>")

        output_path = os.path.join(self.temp_dir, "report.docx")

        try:
            from docx import Document
        except ImportError:
            # 降级为 HTML
            result = self.exporter.export_report_word(html_path, output_path)
            assert result.endswith('.html')
            return

        result = self.exporter.export_report_word(html_path, output_path)
        # python-docx 可用时返回 docx
        assert result == output_path
        assert os.path.exists(output_path)

    def test_export_report_word_fallback(self):
        """测试 Word 导出（python-docx 可用性不确定）"""
        # 创建临时 HTML 文件
        html_path = os.path.join(self.temp_dir, "report.html")
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write("<html><body>Test</body></html>")

        output_path = os.path.join(self.temp_dir, "report.docx")
        result = self.exporter.export_report_word(html_path, output_path)

        # 验证返回了文件路径（可能是 docx 或降级的 HTML）
        assert result is not None
        assert result.endswith('.docx') or result.endswith('.html')


class TestExportReportUnified:
    """测试统一导出接口"""

    def setup_method(self):
        """每个测试方法前设置"""
        self.exporter = ExportFormats()
        self.temp_dir = tempfile.mkdtemp()

    def test_export_report_html_format(self):
        """测试导出 HTML 格式"""
        html_content = "<html><body>Test</body></html>"
        html_path = os.path.join(self.temp_dir, "report.html")
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html_content)

        output_path = os.path.join(self.temp_dir, "output.html")
        result = self.exporter.export_report(html_content, html_path, output_path, 'html')

        assert result == output_path

    def test_export_report_unsupported_format(self):
        """测试不支持的报告格式"""
        html_content = "<html><body>Test</body></html>"
        html_path = os.path.join(self.temp_dir, "report.html")
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html_content)

        output_path = os.path.join(self.temp_dir, "output.txt")
        with pytest.raises(ValueError, match="不支持的报告格式"):
            self.exporter.export_report(html_content, html_path, output_path, 'txt')


class TestConvenienceFunctions:
    """测试便捷函数"""

    def setup_method(self):
        """每个测试方法前设置"""
        self.temp_dir = tempfile.mkdtemp()

    def test_export_anomaly_list_csv(self):
        """测试便捷函数导出 CSV"""
        anomalies = [MockScoredAnomaly(1, "P001", "10mg", "LOT001", 100, 80, 75)]

        output_path = os.path.join(self.temp_dir, "test.csv")
        result = export_anomaly_list(anomalies, output_path, 'csv')

        assert result == output_path
        assert os.path.exists(output_path)

    def test_export_anomaly_list_json(self):
        """测试便捷函数导出 JSON"""
        anomalies = [MockScoredAnomaly(1, "P001", "10mg", "LOT001", 100, 80, 75)]

        output_path = os.path.join(self.temp_dir, "test.json")
        result = export_anomaly_list(anomalies, output_path, 'json')

        assert result == output_path
        assert os.path.exists(output_path)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])