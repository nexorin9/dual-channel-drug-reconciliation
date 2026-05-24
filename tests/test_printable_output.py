"""
可打印格式输出模块测试
"""

import os
import pytest
import tempfile
from pathlib import Path

from src.printable_output import PrintableOutput, generate_printable_report


class TestPrintableOutput:
    """PrintableOutput 类测试"""

    @pytest.fixture
    def sample_html(self):
        """创建示例 HTML 报告"""
        return """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <title>对账说明单</title>
    <style>
        body { font-family: "SimSun", serif; }
        .header { background: #f5f5f5; padding: 10px; }
        table { width: 100%; border-collapse: collapse; }
        th, td { border: 1px solid #ddd; padding: 8px; }
        th { background: #f9f9f9; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>双通道药品对账说明单</h1>
        </div>
        <div class="section">
            <table>
                <thead>
                    <tr>
                        <th>序号</th>
                        <th>药品编码</th>
                        <th>规格</th>
                        <th>批号</th>
                        <th>药房在库</th>
                        <th>HIS计费</th>
                        <th>医保上传</th>
                        <th>异常类型</th>
                        <th>匹配状态</th>
                        <th>置信度</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td>1</td>
                        <td>A001</td>
                        <td>10mg*7片</td>
                        <td>LOT2024001</td>
                        <td>100</td>
                        <td>95</td>
                        <td>95</td>
                        <td>在库差异</td>
                        <td>精确匹配</td>
                        <td>98.00%</td>
                    </tr>
                    <tr>
                        <td>2</td>
                        <td>A002</td>
                        <td>20mg*14片</td>
                        <td>LOT2024002</td>
                        <td>50</td>
                        <td>0</td>
                        <td>0</td>
                        <td>漏计费</td>
                        <td>降级匹配</td>
                        <td>65.00%</td>
                    </tr>
                </tbody>
            </table>
        </div>
        <div class="section signatures">
            <div class="signature-grid">
                <div class="signature-item">
                    <div class="signature-line"></div>
                    <div class="signature-label">药房管理员（签字）</div>
                </div>
                <div class="signature-item">
                    <div class="signature-line"></div>
                    <div class="signature-label">科主任（签字）</div>
                </div>
                <div class="signature-item">
                    <div class="signature-line"></div>
                    <div class="signature-label">医保办（签字）</div>
                </div>
            </div>
        </div>
    </div>
</body>
</html>"""

    @pytest.fixture
    def temp_html_file(self, sample_html):
        """创建临时 HTML 文件"""
        with tempfile.NamedTemporaryFile(
            mode='w',
            suffix='.html',
            encoding='utf-8',
            delete=False
        ) as f:
            f.write(sample_html)
            return f.name

    def test_initialization(self):
        """测试初始化"""
        output = PrintableOutput()
        assert output.hospital_name == "XX医院"
        assert output.print_margin_cm == 2.0

        output2 = PrintableOutput(hospital_name="测试医院")
        assert output2.hospital_name == "测试医院"

    def test_generate_printable_basic(self, temp_html_file):
        """测试基本生成功能"""
        output = PrintableOutput(hospital_name="测试医院")

        with tempfile.NamedTemporaryFile(
            suffix='.html',
            delete=False
        ) as out_file:
            output_path = out_file.name

        try:
            result = output.generate_printable(
                html_report_path=temp_html_file,
                output_path=output_path,
                date_range="2024年1月",
                page_number=1,
                total_pages=1
            )

            assert result == output_path
            assert os.path.exists(output_path)

            with open(output_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # 验证页眉
            assert "测试医院" in content
            assert "对账日期" in content
            # 验证页脚
            assert "保密声明" in content
            assert "第 1 / 1 页" in content
            # 验证表格样式保留
            assert "border: 1px solid #333" in content or "border: 1px solid #ddd" in content
        finally:
            if os.path.exists(output_path):
                os.unlink(output_path)

    def test_remove_screen_colors(self, temp_html_file):
        """测试移除屏幕配色"""
        output = PrintableOutput()

        with tempfile.NamedTemporaryFile(
            suffix='.html',
            delete=False
        ) as out_file:
            output_path = out_file.name

        try:
            output.generate_printable(
                html_report_path=temp_html_file,
                output_path=output_path,
                date_range="2024年1月"
            )

            with open(output_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # 验证背景色已被修改为白色
            assert "background: #fff" in content or "background:#fff" in content
        finally:
            if os.path.exists(output_path):
                os.unlink(output_path)

    def test_add_header_footer(self, temp_html_file):
        """测试添加页眉页脚"""
        output = PrintableOutput(hospital_name="测试医院")

        with tempfile.NamedTemporaryFile(
            suffix='.html',
            delete=False
        ) as out_file:
            output_path = out_file.name

        try:
            output.generate_printable(
                html_report_path=temp_html_file,
                output_path=output_path,
                date_range="2024年1月",
                page_number=2,
                total_pages=5
            )

            with open(output_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # 验证页眉内容
            assert "测试医院 - 双通道药品对账说明单" in content
            assert "2024年1月" in content
            # 验证页脚内容
            assert "第 2 / 5 页" in content
        finally:
            if os.path.exists(output_path):
                os.unlink(output_path)

    def test_estimate_pages(self, temp_html_file):
        """测试页数估算"""
        output = PrintableOutput()
        pages = output.estimate_pages(temp_html_file)
        assert pages >= 1
        # sample_html 有 2 行数据，应该不超过 2 页
        assert pages <= 3

    def test_handle_table_pagination(self):
        """测试表格分页处理"""
        output = PrintableOutput()

        html = "<html><head></head><body><table><tr><td>test</td></tr></table></body></html>"
        result = output._handle_table_pagination(html)

        assert "page-break-inside: avoid" in result
        assert "page-break-after: avoid" in result

    def test_generate_print_styles(self):
        """测试打印样式生成"""
        output = PrintableOutput()
        styles = output._generate_print_styles()

        assert "@page" in styles
        assert "A4" in styles
        assert "margin: 20mm" in styles  # 2cm = 20mm
        assert "print-header" in styles
        assert "print-footer" in styles

    def test_file_not_found(self):
        """测试文件不存在时处理"""
        output = PrintableOutput()

        with tempfile.NamedTemporaryFile(suffix='.html', delete=False) as f:
            output_path = f.name

        try:
            with pytest.raises(FileNotFoundError):
                output.generate_printable(
                    html_report_path="/nonexistent/file.html",
                    output_path=output_path
                )
        finally:
            if os.path.exists(output_path):
                os.unlink(output_path)


class TestGeneratePrintableReport:
    """generate_printable_report 便捷函数测试"""

    @pytest.fixture
    def sample_html_file(self):
        """创建示例 HTML 文件"""
        html = """<!DOCTYPE html>
<html>
<head><title>test</title></head>
<body>
    <h1>对账说明单</h1>
    <table><tr><td>test</td></tr></table>
</body>
</html>"""
        with tempfile.NamedTemporaryFile(
            mode='w',
            suffix='.html',
            encoding='utf-8',
            delete=False
        ) as f:
            f.write(html)
            return f.name

    def test_convenience_function(self, sample_html_file):
        """测试便捷函数"""
        with tempfile.NamedTemporaryFile(
            suffix='.html',
            delete=False
        ) as out_file:
            output_path = out_file.name

        try:
            result = generate_printable_report(
                html_report_path=sample_html_file,
                output_path=output_path,
                hospital_name="便捷测试医院",
                date_range="2024年2月"
            )

            assert result == output_path
            assert os.path.exists(output_path)

            with open(output_path, 'r', encoding='utf-8') as f:
                content = f.read()

            assert "便捷测试医院" in content
            assert "2024年2月" in content
            assert "保密声明" in content
        finally:
            if os.path.exists(output_path):
                os.unlink(output_path)

    def test_convenience_function_minimal_args(self, sample_html_file):
        """测试便捷函数最小参数"""
        with tempfile.NamedTemporaryFile(
            suffix='.html',
            delete=False
        ) as out_file:
            output_path = out_file.name

        try:
            result = generate_printable_report(
                html_report_path=sample_html_file,
                output_path=output_path
            )

            assert result == output_path
            assert os.path.exists(output_path)
        finally:
            if os.path.exists(output_path):
                os.unlink(output_path)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])