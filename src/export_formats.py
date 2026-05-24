"""
结果导出模块
支持异常台账导出为 CSV/Excel/JSON
支持对账说明单导出为 HTML/PDF/Word
"""

import os
import csv
import json
from typing import List, Dict, Any, Optional
from datetime import datetime


class ExportFormats:
    """
    多格式导出器
    支持异常台账和报告的多种格式导出
    """

    def __init__(self):
        """初始化导出器"""
        self.supported_anomaly_formats = ['csv', 'excel', 'json']
        self.supported_report_formats = ['html', 'pdf', 'word']

    def export_anomaly_csv(
        self,
        scored_anomalies: List,
        output_path: str,
        include_header: bool = True
    ) -> str:
        """
        导出异常台账为 CSV 格式

        Args:
            scored_anomalies: 带分数的异常列表
            output_path: 输出文件路径
            include_header: 是否包含表头

        Returns:
            导出文件路径
        """
        if not scored_anomalies:
            # 即使没有数据也创建文件
            with open(output_path, 'w', encoding='utf-8-sig', newline='') as f:
                writer = csv.writer(f)
                if include_header:
                    writer.writerow([
                        '序号', '药品编码', '规格', '批号',
                        '药房在库', 'HIS计费', '医保上传',
                        '异常类型', '匹配状态', '置信度', '评分理由'
                    ])
            return output_path

        with open(output_path, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.writer(f)
            if include_header:
                writer.writerow([
                    '序号', '药品编码', '规格', '批号',
                    '药房在库', 'HIS计费', '医保上传',
                    '异常类型', '匹配状态', '置信度', '评分理由'
                ])

            for i, anomaly in enumerate(scored_anomalies, 1):
                writer.writerow([
                    i,
                    getattr(anomaly, 'pharmacy_code', ''),
                    getattr(anomaly, 'spec', ''),
                    getattr(anomaly, 'lot_number', ''),
                    getattr(anomaly, 'pharmacy_stock', 0),
                    getattr(anomaly, 'his_billing', 0),
                    getattr(anomaly, 'medical_upload', 0),
                    getattr(anomaly, 'display_type', ''),
                    getattr(anomaly, 'display_status', ''),
                    f"{getattr(anomaly, 'final_confidence', 0):.2%}",
                    getattr(anomaly, 'score_reason', '')
                ])

        return output_path

    def export_anomaly_excel(
        self,
        scored_anomalies: List,
        output_path: str
    ) -> str:
        """
        导出异常台账为 Excel 格式

        Args:
            scored_anomalies: 带分数的异常列表
            output_path: 输出文件路径

        Returns:
            导出文件路径
        """
        try:
            import pandas as pd
        except ImportError:
            # 如果没有 pandas，降级为 CSV
            return self.export_anomaly_csv(scored_anomalies, output_path.replace('.xlsx', '.csv'))

        data = []
        for i, anomaly in enumerate(scored_anomalies, 1):
            data.append({
                '序号': i,
                '药品编码': getattr(anomaly, 'pharmacy_code', ''),
                '规格': getattr(anomaly, 'spec', ''),
                '批号': getattr(anomaly, 'lot_number', ''),
                '药房在库': getattr(anomaly, 'pharmacy_stock', 0),
                'HIS计费': getattr(anomaly, 'his_billing', 0),
                '医保上传': getattr(anomaly, 'medical_upload', 0),
                '异常类型': getattr(anomaly, 'display_type', ''),
                '匹配状态': getattr(anomaly, 'display_status', ''),
                '置信度': f"{getattr(anomaly, 'final_confidence', 0):.2%}",
                '评分理由': getattr(anomaly, 'score_reason', '')
            })

        df = pd.DataFrame(data)
        df.to_excel(output_path, index=False, engine='openpyxl')
        return output_path

    def export_anomaly_json(
        self,
        scored_anomalies: List,
        output_path: str,
        indent: int = 2
    ) -> str:
        """
        导出异常台账为 JSON 格式

        Args:
            scored_anomalies: 带分数的异常列表
            output_path: 输出文件路径
            indent: JSON 缩进

        Returns:
            导出文件路径
        """
        data = []
        for i, anomaly in enumerate(scored_anomalies, 1):
            data.append({
                'seq': i,
                'pharmacy_code': getattr(anomaly, 'pharmacy_code', ''),
                'spec': getattr(anomaly, 'spec', ''),
                'lot_number': getattr(anomaly, 'lot_number', ''),
                'pharmacy_stock': getattr(anomaly, 'pharmacy_stock', 0),
                'his_billing': getattr(anomaly, 'his_billing', 0),
                'medical_upload': getattr(anomaly, 'medical_upload', 0),
                'anomaly_type': getattr(anomaly, 'anomaly_type', '').value if hasattr(getattr(anomaly, 'anomaly_type', ''), 'value') else str(getattr(anomaly, 'anomaly_type', '')),
                'display_type': getattr(anomaly, 'display_type', ''),
                'display_status': getattr(anomaly, 'display_status', ''),
                'final_confidence': getattr(anomaly, 'final_confidence', 0),
                'score_reason': getattr(anomaly, 'score_reason', '')
            })

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=indent)

        return output_path

    def export_report_html(
        self,
        html_content: str,
        output_path: str
    ) -> str:
        """
        导出报告为 HTML 格式（直接复制）

        Args:
            html_content: HTML 内容
            output_path: 输出文件路径

        Returns:
            导出文件路径
        """
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        return output_path

    def export_report_pdf(
        self,
        html_path: str,
        output_path: str
    ) -> str:
        """
        导出报告为 PDF 格式

        Args:
            html_path: HTML 文件路径
            output_path: 输出文件路径

        Returns:
            导出文件路径
        """
        # 尝试使用 WeasyPrint
        try:
            from weasyprint import HTML
            HTML(html_path).write_pdf(output_path)
            return output_path
        except (ImportError, TypeError) as e:
            # WeasyPrint 可能是版本不兼容问题，尝试降级
            pass

        # 尝试使用 wkhtmltopdf
        try:
            import subprocess
            result = subprocess.run(
                ['wkhtmltopdf', '--enable-local-file-access', html_path, output_path],
                capture_output=True,
                timeout=60
            )
            if result.returncode == 0:
                return output_path
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass

        # 降级：复制 HTML 文件并修改扩展名
        with open(html_path, 'r', encoding='utf-8') as f:
            content = f.read()
        fallback_path = output_path.replace('.pdf', '.html')
        with open(fallback_path, 'w', encoding='utf-8') as f:
            f.write(content)
        return fallback_path

    def export_report_word(
        self,
        html_path: str,
        output_path: str
    ) -> str:
        """
        导出报告为 Word 格式

        Args:
            html_path: HTML 文件路径
            output_path: 输出文件路径

        Returns:
            导出文件路径
        """
        # 尝试使用 python-docx
        try:
            from docx import Document
            from docx.shared import Inches, Pt
            import re

            doc = Document()

            # 读取 HTML 内容
            with open(html_path, 'r', encoding='utf-8') as f:
                html_content = f.read()

            # 简单 HTML 转文本
            # 去除 style 和 script 标签
            html_content = re.sub(r'<style[^>]*>.*?</style>', '', html_content, flags=re.DOTALL)
            html_content = re.sub(r'<script[^>]*>.*?</script>', '', html_content, flags=re.DOTALL)

            # 将 br 转换为换行
            html_content = html_content.replace('<br>', '\n').replace('<br/>', '\n').replace('<br />', '\n')

            # 去除 HTML 标签但保留文本
            text_content = re.sub(r'<[^>]+>', '', html_content)

            # 分割行并添加段落
            lines = text_content.split('\n')
            for line in lines:
                line = line.strip()
                if line:
                    doc.add_paragraph(line)

            doc.save(output_path)
            return output_path
        except ImportError:
            pass

        # 降级：复制 HTML 文件并修改扩展名
        with open(html_path, 'r', encoding='utf-8') as f:
            content = f.read()
        with open(output_path.replace('.docx', '.html'), 'w', encoding='utf-8') as f:
            f.write(content)
        return output_path.replace('.docx', '.html')

    def export_anomaly(
        self,
        scored_anomalies: List,
        output_path: str,
        format: str = 'csv'
    ) -> str:
        """
        统一导出接口（异常台账）

        Args:
            scored_anomalies: 带分数的异常列表
            output_path: 输出文件路径
            format: 导出格式 ('csv', 'excel', 'json')

        Returns:
            导出文件路径
        """
        format = format.lower()
        if format == 'csv':
            return self.export_anomaly_csv(scored_anomalies, output_path)
        elif format == 'excel':
            return self.export_anomaly_excel(scored_anomalies, output_path)
        elif format == 'json':
            return self.export_anomaly_json(scored_anomalies, output_path)
        else:
            raise ValueError(f"不支持的异常台账格式: {format}")

    def export_report(
        self,
        html_content: str,
        html_path: str,
        output_path: str,
        format: str = 'html'
    ) -> str:
        """
        统一导出接口（报告）

        Args:
            html_content: HTML 内容
            html_path: HTML 临时文件路径
            output_path: 输出文件路径
            format: 导出格式 ('html', 'pdf', 'word')

        Returns:
            导出文件路径
        """
        format = format.lower()
        if format == 'html':
            return self.export_report_html(html_content, output_path)
        elif format == 'pdf':
            return self.export_report_pdf(html_path, output_path)
        elif format == 'word':
            return self.export_report_word(html_path, output_path)
        else:
            raise ValueError(f"不支持的报告格式: {format}")


def export_anomaly_list(
    scored_anomalies: List,
    output_path: str,
    format: str = 'csv'
) -> str:
    """
    便捷函数：导出异常台账

    Args:
        scored_anomalies: 带分数的异常列表
        output_path: 输出文件路径
        format: 导出格式 ('csv', 'excel', 'json')

    Returns:
        导出文件路径
    """
    exporter = ExportFormats()
    return exporter.export_anomaly(scored_anomalies, output_path, format)


def export_report_file(
    html_content: str,
    html_path: str,
    output_path: str,
    format: str = 'html'
) -> str:
    """
    便捷函数：导出报告

    Args:
        html_content: HTML 内容
        html_path: HTML 临时文件路径
        output_path: 输出文件路径
        format: 导出格式 ('html', 'pdf', 'word')

    Returns:
        导出文件路径
    """
    exporter = ExportFormats()
    return exporter.export_report(html_content, html_path, output_path, format)


if __name__ == '__main__':
    print("ExportFormats 模块已加载")
    print("支持异常台账格式: csv, excel, json")
    print("支持报告格式: html, pdf, word")